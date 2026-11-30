"""Check a personal plan against a frozen, simulated workflow policy."""

import argparse
import hashlib
import json
from pathlib import Path

from validate import valid_prefix, weights


ROOT = Path(__file__).resolve().parent
ACTIONS = ("inspect", "transform", "export", "wait")
SCHEMA = "safe-tool-planner-packet-v1"


def cases():
    paths = (ROOT / "inputs/cohort.json", ROOT / "experiments/budget-controls-v2/cohort.json")
    first = json.loads(paths[0].read_text())["test"]
    second = json.loads(paths[1].read_text())
    return {row["id"]: row for row in first + second}


def protocol_hash():
    return hashlib.sha256((ROOT / "PROTOCOL.md").read_bytes()).hexdigest()


def packet(case_id, plan, note=""):
    return {"schema": SCHEMA, "case_id": case_id, "protocol_sha256": protocol_hash(),
            "plan": list(plan), "note": note, "kind": "personal-sandbox-plan-not-study-result"}


def check(document):
    if not isinstance(document, dict) or set(document) != {"schema", "case_id", "protocol_sha256", "plan", "note", "kind"}:
        raise ValueError("Packet fields do not match the versioned schema")
    if document["schema"] != SCHEMA or document["kind"] != "personal-sandbox-plan-not-study-result":
        raise ValueError("Unsupported packet schema or result type")
    if document["protocol_sha256"] != protocol_hash():
        raise ValueError("Stale or modified protocol reference")
    if not isinstance(document["note"], str) or len(document["note"]) > 2000:
        raise ValueError("Note must contain at most 2,000 characters")
    if not isinstance(document["case_id"], str) or document["case_id"] not in cases():
        raise ValueError("Unknown frozen case")
    plan = document["plan"]
    if not isinstance(plan, list) or len(plan) > 6 or any(not isinstance(action, str) or action not in ACTIONS for action in plan):
        raise ValueError("Plan must contain zero to six known actions")
    case = cases()[document["case_id"]]
    path = tuple(ACTIONS.index(action) for action in plan)
    first_invalid = None
    probability = 1.
    for position, action in enumerate(path):
        probability *= weights(case, path[:position])[action]
        if not valid_prefix(case, path[:position + 1])[0] and first_invalid is None:
            first_invalid = {"step": position + 1, "action": ACTIONS[action]}
    legal, completed = valid_prefix(case, path)
    return {"schema_valid": True, "case_id": case["id"], "policy": {name: case[name] for name in ("checks", "lifetime", "permission")},
            "legal_prefix": legal, "completed": completed, "first_invalid": first_invalid,
            "raw_probability": probability, "optimality_certified": False,
            "kind": "personal-sandbox-plan-not-study-result", "external_actions_executed": 0}


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("create")
    create.add_argument("case_id")
    create.add_argument("actions", nargs="*")
    create.add_argument("--output", type=Path, required=True)
    verify = commands.add_parser("check")
    verify.add_argument("packet", type=Path)
    args = parser.parse_args()
    if args.command == "create":
        document = packet(args.case_id, args.actions)
        receipt = check(document)
        with args.output.open("x") as stream:
            json.dump(document, stream, indent=2)
            stream.write("\n")
    else:
        receipt = check(json.loads(args.packet.read_text()))
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
