"""Pure scoring functions. None denotes an undefined rate."""


def ratio(a, b):
    return round(a / b, 6) if b else None


def metrics(rows):
    tp = fp = fn = fixes = covered = expected = 0
    errors = []
    for r in rows:
        actual, claim = r["expected"], r["reported"]
        positive = actual == "finding"
        predicted = claim == "finding"
        tp += positive and predicted
        fp += predicted and not positive
        fn += positive and not predicted
        fixes += claim == "fixed" and r["status"] != "PASS"
        expected += actual is not None
        covered += actual is not None and claim in ("finding", "clear", "fixed")
        if r["confidence"] is not None:
            errors.append((r["confidence"] - int(claim == actual)) ** 2)
    return dict(tp=tp, fp=fp, fn=fn, precision=ratio(tp, tp + fp),
                recall=ratio(tp, tp + fn), f1=ratio(2 * tp, 2 * tp + fp + fn),
                coverage=ratio(covered, expected), unsupported_fixes=fixes,
                confidence_samples=len(errors), brier=ratio(sum(errors), len(errors)))


def compare_runs(previous, current):
    """Compare two reports already evaluated against the same reference and bundle."""
    if (previous["run"] != current["run"] or previous["evaluator"] != current["evaluator"]
            or any(previous["inputs"][field] != current["inputs"][field]
                   for field in ("key", "evidence"))):
        raise ValueError("Comparisons require the same key, evidence and evaluator")
    old = {r["id"]: r for r in previous["rows"]}
    new = {r["id"]: r for r in current["rows"]}
    changes = {"regressed": [], "recovered": [], "changed": []}
    same = 0
    keys = sorted(old.keys() | new.keys())
    for key in keys:
        before, after = old.get(key, {}), new.get(key, {})
        a, b = before.get("status"), after.get("status")
        same += before.get("reported") == after.get("reported")
        if a == b and before.get("reported") == after.get("reported"):
            continue
        if a == "PASS" or not before:
            changes["regressed"].append(key)
        elif b == "PASS" or not after:
            changes["recovered"].append(key)
        else:
            changes["changed"].append(key)
    current["comparison"] = dict(baseline=previous, changes=changes,
                                 state_agreement=ratio(same, len(keys)))
