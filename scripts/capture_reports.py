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
        capture = Path(work) / "preview"
        subprocess.run([sys.executable, "scripts/preview_reports.py", "--output", str(capture)], cwd=source, check=True)
        catalog = json.loads((capture / "cases.json").read_bytes())
        accepted = json.loads((capture / "matched.json").read_bytes())
        rejected = json.loads((capture / "mismatched.json").read_bytes())
        if (accepted["outcome"] != "verified" or rejected["error"]["code"] != "ENDPOINT_MISMATCH"
                or accepted["input_digest"] != rejected["input_digest"]):
            raise ValueError("Unexpected captured response pair")
        (CONTENT / "verification-report-v1.json").write_bytes((capture / "verification-report-v1.json").read_bytes())
        records = {
            "matched": accepted, "mismatched": rejected,
            "demo": {"source": pin, "scenario": "recovery", "synthetic": True,
                     "trusted_genesis": catalog["trusted_genesis"], "recorded_endpoint": catalog["endpoints"]["recovery"],
                     "different_endpoint": catalog["endpoints"]["different-height"], "input_digest": accepted["input_digest"]},
        }
        for name, data in records.items():
            (CONTENT / (name + ".json")).write_text(json.dumps(data, indent=2) + "\n")
    print("Captured both synthetic reports at", pin)


if __name__ == "__main__":
    main()
