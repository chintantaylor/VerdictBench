# Contributing to VerdictBench

Use a topic branch from the current development branch. Keep the evaluator offline and the example data fictional.

## Before opening a pull request

1. Reproduce the problem with a minimal synthetic case. Describe what a reviewer would conclude independently.
2. For scoring changes, add a test that fails on the old behavior. Include a positive example and a near miss that differs in one meaningful respect.
3. Run `python -m unittest discover -v`, `python demo.py` and `node test_dashboard.cjs` from the root. With Google Chrome or Chromium on PATH, run `python browser_check.py` against a fresh demo.
4. Document changes to denominators, evidence rules, input limits, exit codes and compatibility. Distinguish actual results from targets.
5. Review the diff for real logs, identities, tokens, model answers from private systems and generated reports. Exclude them.

CI checks Python 3.10 and 3.14 on Linux and Windows. The Node smoke test uses built-in modules. Browser automation uses the runner's Chrome installation. The distributed CLI requires Python alone.

## New benchmark cases

Choose a stable ID. Give the assessor enough facts to decide the control outcome. State the threshold or rule and the observed value. Define the correct state before collecting a response. Fixed cases need distinct before and after records. Keep all evidence IDs unique within a verified run. Have a second reviewer check ambiguous cases.

Open a public issue for ordinary defects. Follow [SECURITY.md](SECURITY.md) for sensitive findings. Contributions are accepted under the project's MIT license.
