"""Run the included synthetic comparison and write a portable dashboard."""
import json
from pathlib import Path

from bench import evaluate, load
from scoring import compare_runs

ROOT = Path(__file__).resolve().parent


def demo():
    key = load(ROOT / "suite-key.json")
    bundle = load(ROOT / "suite-bundle.json")
    previous = evaluate(key, load(ROOT / "suite-baseline.json"), bundle)
    current = evaluate(key, load(ROOT / "suite-candidate.json"), bundle)
    compare_runs(previous, current)
    current["synthetic"] = True
    return current


def save_dashboard(result, path):
    path = Path(path)
    if path.suffix.lower() != ".html" or path.exists():
        raise ValueError("Choose an unused .html filename")
    template = (ROOT / "dashboard.html").read_text(encoding="utf-8")
    payload = json.dumps(result, allow_nan=False).replace("<", "\\u003c")
    with path.open("x", encoding="utf-8") as output:
        output.write(template.replace("/*DATA*/null", payload, 1))


if __name__ == "__main__":
    result = demo()
    output = ROOT / "demo-results.html"
    number = 1
    while output.exists():
        number += 1
        output = ROOT / f"demo-results-{number}.html"
    save_dashboard(result, output)
    print("Synthetic candidate:", result["counts"])
    print("Changes:", result["comparison"]["changes"])
    print("Open", output.as_uri())
