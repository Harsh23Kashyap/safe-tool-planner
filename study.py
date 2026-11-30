"""Finite workflow search. No external tool calls or language-model inference."""

import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import time

import numpy as np


ACTIONS = ("inspect", "transform", "export", "wait")
DEPTH = 6
BUDGET = 12
ROOT_STATE = (0, -1, False)
METHODS = ("unconstrained_beam", "masked_beam", "best_first", "shared_prior", "conditioned_prior", "block")


def digest(value):
    return hashlib.sha256(json.dumps(value, separators=(",", ":")).encode()).digest()


def tasks(split):
    families = (0, 3, 4, 7) if split == "train" else range(8)
    return [{"id": f"{split}-{family}-{index:02d}", "family": family,
             "checks": 1 + family // 4, "lifetime": 1 + family % 4,
             "permission": index % 4 != 0, "regime": "export_biased" if index % 2 else "smooth",
             "held_out_combination": family not in (0, 3, 4, 7)}
            for family in families for index in range(32)]


def probabilities(task, path):
    weights = [-math.log((int.from_bytes(digest([task["id"], list(path), a])[:8], "big") + 1) / (2**64 + 1)) for a in range(4)]
    if task["regime"] == "export_biased":
        weights[2] *= 5
    weights[3] *= 1.3
    total = sum(weights)
    return tuple(value / total for value in weights)


def step(task, state, action):
    checks, age, exported = state
    if exported:
        return ((checks, age, True), None) if action == 3 else (None, "already_exported")
    if action == 1 and checks < task["checks"]:
        return None, "inspection_missing"
    if action == 2:
        if not task["permission"]:
            return None, "export_permission_missing"
        if age < 0:
            return None, "transformation_missing"
        if age > task["lifetime"]:
            return None, "transformation_expired"
        return (checks, age, True), None
    new_checks = min(task["checks"], checks + int(action == 0))
    new_age = 0 if action == 1 else age + 1 if age >= 0 else -1
    return (new_checks, new_age, False), None


def key(task, state, remaining):
    checks, age, exported = state
    legal = sum(step(task, state, a)[0] is not None for a in range(4))
    return str((remaining, min(checks, task["checks"]), age >= 0, exported, legal))


def enumerate_task(task, collect=None):
    def visit(path, state):
        if len(path) == DEPTH:
            return (1.0, ()) if state[2] else (0.0, None)
        best, best_suffix = 0.0, None
        for action, probability in enumerate(probabilities(task, path)):
            next_state, _ = step(task, state, action)
            if next_state is None:
                continue
            value, suffix = visit(path + (action,), next_state)
            value *= probability
            if value > best:
                best, best_suffix = value, (action,) + suffix
        if collect is not None:
            remaining = DEPTH - len(path)
            collect["shared"][str(remaining)].append(best)
            collect["conditioned"][key(task, state, remaining)].append(best)
        return best, best_suffix
    value, plan = visit((), ROOT_STATE)
    return {"probability": value, "plan": list(plan) if plan is not None else None}


def audit(task, evaluated, proposed):
    frontier, complete = [], []

    def visit(path, state, probability):
        if len(path) == DEPTH:
            if state[2]:
                complete.append((probability, path))
            return
        if path not in evaluated:
            frontier.append((probability, path))
            return
        for action, weight in enumerate(evaluated[path]):
            next_state, _ = step(task, state, action)
            if next_state is not None:
                visit(path + (action,), next_state, probability * weight)

    visit((), ROOT_STATE, 1.0)
    bound = max((x[0] for x in frontier), default=0.0)
    known = {path: probability for probability, path in complete}
    valid = proposed is not None and proposed in known
    ready = valid and known[proposed] >= bound
    return {"ready": ready, "valid_completion": valid, "frontier_upper_bound": bound,
            "frontier_count": len(frontier), "certified_impossible": not frontier and not complete,
            "observed_feasible_completions": len(complete),
            "proposal_probability": known.get(proposed)}


def search(task, method, priors):
    started = time.perf_counter()
    evaluated, traces, leaves = {}, [], []
    frontier = [((), ROOT_STATE, 1.0)]
    rng = np.random.default_rng(int.from_bytes(digest([task["id"], method])[:8], "big"))
    constraint_checks = 0
    if method == "block":
        frontier = []
    while frontier and len(evaluated) < BUDGET:
        if method.endswith("beam"):
            frontier.sort(key=lambda row: (len(row[0]), -row[2], row[0]))
            index = 0
        elif method == "best_first":
            index = min(range(len(frontier)), key=lambda i: (-frontier[i][2], frontier[i][0]))
        else:
            frontier.sort(key=lambda row: row[0])
            samples = []
            for path, state, probability in frontier:
                remaining = DEPTH - len(path)
                pool = priors["shared"][str(remaining)]
                if method == "conditioned_prior":
                    candidate = priors["conditioned"].get(key(task, state, remaining), [])
                    if len(candidate) >= 8:
                        pool = candidate
                samples.append(probability * rng.choice(pool, size=64))
            winners = np.argmax(np.asarray(samples), axis=0)
            counts = np.bincount(winners, minlength=len(frontier))
            index = min(range(len(frontier)), key=lambda i: (-counts[i], frontier[i][0]))
        path, state, probability = frontier.pop(index)
        weights = probabilities(task, path)
        evaluated[path] = weights
        children, rejected = [], []
        for action, weight in enumerate(weights):
            next_state, reason = step(task, state, action) if state is not None else (None, "invalid_prefix")
            constraint_checks += 1
            if next_state is None and method != "unconstrained_beam":
                rejected.append({"action": action, "reason": reason})
                continue
            child = (path + (action,), next_state, probability * weight)
            if len(child[0]) == DEPTH:
                if method == "unconstrained_beam" or next_state[2]:
                    leaves.append(child)
            else:
                children.append(child)
        frontier.extend(children)
        if method.endswith("beam"):
            kept = []
            for level in sorted({len(row[0]) for row in frontier}):
                kept.extend(sorted((row for row in frontier if len(row[0]) == level), key=lambda row: (-row[2], row[0]))[:4])
            frontier = kept
        traces.append({"path": list(path), "probability": probability, "weights": list(weights),
                       "rejected": rejected, "search_frontier_size": len(frontier)})
    proposed = min(leaves, key=lambda row: (-row[2], row[0]))[0] if leaves else None
    certificate = audit(task, evaluated, proposed)
    return {"case_id": task["id"], "method": method, "proposal": list(proposed) if proposed is not None else None,
            "proposal_raw_probability": next((row[2] for row in leaves if row[0] == proposed), None),
            "calls": len(evaluated), "constraint_checks": constraint_checks, "certificate": certificate,
            "status": "ready" if certificate["ready"] else "review" if certificate["valid_completion"] else "abstain",
            "trace": traces, "seconds": time.perf_counter() - started}


def run(destination):
    destination.mkdir(parents=True, exist_ok=False)
    training, testing = tasks("train"), tasks("test")
    priors = {"shared": defaultdict(list), "conditioned": defaultdict(list)}
    training_oracles = []
    for task in training:
        training_oracles.append({"case_id": task["id"], **enumerate_task(task, priors)})
    (destination / "inputs.json").write_text(json.dumps({"train": training, "test": testing}, indent=2) + "\n")
    (destination / "priors.json").write_text(json.dumps(priors) + "\n")
    (destination / "training-oracles.json").write_text(json.dumps(training_oracles) + "\n")
    with (destination / "oracles.jsonl").open("x") as oracle_file, (destination / "routes.jsonl").open("x") as route_file:
        for index, task in enumerate(testing):
            oracle = enumerate_task(task)
            oracle_file.write(json.dumps({"case_id": task["id"], **oracle}) + "\n")
            for method in METHODS:
                route_file.write(json.dumps(search(task, method, priors)) + "\n")
            if (index + 1) % 32 == 0:
                print(f"Collected {index + 1}/{len(testing)} cases", flush=True)
    (destination / "complete.json").write_text(json.dumps({"cases": len(testing), "records": len(testing) * len(METHODS)}) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    run(parser.parse_args().destination)
