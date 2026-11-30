import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parent


def main():
    with tempfile.TemporaryDirectory() as directory:
        destination = Path(directory) / "fresh"
        subprocess.run([sys.executable, str(ROOT / "study.py"), str(destination)], cwd=ROOT, check=True)
        for name in ("inputs.json", "priors.json", "training-oracles.json", "oracles.jsonl", "complete.json"):
            assert (destination / name).read_bytes() == (ROOT / "results" / name).read_bytes(), name
        original = [json.loads(line) for line in (ROOT / "results/routes.jsonl").read_text().splitlines()]
        fresh = [json.loads(line) for line in (destination / "routes.jsonl").read_text().splitlines()]
        for left, right in zip(original, fresh, strict=True):
            left.pop("seconds")
            right.pop("seconds")
            assert left == right, (left["case_id"], left["method"])
    seals = json.loads((ROOT / "results/first-output-seals.json").read_text())
    for name, expected in seals["files"].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected
    report = {"passed": True, "records_exact_excluding_timing": len(original), "other_files_byte_identical": 5,
              "first_output_files_unchanged": len(seals["files"]), "timing_equality_claimed": False}
    (ROOT / "results/reproduction.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
