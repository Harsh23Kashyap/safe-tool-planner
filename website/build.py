import hashlib
import json
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]
WEBSITE = ROOT / "website"


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, separators=(",", ":")) + "\n")


def project():
    sources = [("original", ROOT / "results", json.loads((ROOT / "inputs/cohort.json").read_text())["test"]),
               ("followup", ROOT / "experiments/budget-controls-v2/results", json.loads((ROOT / "experiments/budget-controls-v2/cohort.json").read_text()))]
    index = []
    projected = {}
    for cohort, directory, cases in sources:
        records = {}
        for row in map(json.loads, (directory / "routes.jsonl").read_text().splitlines()):
            records.setdefault(row["case_id"], {})[row["method"]] = row
        oracles = {row["case_id"]: row for row in map(json.loads, (directory / "oracles.jsonl").read_text().splitlines())}
        for case in cases:
            item = {**case, "cohort": cohort}
            projected[case["id"]] = {"case": item, "methods": records[case["id"]], "oracle": oracles[case["id"]]}
            index.append(item)
            write(WEBSITE / "data/cases" / (case["id"] + ".json"), projected[case["id"]])
    followup = [value for value in projected.values() if value["case"]["cohort"] == "followup"]
    rules = {
        "missed_completion": lambda row: not row["methods"]["conditioned_prior"]["certificate"]["valid_completion"] and row["methods"]["goal_distance"]["certificate"]["valid_completion"],
        "higher_likelihood": lambda row: row["methods"]["conditioned_prior"]["certificate"]["valid_completion"] and row["methods"]["goal_distance"]["certificate"]["valid_completion"] and row["methods"]["conditioned_prior"]["proposal_raw_probability"] > row["methods"]["goal_distance"]["proposal_raw_probability"],
        "certified_optimum": lambda row: row["methods"]["best_first"]["certificate"]["ready"],
        "permission_denied": lambda row: not row["case"]["permission"],
    }
    examples = {}
    for name, predicate in rules.items():
        eligible = [row["case"]["id"] for row in followup if predicate(row)]
        selected = min(eligible, key=lambda identifier: hashlib.sha256(identifier.encode()).hexdigest())
        examples[name] = {"id": selected, "eligible_cases": len(eligible), "selection": "Post-hoc minimum SHA256 case identity among the explicitly named outcome set; illustrative, not representative."}
    write(WEBSITE / "data/index.json", index)
    overview = {"protocol_sha256": hashlib.sha256((ROOT / "PROTOCOL.md").read_bytes()).hexdigest(),
                "original": json.loads((ROOT / "results/summary.json").read_text()),
                "followup": json.loads((ROOT / "experiments/budget-controls-v2/results/summary.json").read_text()),
                "examples": examples, "opening_id": examples["missed_completion"]["id"], "cases": len(index), "records": 3840}
    write(WEBSITE / "data/overview.json", overview)
    write(ROOT / "analysis/website-example-selection.json", examples)
    print(json.dumps({"cases": len(index), "records": 3840, "opening": overview["opening_id"]}))


def release():
    target = ROOT / "dist"
    if target.exists():
        shutil.rmtree(target)
    target.mkdir()
    for name in ("index.html", "app.js", "policy.js", "style.css", "404.html"):
        shutil.copy2(WEBSITE / name, target / name)
    for name in ("data", "fonts"):
        shutil.copytree(WEBSITE / name, target / name)
    page = (target / "index.html").read_text().replace("<!--EDITOR-->", (WEBSITE / "editor.html").read_text())
    page = page.replace('<style id="ui-page-styles"></style>', '<style id="ui-page-styles">' + (target / "style.css").read_text() + '</style>')
    digest = hashlib.sha256((target / "app.js").read_bytes()).hexdigest()[:16]
    page = page.replace('src="app.js"', 'src="app.js?v=' + digest + '"')
    policy_hash=hashlib.sha256((target / "policy.js").read_bytes()).hexdigest()[:16]
    page=page.replace('src="policy.js"','src="policy.js?v='+policy_hash+'"')
    (target / "index.html").write_text(page)
    (target / ".nojekyll").touch()


if __name__ == "__main__":
    project()
    if (WEBSITE / "index.html").exists():
        release()
