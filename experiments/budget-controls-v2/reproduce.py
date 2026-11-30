import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def main():
    spec = importlib.util.spec_from_file_location("frozen_followup", HERE / "collect.py")
    producer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(producer)
    with tempfile.TemporaryDirectory() as directory:
        temporary = Path(directory)
        (temporary / "cohort.json").write_bytes((HERE / "cohort.json").read_bytes())
        producer.HERE = temporary
        producer.main()
        for name in ("oracles.jsonl", "complete.json"):
            assert (temporary / "results" / name).read_bytes() == (HERE / "results" / name).read_bytes()
        original = [json.loads(line) for line in (HERE / "results/routes.jsonl").read_text().splitlines()]
        fresh = [json.loads(line) for line in (temporary / "results/routes.jsonl").read_text().splitlines()]
        for left, right in zip(original, fresh, strict=True):
            left.pop("seconds")
            right.pop("seconds")
            assert left == right, (left["case_id"], left["method"])
    seals = json.loads((HERE / "results/first-output-seals.json").read_text())
    for name, expected in seals["files"].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected
    report = {"passed": True, "records_exact_excluding_timing": len(original), "other_files_byte_identical": 2,
              "first_outputs_unchanged": len(seals["files"]), "timing_equality_claimed": False,
              "output_redirection": "Only HERE is redirected to a temporary output/cohort directory; ROOT, frozen collector and algorithms are unchanged."}
    (HERE / "results/reproduction.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
