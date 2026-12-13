"""Explicit local bridge to a reviewed Green Rose checkout."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

PIN = "a0bdbe821a73cf12a0371bd5ed4c139cdb34adce"
ALLOWED = {"snapshot", "diagnostics", "recommendations", "verify_gate", "verify_memory"}

def invoke(checkout, operation):
    root = Path(checkout).resolve()
    if operation not in ALLOWED:
        raise ValueError("Unsupported operation")
    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args], text=True, timeout=15).strip()
    if git("rev-parse", "HEAD") != PIN or git("status", "--porcelain", "--untracked-files=all"):
        raise ValueError("Provider must be a clean checkout of the pinned commit")
    contract = json.loads((root / "gro-core/nemo-bridge.json").read_text())
    if contract.get("schemaVersion") != 1 or operation not in contract["capabilities"]:
        raise ValueError("Incompatible provider contract")
    result = subprocess.run([sys.executable, "-I", str(root / "gro-core/actuator.py"), operation],
                            cwd=root, capture_output=True, text=True, timeout=45)
    if result.returncode:
        raise RuntimeError("Provider operation failed: " + result.stderr)
    return json.loads(result.stdout)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout")
    parser.add_argument("operation", choices=sorted(ALLOWED))
    args = parser.parse_args()
    print(json.dumps(invoke(args.checkout, args.operation), indent=2))
