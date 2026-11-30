import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main():
    for name in ("inputs/freeze.json", "experiments/budget-controls-v2/freeze.json", "results/first-output-seals.json", "experiments/budget-controls-v2/results/first-output-seals.json"):
        manifest = json.loads((ROOT / name).read_text())
        for path, expected in manifest["files"].items():
            assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == expected, (name, path)
    target = ROOT / "dist"
    expected = {"index.html", "app.js", "policy.js", "style.css", "404.html", ".nojekyll", "data/index.json", "data/overview.json"}
    expected.update("data/cases/" + row["id"] + ".json" for row in json.loads((target / "data/index.json").read_text()))
    expected.update("fonts/" + path.name for path in (ROOT / "website/fonts").iterdir() if path.is_file())
    actual = {str(path.relative_to(target)) for path in target.rglob("*") if path.is_file()}
    assert actual == expected, {"unexpected": sorted(actual - expected), "missing": sorted(expected - actual)}
    assert not any("qa" in Path(path).parts or "analysis" in Path(path).parts or path.endswith((".py", ".pdf", ".zip")) for path in actual)
    report = {"passed": True, "runtime_files": len(actual), "all_scientific_input_and_first_output_seals_unchanged": True,
              "private_qa_and_owner_context_excluded": True,
              "scope": "Exact static runtime allowlist and sealed scientific bytes, not publication or browser QA."}
    (ROOT / "analysis/release-validation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
