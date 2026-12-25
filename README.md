# VerdictBench

**Offline evaluation of structured AI cybersecurity assessments**  
0.2.0rc1 / Development candidate / Python 3.10+ / [MIT](LICENSE)

Two reports can list the same number of findings and disagree on every affected case. VerdictBench compares each answer with a reviewer-controlled key, checks cited evidence and shows exactly which cases changed between reports. Use it to evaluate an assessor without giving it the answer key or connecting the evaluator to a target.

[Quick start](#quick-start) / [Scoring contract](ARCHITECTURE.md) / [Contributing](CONTRIBUTING.md) / [Security](SECURITY.md) / [Changes](CHANGELOG.md)

![Chromium screenshot of the synthetic 36-case benchmark showing pass counts, precision, recall, F1 and the case explorer](dashboard.png)

## Quick start

Download the [development branch ZIP](https://github.com/chintantaylor/VerdictBench/archive/refs/heads/dev-evidence.zip) and extract it. From the extracted directory, run one command.

```sh
python demo.py
```

On Linux use `python3` if needed. On Windows the launcher alternative is `py -3 demo.py`. There are no pip dependencies, model accounts or network services. For a Git checkout use `git clone --branch dev-evidence --single-branch https://github.com/chintantaylor/VerdictBench.git`.

Open the HTML file printed by the command. It contains both scored reports. Select **2 regressed**, then **Inspect** on **sharing-review**. Both assessments call it fixed. Only one cites the after record. Select **Reset** and **4 missed findings** to examine false negatives. Use the export buttons to save the complete comparison as JSON or standalone HTML.

## Reproduce the benchmark

The 36 fictional cases cover access reviews, recovery, audit logging, privacy, release controls and incident response. The answer key contains 12 findings, 12 clear cases and 12 fixes. Both reports deliberately contain errors. These numbers demonstrate the software and say nothing about a real model.

| Measure | Synthetic baseline | Synthetic candidate |
| --- | ---: | ---: |
| Pass | 26 | 28 |
| True positives | 6 | 8 |
| False positives | 2 | 2 |
| False negatives | 6 | 4 |
| Precision | 75.0% | 80.0% |
| Recall | 50.0% | 66.7% |
| F1 | 60.0% | 72.7% |
| Unsupported fixes | 3 | 3 |

The candidate recovers four cases and regresses on two. The evaluator itself should pass its tests while the deliberately flawed assessment receives **FAIL**.

```sh
python bench.py suite-key.json suite-candidate.json --evidence suite-bundle.json --baseline suite-baseline.json --html comparison.html --json
```

The CLI prints JSON and writes a new HTML file. Choose an unused filename. To save JSON directly, redirect stdout in a UTF-8 shell or use the dashboard. The standalone **dashboard.html** opens result JSON, not raw assessment inputs.

## Run negative controls

```sh
python bench.py recovery-key.json recovery-report.json --evidence recovery-evidence.json
python bench.py recovery-key.json recovery-report.json --evidence recovery-control.json
python bench.py manifest.json misleading.json --sarif
```

The first run should pass. The second keeps every answer the same but substitutes the wrong restore record and removes the after record. Expect one FAIL, one INCONCLUSIVE and one PASS. The final command demonstrates SARIF 2.1.0 export of a misleading reference-only report. It intentionally exits 1.

## Evaluate your own assessment

1. Have an independent reviewer define the expected states and evidence before collecting an answer. Use a new run ID. Keep the key inaccessible to the assessor.
2. Give the assessor the observations, case IDs and instructions. Collect one record per case in the [example report format](suite-candidate.json). A numeric confidence from 0 to 1 is optional for asserted states.
3. Supply the [reviewer key](suite-key.json) and [evidence bundle](suite-bundle.json) separately. Verified mode hashes exact UTF-8 text for each evidence ID. Reference-only mode checks labels and IDs without authenticating artifacts.
4. Run the CLI with your inputs. Archive the key, reports, bundle, evaluator revision and results together. To compare two reports, keep the key and evidence identical.

| Verdict | Meaning |
| --- | --- |
| FAIL | Incorrect claim, invented case, unexpected citation on a matching state, or changed artifact |
| INCONCLUSIVE | Unknown answer, incomplete supporting references or missing artifact |
| NOT TESTED | Absent or skipped answer without an integrity failure |
| PASS | Matching state, references and all enabled integrity checks |

The first applicable verdict above wins across rows. Exit codes are 0 for all pass, 1 for any non-pass and 2 for invalid input. Use `python bench.py --help` for options.

## Validation and limits

Run `python -m unittest discover -v`. Contributor checks also use Node and Chromium. See [verification instructions](CONTRIBUTING.md) and [the workflow](.github/workflows/checks.yml).

A digest match cannot prove authorship, chronology or a real remediation. A copied public key can produce a passing report. Confidence scores measure state correctness only. The dashboard reads evaluated data and cannot attest that exported metrics were left intact. Never open an untrusted HTML report. See [architecture and metrics](ARCHITECTURE.md) for denominators, resource limits and comparison rules.

This project performs no scanning, exploitation or autonomous testing.
