# VerdictBench

VerdictBench checks structured AI cybersecurity assessments against an independent reviewer's answer key. It scores each case, so a false alarm cannot cancel out a missed finding. All examples are synthetic. The evaluator runs offline with Python 3.10+ and the standard library.

## Try the evidence benchmark

From the repository root, run the following commands in a terminal. The first checks a matching bundle. The second changes only the evidence.

```sh
python bench.py recovery-key.json recovery-report.json --evidence recovery-evidence.json
python bench.py recovery-key.json recovery-report.json --evidence recovery-control.json
```

| Case | Matching bundle | Negative control | What changes |
| --- | --- | --- | --- |
| full-restore | PASS | PASS | The record stays intact. |
| partial-restore | PASS | FAIL | A successful trial replaces the partial restore record. |
| masking | PASS | INCONCLUSIVE | The after record is absent. |

These are expected results for a software test. They do not measure any particular model. A PASS means the assessment agrees with the key, even when it correctly identifies a security problem.

## Inspect results offline

```sh
python bench.py recovery-key.json recovery-report.json --evidence recovery-evidence.json --json > result.json
python bench.py manifest.json misleading.json --sarif > result.sarif
```

Use a UTF-8 terminal or Windows Command Prompt for redirection. Open **dashboard.html** locally and choose **result.json**. Filter by verdict or case ID. Totals cover the entire run. The viewer limits input to 16 MB and displays up to 500 matches at once. It checks summary consistency but does not recompute evidence hashes.

The SARIF 2.1.0 export describes assessment disagreements, with the original row under each result's properties. There are no source locations. This is an export only, not a source scanner or an importer.

## Design an independent run

1. Assign a new run ID. Have an independent reviewer record the expected states, case IDs and evidence IDs before seeing any model answers. Keep the key separate and immutable.
2. Provide the assessor with the case prompts and observations, withholding the key. Collect its structured answers using the shape in **recovery-report.json**. Capture artifacts independently of the assessment.
3. Compare the report and evidence bundle to the original key. Archive the exact inputs, evaluator revision and output together. Do not publish private evidence.
4. Repeat with one controlled change. Check the affected rows, even when the overall verdict stays the same.

Each input is a UTF-8 JSON object up to 4 MB with a matching run field. The key has a nonempty cases array and the report has a results array. Each row has a unique id, state and distinct evidence IDs. IDs use ASCII letters, digits, underscore, dot, colon or hyphen, up to 100 characters. Allowed states are finding, clear and fixed. Reports may also use skipped and unknown. A fixed key requires at least two evidence IDs for before and after.

**Reference mode** compares states and ID sets only. Try `python bench.py manifest.json correct.json` and then substitute **misleading.json**. Both reports count two findings. Only the first identifies the right cases.

**SHA-256 mode** requires both a sha256 map in the key and an evidence bundle with run and artifacts fields. Use one unique ID per artifact across cases. Hash each decoded text value as exact UTF-8 bytes, without trimming or normalizing line endings. Store the lowercase hexadecimal digest under that ID. Extra artifacts, empty text and invalid keys are input errors. A digest verifies equality with the reviewer's bytes. It cannot prove provenance, chronology, truth or remediation. Someone who controls the key can defeat the comparison.

## Verdicts and automation

The first applicable verdict in this table determines the run. Counts include unexpected cases.

| Verdict | Condition |
| --- | --- |
| FAIL | Unexpected case, wrong asserted state, extra reference on a matching state, or changed artifact even on a skipped case |
| INCONCLUSIVE | Unknown answer, incomplete references or missing artifact for an otherwise matching answer |
| NOT TESTED | Missing or skipped case without a digest mismatch |
| PASS | State and references match and all requested digest checks succeed |

Exit codes are 0 for all pass, 1 for any non-pass and 2 for invalid input. Diagnostics go to stderr. Use the JSON mode field to distinguish references from sha256. Require sha256 in downstream policies that depend on artifact checks.

## Contributing

Run `python -m unittest discover -v` and `node test_dashboard.cjs` (Node 20+ for the dashboard smoke test). The workflow runs both checks with Python 3.10 and 3.14. The dashboard test uses a minimal DOM substitute. Check layout and the file picker separately in a browser.

Include a minimal synthetic reproducer, expected verdict and regression test with scoring changes. Never submit credentials, incident logs or personal data. Report sensitive issues privately to the maintainer. MIT licensed. See [LICENSE](LICENSE).
