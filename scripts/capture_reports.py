"""Capture the two public synthetic CLI reports from the pinned software checkout."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, help="Clean public Aevotum checkout with the pinned tools installed")
    source = parser.parse_args().checkout.resolve()
    pin = json.loads((CONTENT / "project.json").read_text())["checkpoint"]
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source, text=True).strip()
    changes = subprocess.check_output(["git", "status", "--porcelain"], cwd=source, text=True)
    if revision != pin or changes:
        parser.error("Use a clean checkout at the public checkpoint in content/project.json.")
    with tempfile.TemporaryDirectory(prefix="aevotum-site-demo-") as work:
        capture = Path(work) / "evidence"
        subprocess.run([sys.executable, "scripts/evidence_demo.py", "--output", str(capture)], cwd=source, check=True)
        scenarios = json.loads((capture / "results.json").read_text())["scenarios"]
        sample = next(s for s in scenarios if s["scenario"] == "recovery")
        genesis = sample["external_trusted_genesis"]
        endpoint = sample["external_expected_endpoint"]
        count, height, digest = endpoint.split(":")
        changed = f"{count}:{int(height)+1}:{digest}"
        accepted = json.loads((capture / "recovery-verified.json").read_text())
        reject = subprocess.run(
            [str(source / "target/debug/aevotum"), "evidence", "verify", str(capture / "recovery.evidence"), genesis, changed],
            capture_output=True, text=True,
        )
        rejected = json.loads(reject.stdout)
        if accepted["outcome"] != "verified" or reject.returncode != 2 or rejected["error"]["code"] != "ENDPOINT_MISMATCH":
            raise ValueError("Unexpected CLI outcome. Review the capture before publishing.")
        records = {
            "matched": accepted, "mismatched": rejected,
            "demo": {"source": pin, "scenario": "recovery", "synthetic": True,
                     "trusted_genesis": genesis, "recorded_endpoint": endpoint, "different_endpoint": changed},
        }
        for name, data in records.items():
            (CONTENT / (name + ".json")).write_text(json.dumps(data, indent=2) + "\n")
    print("Captured both synthetic reports at", pin)


if __name__ == "__main__":
    main()
