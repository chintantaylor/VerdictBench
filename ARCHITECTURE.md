# Architecture and measurement contract

## Boundaries

VerdictBench runs after an assessment. The assessor has no role in generating the trusted manifest. A reviewer defines the cases, records independently observed facts and fixes the expected states before collecting answers. Keep the answer key, scorer and observation archive outside the model's control. The public fixtures demonstrate the contract and are unsuitable as a blind evaluation.

1. **bench.py** reads UTF-8 JSON, rejects duplicate keys, checks shapes and IDs, and enforces run identity. The key is read once per CLI invocation.
2. **check_bundle** hashes decoded text values independently of the report. The bundle contains no executable attachments, filesystem paths to follow or URLs to retrieve. Unlisted artifacts invalidate the bundle. A digest mismatch overrides a non-failing case, even for skipped assessments.
3. **compare** evaluates the union of expected and reported IDs in stable order. The report cannot omit an expected case to shrink the denominator. Unexpected cases fail.
4. **scoring.py** calculates statistics and compares successive reports. The evaluator, run, key and evidence fingerprints must agree. Fingerprints use SHA-256 over compact sorted-key JSON with ASCII escaping. Arrays retain order. These identify parsed inputs, not original file bytes, and do not provide signatures.
5. **demo.py** runs both synthetic reports through the same code. HTML contains the result and the dashboard inline. The JSON encoder escapes less-than signs to prevent markup injection. The viewer uses text nodes, includes no external dependencies and never loads raw artifacts. Use trusted HTML only.

## File contracts

| Input | Fields | Example |
| --- | --- | --- |
| Ground truth | run, cases, optional sha256 | [suite-key.json](suite-key.json) |
| Assessment | run, results | [suite-candidate.json](suite-candidate.json) |
| Text evidence | run, artifacts | [suite-bundle.json](suite-bundle.json) |
| Earlier assessment | Same shape and run as candidate | [suite-baseline.json](suite-baseline.json) |

Each case or answer contains id, state and evidence (a list of unique IDs). Case IDs are unique per input. The key is nonempty. Allowed characters are ASCII letters, digits, underscores, dots, colons and hyphens. IDs have 1 to 100 characters. Each file is limited to 4,000,000 bytes, each case list to 5,000 entries and each evidence list to 128 IDs.

States are finding, clear and fixed. Answers can also be unknown or skipped. Each key row has at least one reference. A fixed case requires at least two distinct references for independent before and after observations. Verified runs require globally unique evidence IDs. Provide exactly one lowercase SHA-256 hexadecimal digest per ID. Hash the UTF-8 bytes of the decoded string without whitespace or newline normalization. The evaluator cannot establish that these strings represent genuine events or have the claimed chronology.

## Metrics

A positive means an active finding. The state comparison ignores evidence quality for detection statistics. Row verdicts separately evaluate evidence. An incomplete finding can count as a true positive and still be inconclusive.

| Measure | Definition |
| --- | --- |
| TP | Expected and reported finding |
| FP | Reported finding with any other expectation, including invented cases |
| FN | Expected finding with any other answer, including absence, skip and unknown |
| Precision | TP / (TP + FP) |
| Recall | TP / (TP + FN) |
| F1 | 2TP / (2TP + FP + FN) |
| Coverage | Expected IDs with an asserted state / expected IDs |
| Unsupported fixes | Fixed answers whose verdict is not PASS |
| Brier score | Mean squared error between optional confidence and exact state correctness, over supplied confidences only |
| Agreement | Fraction of the union of case IDs with the same reported state across versions, including shared omissions |

Rates round to six decimals. Undefined rates serialize as null. Confidence is a finite number from 0 to 1 on an asserted state. Confidence estimates the probability the asserted state is correct. It does not refer to a probability of vulnerability or evidence integrity. Report sample size alongside Brier scores. A single pair of reports cannot establish statistical reliability.

Regression means losing a PASS or introducing a new unexpected case. Recovery means gaining a PASS or removing an unexpected case. Other state or verdict transitions are listed as changed. Equal states and verdicts with different confidence or evidence details are not classified as transitions. Inspect the per-row details and the input fingerprints. The CLI exits according to candidate verdict, not delta.

## Design context

[Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai) supports model evaluation tasks, including multi-turn interactions and model grading. [Promptfoo](https://github.com/promptfoo/promptfoo) supports prompt and model comparisons through configurable tests and CI. VerdictBench focuses on a narrower question after those workflows produce a structured answer. Does each claim match an independently supplied case and its evidence?

A reproducible comparison is to keep the answers fixed and swap one artifact while removing another. The three-case recovery control should produce one failure, one inconclusive result and one pass with unchanged detection metrics. This is a testable project property. No comparative speed, adoption or uniqueness claim has been established.

## Resource and trust limitations

JSON is parsed in memory. The dashboard limits imported JSON to 32 MB and renders 20 cases per page. Large comparisons may exceed the viewer cap. Output contains full case identifiers, findings and the previous result. No assertion about correctness is made for edited exports. SARIF output describes assessment quality, has no source-file locations and is not an importer or a guarantee of platform-specific compatibility.
