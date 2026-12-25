import json
import subprocess
import sys
import unittest
from pathlib import Path

from bench import evaluate, load, sarif

ROOT = Path(__file__).parent


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.key = load(ROOT / "recovery-key.json")
        self.report = load(ROOT / "recovery-report.json")
        self.bundle = load(ROOT / "recovery-evidence.json")

    def score(self):
        return evaluate(self.key, self.report, self.bundle)

    def test_positive(self):
        result = self.score()
        self.assertEqual(result["mode"], "sha256")
        self.assertEqual(result["counts"]["PASS"], 3)

    def test_control(self):
        self.bundle = load(ROOT / "recovery-control.json")
        self.assertEqual({row["id"]: row["status"] for row in self.score()["rows"]},
                         {"partial-restore": "FAIL", "full-restore": "PASS",
                          "masking": "INCONCLUSIVE"})

    def test_replay(self):
        self.bundle["run"] = "other"
        self.assertRaises(ValueError, self.score)

    def test_omitted_bundle(self):
        self.assertRaises(ValueError, evaluate, self.key, self.report)

    def test_no_digest_downgrade(self):
        del self.key["sha256"]
        self.assertRaises(ValueError, self.score)

    def test_invalid_hash(self):
        self.key["sha256"]["restore-1"] = "bad"
        self.assertRaises(ValueError, self.score)

    def test_swapped_artifacts(self):
        a = self.bundle["artifacts"]
        a["restore-1"], a["restore-2"] = a["restore-2"], a["restore-1"]
        self.assertEqual(self.score()["counts"]["FAIL"], 2)

    def test_missing_after(self):
        del self.bundle["artifacts"]["mask-after"]
        self.assertEqual(self.score()["verdict"], "INCONCLUSIVE")

    def test_extra_artifact(self):
        self.bundle["artifacts"]["extra"] = "unused"
        self.assertRaises(ValueError, self.score)

    def test_reused_id(self):
        self.key["cases"][0]["evidence"].append("restore-2")
        self.assertRaises(ValueError, self.score)

    def test_sarif(self):
        result = self.score()
        doc = sarif(result)
        self.assertEqual(doc["version"], "2.1.0")
        self.assertEqual([r["properties"] for r in doc["runs"][0]["results"]],
                         result["rows"])

    def test_cli(self):
        for name, code in [("evidence", 0), ("control", 1), ("key", 2)]:
            proc = subprocess.run(
                [sys.executable, "bench.py", "recovery-key.json", "recovery-report.json",
                 "--evidence", "recovery-" + name + ".json", "--json"],
                cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(proc.returncode, code, proc.stderr)
            if code == 2:
                self.assertEqual(proc.stdout, "")
                self.assertIn("Invalid input", proc.stderr)
            else:
                self.assertEqual(json.loads(proc.stdout)["verdict"], "FAIL" if code else "PASS")
