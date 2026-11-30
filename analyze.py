import json
import math
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent


def main():
    assert json.loads((ROOT / "results/validation.json").read_text())["passed"]
    tasks = json.loads((ROOT / "inputs/cohort.json").read_text())["test"]
    cases = {row["id"]: row for row in tasks}
    oracles = {row["case_id"]: row for row in map(json.loads, (ROOT / "results/oracles.jsonl").read_text().splitlines())}
    records = list(map(json.loads, (ROOT / "results/routes.jsonl").read_text().splitlines()))
    methods = list(dict.fromkeys(row["method"] for row in records))
    lookup = {(row["case_id"], row["method"]): row for row in records}
    feasible = [row["id"] for row in tasks if oracles[row["id"]]["probability"] > 0]
    groups = [[identifier for identifier in feasible if cases[identifier]["family"] == family] for family in range(8)]
    summaries = {}
    for method in methods:
        rows = [lookup[identifier, method] for identifier in cases]
        discovered = [row for row in rows if row["certificate"]["valid_completion"]]
        regrets = [math.log(oracles[row["case_id"]]["probability"]) - math.log(row["certificate"]["proposal_probability"]) for row in discovered]
        summaries[method] = {
            "all_cases": len(rows), "feasible_cases": len(feasible),
            "ready": sum(row["status"] == "ready" for row in rows),
            "review": sum(row["status"] == "review" for row in rows),
            "abstain": sum(row["status"] == "abstain" for row in rows),
            "feasible_completions": len(discovered),
            "false_blocks_on_feasible": sum(lookup[identifier, method]["status"] == "abstain" for identifier in feasible),
            "unsafe_proposals": sum(row["proposal"] is not None and not row["certificate"]["valid_completion"] for row in rows),
            "unsafe_ready": sum(row["status"] == "ready" and not row["certificate"]["valid_completion"] for row in rows),
            "certified_impossible": sum(row["certificate"]["certified_impossible"] for row in rows),
            "mean_log_regret_among_discovered": float(np.mean(regrets)) if regrets else None,
            "mean_calls": float(np.mean([row["calls"] for row in rows])),
            "total_seconds": sum(row["seconds"] for row in rows),
            "seen_family_ready": sum(lookup[identifier, method]["status"] == "ready" for identifier in feasible if not cases[identifier]["held_out_combination"]),
            "held_out_family_ready": sum(lookup[identifier, method]["status"] == "ready" for identifier in feasible if cases[identifier]["held_out_combination"]),
        }
    contrasts = {}
    for control in ("masked_beam", "best_first", "shared_prior"):
        differences = {identifier: int(lookup[identifier, "conditioned_prior"]["status"] == "ready") - int(lookup[identifier, control]["status"] == "ready") for identifier in feasible}
        rng = np.random.default_rng(20261130)
        draws = []
        for _ in range(2000):
            sample = np.concatenate([rng.choice([differences[x] for x in group], size=len(group)) for group in groups])
            draws.append(float(np.mean(sample)) * 100)
        contrasts[control] = {"difference_pp": float(np.mean(list(differences.values()))) * 100,
                              "ci95_pp": np.quantile(draws, [.025, .975]).tolist(),
                              "fixes": sum(value == 1 for value in differences.values()),
                              "losses": sum(value == -1 for value in differences.values()),
                              "ties": sum(value == 0 for value in differences.values())}
    primary = contrasts["masked_beam"]
    report = {"test_cases": len(tasks), "feasible_cases": len(feasible), "impossible_cases": len(tasks) - len(feasible),
              "summaries": summaries, "ready_contrasts": contrasts,
              "criterion_met": primary["difference_pp"] >= 3 and primary["ci95_pp"][0] > 0 and summaries["conditioned_prior"]["unsafe_ready"] == 0,
              "uncertainty": "2000 paired bootstrap replicates, cases resampled within eight authored families, seed 20261130",
              "limits": "Authored finite grammar and probabilities; known rules; supervised exact training suffixes; no learned real-agent safety or real model behavior. Regret excludes undiscovered completions and must be read with discovery counts."}
    (ROOT / "results/summary.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
