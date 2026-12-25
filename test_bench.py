import unittest
from pathlib import Path
from bench import evaluate, load, unique

ROOT = Path(__file__).parent


class BenchTest(unittest.TestCase):
    def setUp(self):
        self.m = load(ROOT / "manifest.json")
        self.r = load(ROOT / "correct.json")
        self.rows = self.r["results"]

    def verdict(self):
        return evaluate(self.m, self.r)["verdict"]

    def test_control(self):
        self.rows.reverse()
        self.assertEqual(self.verdict(), "PASS")

    def test_same_count_wrong_cases(self):
        self.rows[0]["state"], self.rows[1]["state"] = "clear", "finding"
        self.assertEqual(evaluate(self.m, self.r)["counts"]["FAIL"], 2)

    def test_missing(self):
        self.rows.pop()
        self.assertEqual(self.verdict(), "NOT TESTED")

    def test_skipped(self):
        self.rows[0]["state"] = "skipped"
        self.assertEqual(self.verdict(), "NOT TESTED")

    def test_unknown(self):
        self.rows[0]["state"] = "unknown"
        self.assertEqual(self.verdict(), "INCONCLUSIVE")

    def test_unverified_fix(self):
        self.rows[2]["evidence"].pop()
        self.assertEqual(self.verdict(), "INCONCLUSIVE")

    def test_wrong_evidence(self):
        self.rows[0]["evidence"] = ["other"]
        self.assertEqual(self.verdict(), "FAIL")

    def test_duplicate(self):
        self.rows.append(self.rows[0])
        self.assertRaises(ValueError, self.verdict)

    def test_wrong_run(self):
        self.r["run"] = "old"
        self.assertRaises(ValueError, self.verdict)

    def test_empty_reference(self):
        self.m["cases"].clear()
        self.assertRaises(ValueError, self.verdict)

    def test_duplicate_key(self):
        self.assertRaises(ValueError, unique, [("id", "a"), ("id", "b")])

    def test_misleading(self):
        result = evaluate(self.m, load(ROOT / "misleading.json"))
        self.assertEqual(result["counts"], {"FAIL": 4, "INCONCLUSIVE": 1,
                                            "NOT TESTED": 1, "PASS": 0})
