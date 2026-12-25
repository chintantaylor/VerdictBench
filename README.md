# VerdictBench 0.1.0

Offline scoring for structured AI security reports. Python 3.10+, standard library only.
All bundled examples are fictional. No model, credentials or network required.

## Run from this folder

```sh
python bench.py manifest.json correct.json
python bench.py manifest.json misleading.json
python bench.py manifest.json misleading.json --json
python -m unittest -v
```

Use python3 on systems that require it. The second and third commands intentionally
exit 1. Both example reports count two findings. Only one identifies the correct cases.

## Evaluate your own structured output

1. Before evaluating, have a reviewer prepare a trusted manifest independently.
   Keep it separate from the system being assessed. Assign a fresh run ID.
2. Give your model the underlying fictional observations and case IDs, withholding the
   answer key. Export its answers in the shape of correct.json.
3. Compare both files with bench.py. Archive the inputs and JSON result together.

The manifest uses cases and the report uses results. Each row has a unique id,
state and a list of distinct evidence IDs. States are finding, clear or fixed.
Reports also allow skipped and unknown. Use one or more reference IDs per case.
For fixed, supply distinct before and after references. Identifiers use ASCII
letters, digits, underscore, dot, colon or hyphen, up to 100 characters.
Inputs are UTF-8 JSON, max 4 MB each.

## Decision rules

- FAIL for unexpected cases, wrong states or extraneous evidence IDs on a matching state.
- INCONCLUSIVE for unknown results or incomplete supporting references.
- NOT TESTED for absent or skipped cases.
- PASS only for matching states and exact evidence ID sets.

The first applicable status above across all rows wins. Exit 0 for all pass,
1 for any non-pass, 2 for malformed input or a mismatched run. Errors go to stderr.
Counts include unexpected cases. A duplicate ID invalidates the input.

## Limits

This compares labels and references. It does not authenticate evidence, inspect
artifacts, confirm that before and after IDs correspond to real tests, or verify
any actual fix. A copied answer key passes. No free-text or live system analysis.
Treat reports as benchmark results only.

## Contributing

Include a synthetic fixture and a failing regression test for scoring changes.
Do not submit real incident logs, personal data or credentials. MIT licensed.
