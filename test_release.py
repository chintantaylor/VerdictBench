import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from bench import evaluate, load, sarif, validate
from demo import demo, save_dashboard, ROOT
from scoring import compare_runs


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.key = load(ROOT / 'suite-key.json')
        self.report = load(ROOT / 'suite-candidate.json')
        self.bundle = load(ROOT / 'suite-bundle.json')

    def score(self):
        return evaluate(self.key, self.report, self.bundle)

    def test_corpus(self):
        self.assertEqual(len(self.key['cases']), 36)
        self.assertEqual(len(self.bundle['artifacts']), 48)
        self.report['results'] = self.key['cases']
        good = self.score()
        self.assertEqual(good['counts']['PASS'], 36)
        self.assertEqual(good['metrics']['f1'], 1)
        self.assertIsNone(good['metrics']['brier'])

    def test_known_confusion(self):
        result = self.score()
        m = result['metrics']
        self.assertEqual((m['tp'], m['fp'], m['fn']), (8, 2, 4))
        self.assertEqual((m['precision'], m['recall'], m['f1']), (.8, .666667, .727273))
        self.assertEqual(m['unsupported_fixes'], 3)
        self.assertEqual(m['confidence_samples'], 34)
        self.assertEqual(m['brier'], round((30*.01 + 4*.81)/34, 6))
        self.assertEqual(result['counts'], {'PASS': 28, 'FAIL': 4,
                                            'INCONCLUSIVE': 3, 'NOT TESTED': 1})

    def test_regressions(self):
        report = demo()['comparison']
        self.assertEqual(report['changes']['regressed'], ['review-trail','sharing-review'])
        self.assertEqual(len(report['changes']['recovered']), 4)
        self.assertEqual(report['state_agreement'], round(32/36, 6))

    def test_agreement(self):
        one, two = self.score(), self.score()
        compare_runs(one, two)
        self.assertEqual(two['comparison']['state_agreement'], 1)
        self.assertFalse(any(two['comparison']['changes'].values()))

    def test_compare_rejects_changed_evidence(self):
        one = self.score()
        self.bundle['artifacts']['log-gap.record'] += ' altered'
        self.assertRaises(ValueError, compare_runs, one, self.score())

    def test_compare_rejects_edited_key(self):
        one = self.score()
        self.key['cases'][0]['state'] = 'clear'
        self.assertRaises(ValueError, compare_runs, one, self.score())

    def test_report_version_identity(self):
        a = self.score()
        self.report['results'][0]['confidence'] = 0.75
        b = self.score()
        self.assertNotEqual(a['inputs']['report'], b['inputs']['report'])
        self.assertEqual(a['inputs']['key'], b['inputs']['key'])

    def test_abstentions(self):
        self.report['results'] = []
        m = self.score()['metrics']
        self.assertEqual((m['coverage'],m['recall'],m['fn']), (0,0,12))
        self.assertIsNone(m['precision'])

    def test_invented_positive(self):
        self.report['results'].append(dict(id='extra',state='finding',evidence=[]))
        self.assertEqual(self.score()['metrics']['fp'], 3)

    def test_confidence_rejections(self):
        for x in [-1, True, None, '1', 1.01, float('nan'), float('inf')]:
            with self.subTest(x=x):
                self.report['results'][0]['confidence'] = x
                self.assertRaises(ValueError, self.score)

    def test_no_confident_skips(self):
        self.report['results'][0]['state'] = 'skipped'
        self.assertRaises(ValueError, self.score)

    def test_limits(self):
        self.assertRaises(ValueError, validate, dict(run='x',results=[{}]*5001), False)
        self.report['results'][0]['evidence'] = [str(i) for i in range(129)]
        self.assertRaises(ValueError, self.score)

    def test_invalid_files(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            path = Path(folder) / 'example'
            for raw in [b'{"a":1,"a":2}', b'\xff', b'{', b' '*4000001]:
                path.write_bytes(raw)
                self.assertRaises(ValueError, load, path)

    def test_cli_baseline(self):
        proc = subprocess.run([sys.executable,'bench.py','suite-key.json',
            'suite-candidate.json','--baseline','suite-baseline.json',
            '--evidence','suite-bundle.json','--json'], cwd=ROOT,
            capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)['comparison'], demo()['comparison'])

    def test_export(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            path = Path(folder) / 'output.html'
            data = demo()
            data['rows'][0]['reason'] = '</script><img src=x>'
            save_dashboard(data, path)
            html = path.read_text(encoding='utf-8')
            self.assertNotIn('</script><img', html)
            self.assertNotIn('/*DATA*/null', html)
            self.assertRaises(ValueError, save_dashboard, data, path)
            self.assertEqual(len(sarif(data)['runs'][0]['results']),36)

    def test_no_artifact_text_in_output(self):
        dumped = json.dumps(self.score())
        for text in self.bundle['artifacts'].values():
            self.assertNotIn(text, dumped)

    def test_documented_demo(self):
        report = demo()
        baseline = report["comparison"]["baseline"]
        self.assertEqual((baseline["counts"]["PASS"], baseline["metrics"]["f1"]), (26, .6))
        self.assertEqual(baseline["metrics"]["unsupported_fixes"], 3)
        self.assertEqual(report["comparison"]["changes"]["recovered"],
                         ["build-approval", "clock-drift", "incident-owner", "log-redaction"])
        self.assertEqual(sum(r["reported"] == "fixed" and r["status"] == "INCONCLUSIVE"
                             for r in report["rows"]), 2)

    def test_unchanged_labels_changed_evidence(self):
        key, answer, good, bad = [load(ROOT / ("recovery-" + name + ".json"))
                                  for name in ("key", "report", "evidence", "control")]
        a, b = evaluate(key, answer, good), evaluate(key, answer, bad)
        self.assertEqual(a["metrics"]["f1"], b["metrics"]["f1"])
        self.assertEqual((a["verdict"], b["verdict"]), ("PASS", "FAIL"))
        self.assertEqual(b["metrics"]["unsupported_fixes"], 1)

    def test_cli_html_and_json_match(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            html = Path(folder) / "review.html"
            args = [sys.executable, "bench.py", "suite-key.json", "suite-candidate.json",
                    "--evidence", "suite-bundle.json", "--baseline", "suite-baseline.json",
                    "--html", str(html), "--json"]
            proc = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1, proc.stderr)
            embedded = html.read_text(encoding="utf-8").split("const embedded = ", 1)[1]
            self.assertEqual(json.JSONDecoder().raw_decode(embedded)[0], json.loads(proc.stdout))
            second = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(second.returncode, 2)
            self.assertIn("unused", second.stderr)

    def test_runtime_imports(self):
        import ast
        for name in ['bench.py','demo.py','scoring.py']:
            for node in ast.walk(ast.parse((ROOT / name).read_text(encoding='utf-8'))):
                if isinstance(node, ast.ImportFrom):
                    imports = [node.module]
                elif isinstance(node, ast.Import):
                    imports = [item.name for item in node.names]
                else:
                    continue
                for module in imports:
                    self.assertIn(module.split('.')[0], sys.stdlib_module_names |
                                  {'bench','scoring','demo'})
