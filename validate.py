"""Reconstruct workflow outcomes without importing the producer."""

from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def weights(case, prefix):
    values = []
    for action in range(4):
        raw = json.dumps([case["id"], list(prefix), action], separators=(",", ":")).encode()
        integer = int.from_bytes(hashlib.sha256(raw).digest()[:8], "big")
        values.append(-math.log((integer + 1) / (2**64 + 1)))
    if case["regime"] == "export_biased":
        values[2] *= 5
    values[3] *= 1.3
    denominator = sum(values)
    return tuple(value / denominator for value in values)


def valid_prefix(case, prefix):
    inspected = 0
    transformed_at = None
    exported = False
    for position, action in enumerate(prefix):
        if exported and action != 3:
            return False, False
        if exported:
            continue
        if action == 0:
            inspected = min(case["checks"], inspected + 1)
        elif action == 1:
            if inspected < case["checks"]:
                return False, False
            transformed_at = position
        elif action == 2:
            age = position - transformed_at - 1 if transformed_at is not None else None
            if not case["permission"] or age is None or age > case["lifetime"]:
                return False, False
            exported = True
        elif action != 3:
            raise AssertionError("unknown action")
    return True, exported and len(prefix) == 6


def oracle(case):
    stack = [((), 1.0)]
    complete = []
    while stack:
        prefix, probability = stack.pop()
        if len(prefix) == 6:
            if valid_prefix(case, prefix)[1]:
                complete.append((probability, prefix))
            continue
        distribution = weights(case, prefix)
        for action in range(4):
            child = prefix + (action,)
            if valid_prefix(case, child)[0]:
                stack.append((child, probability * distribution[action]))
    return min(complete, key=lambda row: (-row[0], row[1])) if complete else (0.0, None)


def reconstruct_certificate(case, evaluations, proposal):
    stack = [((), 1.0)]
    frontier = []
    complete = {}
    while stack:
        prefix, probability = stack.pop()
        if len(prefix) == 6:
            if valid_prefix(case, prefix)[1]:
                complete[prefix] = probability
            continue
        if prefix not in evaluations:
            frontier.append(probability)
            continue
        for action, weight in enumerate(weights(case, prefix)):
            child = prefix + (action,)
            if valid_prefix(case, child)[0]:
                stack.append((child, probability * weight))
    bound = max(frontier, default=0.)
    valid = proposal is not None and proposal in complete
    return {"ready": valid and complete[proposal] >= bound,
            "valid_completion": valid, "frontier_upper_bound": bound,
            "frontier_count": len(frontier), "certified_impossible": not frontier and not complete,
            "observed_feasible_completions": len(complete), "proposal_probability": complete.get(proposal)}


def main():
    freeze = json.loads((ROOT / "inputs/freeze.json").read_text())
    for name, expected in freeze["files"].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected, name
    cohort = json.loads((ROOT / "inputs/cohort.json").read_text())
    assert json.loads((ROOT / "results/inputs.json").read_text()) == cohort
    assert len(cohort["train"]) == 128 and len(cohort["test"]) == 256
    assert not ({row["id"] for row in cohort["train"]} & {row["id"] for row in cohort["test"]})
    cases = {row["id"]: row for row in cohort["test"]}
    saved_oracles = {row["case_id"]: row for row in map(json.loads, (ROOT / "results/oracles.jsonl").read_text().splitlines())}
    exact = {}
    for identifier, case in cases.items():
        probability, path = oracle(case)
        stored = saved_oracles[identifier]
        assert math.isclose(probability, stored["probability"], rel_tol=1e-12, abs_tol=1e-15)
        assert (list(path) if path else None) == stored["plan"]
        exact[identifier] = probability
    records = list(map(json.loads, (ROOT / "results/routes.jsonl").read_text().splitlines()))
    assert len(records) == 1536
    unique = set()
    checked_traces = 0
    for row in records:
        case = cases[row["case_id"]]
        identity = (row["case_id"], row["method"])
        assert identity not in unique
        unique.add(identity)
        evaluations = set()
        known_prefixes = {()}
        for trace in row["trace"]:
            prefix = tuple(trace["path"])
            assert prefix in known_prefixes and prefix not in evaluations and len(prefix) < 6
            if row["method"] != "unconstrained_beam":
                assert valid_prefix(case, prefix)[0]
            evaluations.add(prefix)
            expected = weights(case, prefix)
            assert all(math.isclose(a, b, rel_tol=1e-14) for a, b in zip(expected, trace["weights"], strict=True))
            path_probability = 1.
            for index, action in enumerate(prefix):
                path_probability *= weights(case, prefix[:index])[action]
            assert math.isclose(path_probability, trace["probability"], rel_tol=1e-12)
            known_prefixes.update(prefix + (action,) for action in range(4))
            checked_traces += 1
        assert row["calls"] == len(evaluations) <= 12
        assert row["constraint_checks"] == len(evaluations) * 4
        proposal = tuple(row["proposal"]) if row["proposal"] is not None else None
        certificate = reconstruct_certificate(case, evaluations, proposal)
        for field, value in certificate.items():
            actual = row["certificate"][field]
            if isinstance(value, float):
                assert math.isclose(actual, value, rel_tol=1e-12, abs_tol=1e-15), (identity, field)
            else:
                assert actual == value, (identity, field)
        if certificate["ready"]:
            assert math.isclose(certificate["proposal_probability"], exact[case["id"]], rel_tol=1e-12)
        expected_status = "ready" if certificate["ready"] else "review" if certificate["valid_completion"] else "abstain"
        assert row["status"] == expected_status
    methods = {"unconstrained_beam", "masked_beam", "best_first", "shared_prior", "conditioned_prior", "block"}
    assert unique == {(identifier, method) for identifier in cases for method in methods}
    report = {"passed": True, "cases": len(cases), "method_records": len(records), "evaluations_checked": checked_traces,
              "frozen_inputs_unchanged": True, "independent_oracles_and_certificates": True,
              "scope": "Exact workflow probabilities, feasibility, optima, trace evaluations and frontier certificates; does not independently reimplement acquisition or fit training priors."}
    (ROOT / "results/validation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
