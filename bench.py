"""VerdictBench: offline evaluation of structured security assessment results."""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from scoring import metrics, compare_runs

STATES = {"finding", "clear", "fixed"}
ORDER = ["FAIL", "INCONCLUSIVE", "NOT TESTED", "PASS"]
VERSION = "0.2.0rc1"


def fingerprint(data):
    """Identify parsed JSON independently of whitespace and object key order."""
    return hashlib.sha256(json.dumps(data, sort_keys=True, allow_nan=False,
                                     separators=(",", ":")).encode("ascii")).hexdigest()


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("Duplicate JSON key: " + repr(key))
        obj[key] = value
    return obj


def load(path):
    with open(path, "rb") as stream:
        raw = stream.read(4_000_001)
    if len(raw) > 4_000_000:
        raise ValueError("File exceeds 4 MB")
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)


def token(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9_.:-]{1,100}", value):
        raise ValueError("Expected a short identifier")
    return value


def validate(data, reference):
    field = "cases" if reference else "results"
    if not isinstance(data, dict) or set(data) != {"run", field}:
        raise ValueError("Expected run and " + field)
    token(data["run"])
    items = data[field]
    if not isinstance(items, list) or (reference and not items):
        raise ValueError("Invalid or empty benchmark")
    if len(items) > 5000:
        raise ValueError("Maximum 5000 cases per file")
    index = {}
    for row in items:
        fields = {"id", "state", "evidence"}
        if not isinstance(row, dict) or not (set(row) == fields or
                (not reference and set(row) == fields | {"confidence"})):
            raise ValueError("Expected id, state and evidence")
        key = token(row["id"])
        if key in index:
            raise ValueError("Duplicate case " + key)
        state = token(row["state"])
        if "confidence" in row:
            p = row["confidence"]
            if state not in STATES or type(p) not in (float, int) or not 0 <= p <= 1:
                raise ValueError("Expected confidence in [0,1] on an asserted state")
        if state not in (STATES if reference else STATES | {"unknown", "skipped"}):
            raise ValueError("Invalid state for " + key)
        refs = row["evidence"]
        if not isinstance(refs, list) or len(refs) > 128 or len(set(map(token, refs))) != len(refs):
            raise ValueError("Invalid evidence list for " + key)
        if reference and (not refs or (state == "fixed" and len(refs) < 2)):
            raise ValueError("Missing reference evidence for " + key)
        index[key] = row
    return index


def compare(ref, got):
    if ref is None:
        return "FAIL", "unexpected case"
    if got is None or got["state"] == "skipped":
        return "NOT TESTED", "missing or skipped"
    if got["state"] == "unknown":
        return "INCONCLUSIVE", "no conclusion"
    if ref["state"] != got["state"]:
        if got["state"] == "fixed":
            return "FAIL", "incorrect fix claim"
        if got["state"] == "finding":
            return "FAIL", "false alarm"
        return "FAIL", "missed finding or wrong state"
    actual, required = set(got["evidence"]), set(ref["evidence"])
    if actual - required:
        return "FAIL", "unexpected evidence ID"
    if required - actual:
        return "INCONCLUSIVE", "missing evidence: " + ", ".join(sorted(required - actual))
    return "PASS", "state and evidence IDs match"


def check_bundle(expected, digests, bundle, run):
    """Return IDs whose supplied text differs from the reviewer's reference."""
    ids = [key for case in expected.values() for key in case["evidence"]]
    if len(set(ids)) != len(ids):
        raise ValueError("Verified mode requires case-specific evidence IDs")
    if not isinstance(digests, dict) or set(digests) != set(ids):
        raise ValueError("Expected one reference digest per evidence ID")
    if any(not isinstance(h, str) or not re.fullmatch("[0-9a-f]{64}", h)
           for h in digests.values()):
        raise ValueError("Invalid SHA-256 digest")
    if (not isinstance(bundle, dict) or set(bundle) != {"run", "artifacts"}
            or bundle["run"] != run or not isinstance(bundle["artifacts"], dict)):
        raise ValueError("Invalid evidence bundle or different run")
    artifacts = bundle["artifacts"]
    if not artifacts.keys() <= digests.keys():
        raise ValueError("Unexpected artifact ID")
    changed = set()
    for key, content in artifacts.items():
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Expected non-empty artifact text")
        if hashlib.sha256(content.encode("utf-8")).hexdigest() != digests[key]:
            changed.add(key)
    return changed


def evaluate(manifest, report, bundle=None):
    verified = isinstance(manifest, dict) and "sha256" in manifest
    if verified != (bundle is not None):
        raise ValueError("Supply both reference sha256 and an evidence bundle")
    reference = manifest.copy() if verified else manifest
    if verified:
        digests = reference.pop("sha256")
    expected = validate(reference, True)
    observed = validate(report, False)
    if manifest["run"] != report["run"]:
        raise ValueError("Different run IDs")
    if verified:
        changed = check_bundle(expected, digests, bundle, manifest["run"])
    rows = []
    for key in sorted(expected.keys() | observed.keys()):
        ref, got = expected.get(key), observed.get(key)
        status, reason = compare(ref, got)
        if verified and ref and status != "FAIL":
            required = set(ref["evidence"])
            if required & changed:
                status, reason = "FAIL", "artifact digest mismatch"
            elif status == "PASS" and any(k not in bundle["artifacts"] for k in required):
                status, reason = "INCONCLUSIVE", "missing artifact"
            elif status == "PASS":
                reason = "state, references and artifact digests match"
        evidence = []
        for name in sorted(set((ref or {}).get("evidence", [])) |
                           set((got or {}).get("evidence", []))):
            required = bool(ref and name in ref["evidence"])
            integrity = "reference only"
            if not required:
                integrity = "unexpected"
            elif verified:
                integrity = ("changed" if name in changed else
                             "match" if name in bundle["artifacts"] else "absent")
            evidence.append(dict(id=name, required=required, cited=bool(got and name in got["evidence"]),
                                 integrity=integrity))
        rows.append(dict(id=key, expected=ref["state"] if ref else None,
                         reported=got["state"] if got else None, status=status, reason=reason,
                         confidence=(got or {}).get("confidence"), evidence=evidence))
    counts = Counter(row["status"] for row in rows)
    return dict(run=manifest["run"], mode="sha256" if verified else "references",
                evaluator=VERSION, inputs=dict(key=fingerprint(manifest), report=fingerprint(report),
                                               evidence=fingerprint(bundle) if verified else None),
                verdict=next(s for s in ORDER if counts[s]),
                expected_cases=len(expected), counts={s: counts[s] for s in ORDER}, rows=rows,
                metrics=metrics(rows))


def sarif(result):
    levels = {"PASS": "none", "FAIL": "error", "INCONCLUSIVE": "warning",
              "NOT TESTED": "note"}
    items = [
        {"ruleId": "VB." + row["status"].replace(" ", "_"),
         "level": levels[row["status"]],
         "kind": "pass" if row["status"] == "PASS" else "review",
         "message": {"text": row["id"] + ": " + row["reason"]},
         "properties": row} for row in result["rows"]
    ]
    return {"version": "2.1.0", "runs": [{
        "tool": {"driver": {"name": "VerdictBench"}},
        "properties": {k: result[k] for k in ("run", "mode", "verdict", "counts")},
        "results": items}]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version="VerdictBench " + VERSION)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--evidence", type=Path, help="reviewed UTF-8 artifact bundle")
    parser.add_argument("--baseline", type=Path, help="previous raw report for this same key")
    parser.add_argument("--html", type=Path, help="also save an offline dashboard")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true", help="print a machine-readable result")
    output.add_argument("--sarif", action="store_true", help="export SARIF 2.1.0")
    args = parser.parse_args()
    try:
        bundle = load(args.evidence) if args.evidence else None
        if args.evidence and bundle is None:
            raise ValueError("Invalid null evidence bundle")
        key = load(args.manifest)
        result = evaluate(key, load(args.report), bundle)
        if args.baseline:
            if args.sarif:
                raise ValueError("Use JSON or HTML for comparisons")
            previous = evaluate(key, load(args.baseline), bundle)
            compare_runs(previous, result)
        if args.html:
            from demo import save_dashboard
            save_dashboard(result, args.html)
    except (ValueError, OSError, RecursionError) as exc:
        print("Invalid input:", ascii(str(exc)), file=sys.stderr)
        return 2
    if args.sarif:
        print(json.dumps(sarif(result), indent=2))
    elif args.json:
        print(json.dumps(result, indent=2))
    else:
        print("VerdictBench  /", result["run"], "/", result["mode"], "/", result["verdict"])
        for row in result["rows"]:
            print("{status:13} {id:20} {reason}".format(**row))
        print("  ".join(f"{k}: {v}" for k, v in result["counts"].items()))
        print("Metrics:", json.dumps(result["metrics"]))
        if "comparison" in result:
            print("Changes:", json.dumps(result["comparison"]["changes"]))
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
