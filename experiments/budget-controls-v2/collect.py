import json
from pathlib import Path
import sys
import time


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
import study


def distance(task, state):
    if state[2]:
        return 0
    return max(0, task["checks"] - state[0]) + int(state[1] < 0 or state[1] > task["lifetime"]) + 1


def conventional(task, method):
    start = time.perf_counter()
    frontier = [((), study.ROOT_STATE, 1.)]
    evaluated, leaves, traces = {}, [], []
    while frontier and len(evaluated) < 12:
        if method == "goal_distance":
            index = min(range(len(frontier)), key=lambda i: (distance(task, frontier[i][1]), -frontier[i][2], frontier[i][0]))
        else:
            index = min(range(len(frontier)), key=lambda i: (len(frontier[i][0]), -frontier[i][2], frontier[i][0]))
        path, state, probability = frontier.pop(index)
        weights = study.probabilities(task, path)
        evaluated[path] = weights
        rejected = []
        for action, weight in enumerate(weights):
            next_state, reason = study.step(task, state, action)
            if next_state is None:
                rejected.append({"action": action, "reason": reason})
                continue
            child = (path + (action,), next_state, probability * weight)
            if len(child[0]) == 6:
                if next_state[2]:
                    leaves.append(child)
            else:
                frontier.append(child)
        if method.startswith("beam_width"):
            width = int(method[-1])
            keep = []
            for depth in sorted({len(row[0]) for row in frontier}):
                keep.extend(sorted((row for row in frontier if len(row[0]) == depth), key=lambda row: (-row[2], row[0]))[:width])
            frontier = keep
        traces.append({"path": list(path), "probability": probability, "weights": list(weights), "rejected": rejected,
                       "search_frontier_size": len(frontier)})
    proposal = min(leaves, key=lambda row: (-row[2], row[0]))[0] if leaves else None
    certificate = study.audit(task, evaluated, proposal)
    return {"case_id": task["id"], "method": method, "proposal": list(proposal) if proposal is not None else None,
            "proposal_raw_probability": next((row[2] for row in leaves if row[0] == proposal), None),
            "calls": len(evaluated), "constraint_checks": 4 * len(evaluated), "certificate": certificate,
            "status": "ready" if certificate["ready"] else "review" if certificate["valid_completion"] else "abstain",
            "trace": traces, "seconds": time.perf_counter() - start}


def main():
    destination = HERE / "results"
    destination.mkdir(exist_ok=False)
    cases = json.loads((HERE / "cohort.json").read_text())
    priors = json.loads((ROOT / "results/priors.json").read_text())
    with (destination / "routes.jsonl").open("x") as routes, (destination / "oracles.jsonl").open("x") as oracles:
        for index, case in enumerate(cases):
            oracles.write(json.dumps({"case_id": case["id"], **study.enumerate_task(case)}) + "\n")
            for method in study.METHODS:
                routes.write(json.dumps(study.search(case, method, priors)) + "\n")
            for method in ("beam_width1", "beam_width2", "goal_distance"):
                routes.write(json.dumps(conventional(case, method)) + "\n")
            if (index + 1) % 32 == 0:
                print(f"Collected {index + 1}/256", flush=True)
    (destination / "complete.json").write_text(json.dumps({"cases": len(cases), "records": len(cases) * 9}) + "\n")


if __name__ == "__main__":
    main()
