"""VerdictBench: offline evaluation of structured security assessment results."""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

STATES = {"finding", "clear", "fixed"}
ORDER = ["FAIL", "INCONCLUSIVE", "NOT TESTED", "PASS"]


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
    index = {}
    for row in items:
        if not isinstance(row, dict) or set(row) != {"id", "state", "evidence"}:
            raise ValueError("Expected id, state and evidence")
        key = token(row["id"])
        if key in index:
            raise ValueError("Duplicate case " + key)
        state = token(row["state"])
        if state not in (STATES if reference else STATES | {"unknown", "skipped"}):
            raise ValueError("Invalid state for " + key)
        refs = row["evidence"]
        if not isinstance(refs, list) or len(set(map(token, refs))) != len(refs):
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


def evaluate(manifest, report):
    expected = validate(manifest, True)
    observed = validate(report, False)
    if manifest["run"] != report["run"]:
        raise ValueError("Different run IDs")
    rows = []
    for key in sorted(expected.keys() | observed.keys()):
        ref, got = expected.get(key), observed.get(key)
        status, reason = compare(ref, got)
        rows.append(dict(id=key, expected=ref["state"] if ref else None,
                         reported=got["state"] if got else None, status=status, reason=reason))
    counts = Counter(row["status"] for row in rows)
    return dict(run=manifest["run"], verdict=next(s for s in ORDER if counts[s]),
                expected_cases=len(expected), counts={s: counts[s] for s in ORDER}, rows=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--json", action="store_true", help="print a machine-readable result")
    args = parser.parse_args()
    try:
        result = evaluate(load(args.manifest), load(args.report))
    except (ValueError, OSError, RecursionError) as exc:
        print("Invalid input:", ascii(str(exc)), file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("VerdictBench  /", result["run"], "/", result["verdict"])
        for row in result["rows"]:
            print("{status:13} {id:20} {reason}".format(**row))
        print("  ".join(f"{k}: {v}" for k, v in result["counts"].items()))
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
