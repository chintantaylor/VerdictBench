# Changelog

## Unreleased / 0.2.0 release candidate

- Optional exact SHA-256 checks over reviewer-defined text artifacts. Missing and changed artifacts have different verdicts.
- A three-case evidence control and a 36-case synthetic comparison suite with 48 records.
- Precision, recall, F1, coverage, unsupported fix counts, state agreement and optional confidence scoring.
- Same-key baseline comparison and a local HTML dashboard with filtering, evidence inspection and exports.
- SARIF 2.1.0 output for individual evaluations. No SARIF import.
- Cross-platform CI, browser checks and contribution policies.
- Input caps of 5,000 rows per file and 128 evidence references per case. Existing small reference-only reports still work. JSON adds fields.

## 0.1.0 prototype

- Reference-only scoring, four verdicts, synthetic examples, CLI and JSON output.
