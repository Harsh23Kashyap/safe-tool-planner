import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main():
    index = json.loads((ROOT / "website/data/index.json").read_text())
    assert len(index) == 512 and len({row["id"] for row in index}) == 512
    records_checked = 0
    for cohort, directory, tasks in (
        ("original", ROOT / "results", json.loads((ROOT / "inputs/cohort.json").read_text())["test"]),
        ("followup", ROOT / "experiments/budget-controls-v2/results", json.loads((ROOT / "experiments/budget-controls-v2/cohort.json").read_text())),
    ):
        records = {}
        for row in map(json.loads, (directory / "routes.jsonl").read_text().splitlines()):
            records.setdefault(row["case_id"], {})[row["method"]] = row
        oracles = {row["case_id"]: row for row in map(json.loads, (directory / "oracles.jsonl").read_text().splitlines())}
        for task in tasks:
            browser = json.loads((ROOT / "website/data/cases" / (task["id"] + ".json")).read_text())
            assert browser["case"] == {**task, "cohort": cohort}
            assert browser["methods"] == records[task["id"]]
            assert browser["oracle"] == oracles[task["id"]]
            assert browser["case"] in index
            records_checked += len(browser["methods"])
    overview = json.loads((ROOT / "website/data/overview.json").read_text())
    assert overview["protocol_sha256"] == hashlib.sha256((ROOT / "PROTOCOL.md").read_bytes()).hexdigest()
    assert overview["original"] == json.loads((ROOT / "results/summary.json").read_text())
    assert overview["followup"] == json.loads((ROOT / "experiments/budget-controls-v2/results/summary.json").read_text())
    for example in overview["examples"].values():
        assert any(row["id"] == example["id"] for row in index)
    assert records_checked == 3840
    report = {"passed": True, "cases": len(index), "full_method_records_equal": records_checked,
              "summary_and_protocol_hash_equal": True, "scope": "Full browser JSON projections and summary identity; visual rendering and JS policy parity require separate native checks."}
    (ROOT / "analysis/projection-validation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
