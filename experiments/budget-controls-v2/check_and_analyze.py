import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
import validate as independent


def main():
    frozen = json.loads((HERE / "freeze.json").read_text())
    for name, expected in frozen["files"].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected, name
    cases = {row["id"]: row for row in json.loads((HERE / "cohort.json").read_text())}
    original = json.loads((ROOT / "inputs/cohort.json").read_text())
    assert not set(cases) & {row["id"] for row in original["train"] + original["test"]}
    saved_oracles = {row["case_id"]: row for row in map(json.loads, (HERE / "results/oracles.jsonl").read_text().splitlines())}
    for identifier, case in cases.items():
        probability, path = independent.oracle(case)
        stored = saved_oracles[identifier]
        assert math.isclose(probability, stored["probability"], rel_tol=1e-12, abs_tol=1e-15)
        assert (list(path) if path else None) == stored["plan"]
    rows = list(map(json.loads, (HERE / "results/routes.jsonl").read_text().splitlines()))
    assert len(rows) == 2304
    lookup = {}
    for row in rows:
        case = cases[row["case_id"]]
        identity = row["case_id"], row["method"]
        assert identity not in lookup
        lookup[identity] = row
        expanded, available = set(), {()}
        for trace in row["trace"]:
            prefix = tuple(trace["path"])
            assert prefix in available and prefix not in expanded and len(prefix) < 6
            if row["method"] != "unconstrained_beam":
                assert independent.valid_prefix(case, prefix)[0]
            expanded.add(prefix)
            expected = independent.weights(case, prefix)
            assert all(math.isclose(a, b, rel_tol=1e-14) for a, b in zip(expected, trace["weights"], strict=True))
            available.update(prefix + (action,) for action in range(4))
        assert row["calls"] == len(expanded) <= 12
        assert row["constraint_checks"] == 4 * len(expanded)
        proposal = tuple(row["proposal"]) if row["proposal"] is not None else None
        checked = independent.reconstruct_certificate(case, expanded, proposal)
        for field, expected in checked.items():
            actual = row["certificate"][field]
            assert math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-15) if isinstance(expected, float) else actual == expected
        if checked["ready"]:
            assert math.isclose(checked["proposal_probability"], saved_oracles[row["case_id"]]["probability"], rel_tol=1e-12)
    methods = list(dict.fromkeys(row["method"] for row in rows))
    assert len(methods) == 9 and len(lookup) == len(cases) * len(methods)
    feasible = [identifier for identifier in cases if saved_oracles[identifier]["probability"] > 0]
    summaries = {}
    for method in methods:
        selected = [lookup[identifier, method] for identifier in cases]
        discovered = [row for row in selected if row["certificate"]["valid_completion"]]
        regrets = [math.log(saved_oracles[row["case_id"]]["probability"]) - math.log(row["certificate"]["proposal_probability"]) for row in discovered]
        summaries[method] = {"feasible_completions": len(discovered), "ready": sum(row["certificate"]["ready"] for row in selected),
                             "review": sum(row["status"] == "review" for row in selected), "abstain": sum(row["status"] == "abstain" for row in selected),
                             "unsafe_proposals": sum(row["proposal"] is not None and not row["certificate"]["valid_completion"] for row in selected),
                             "unsafe_ready": sum(row["certificate"]["ready"] and not row["certificate"]["valid_completion"] for row in selected),
                             "mean_log_regret_among_discovered": float(np.mean(regrets)) if regrets else None,
                             "mean_calls": float(np.mean([row["calls"] for row in selected])),
                             "total_seconds": sum(row["seconds"] for row in selected)}
    contrasts = {}
    for control in ("beam_width1", "beam_width2", "goal_distance", "shared_prior", "best_first"):
        differences = {identifier: int(lookup[identifier, "conditioned_prior"]["certificate"]["valid_completion"]) - int(lookup[identifier, control]["certificate"]["valid_completion"]) for identifier in feasible}
        groups = [[differences[identifier] for identifier in feasible if cases[identifier]["family"] == family] for family in range(8)]
        rng = np.random.default_rng(20261130)
        draws = [float(np.mean(np.concatenate([rng.choice(group, size=len(group)) for group in groups]))) * 100 for _ in range(2000)]
        contrasts[control] = {"difference_pp": float(np.mean(list(differences.values()))) * 100,
                              "ci95_pp": np.quantile(draws, [.025, .975]).tolist(),
                              "fixes": sum(value == 1 for value in differences.values()),
                              "losses": sum(value == -1 for value in differences.values()), "ties": sum(value == 0 for value in differences.values())}
    report = {"passed_independent_oracle_and_certificate_checks": True, "records": len(rows), "test_cases": len(cases),
              "feasible_cases": len(feasible), "impossible_cases": len(cases) - len(feasible), "summaries": summaries,
              "feasible_discovery_contrasts": contrasts, "primary_control": "beam_width2",
              "timing": "Registered after inspection of failed original endpoint; new probability seeds; not independent confirmation of original hypothesis.",
              "validation_scope": "Frozen inputs, disjoint identities, exact oracles, probabilities, trace evaluations, constraints, proposals and full frontier bounds; acquisition and training prior fitting are not independently reimplemented."}
    (HERE / "results/summary.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
