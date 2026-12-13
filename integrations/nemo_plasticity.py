"""Generate reversible experiment proposals, never execute or authorize changes."""
import json
import argparse
from pathlib import Path

ALLOWED = {"snapshot", "diagnostics", "recommendations", "verify_gate", "verify_memory"}

def propose(analysis):
    if analysis.get("schemaVersion") != 1:
        raise ValueError("Unsupported analysis schema")
    proposals = []
    for row in analysis.get("results", []):
        op = row.get("operation")
        if op not in ALLOWED:
            continue
        failures = row.get("reportedOutcomes", {}).get("failed", 0)
        if type(failures) is not int or failures < 1:
            continue
        proposals.append({
            "operation": op,
            "priority": "high" if failures >= 2 else "normal",
            "hypothesis": "A reproducible defect may explain reported failures",
            "steps": ["Verify source evidence", "Reproduce failure on pinned baseline",
                      "Develop minimal isolated patch", "Run regression tests"],
            "acceptance": ["Original failure reproduced", "Target test passes",
                           "Existing regression tests pass", "Authorization verified"],
            "rollback": "Discard isolated patch or revert reviewed change",
            "status": "proposed",
            "executionAuthorized": False
        })
    return {"schemaVersion": 1, "sourceAuthenticityVerified": False,
            "proposals": proposals, "executionEnabled": False}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        result = propose({"schemaVersion":1,"results":[{"operation":"snapshot","reportedOutcomes":{"failed":2}}]})
        assert len(result["proposals"]) == 1
        assert result["proposals"][0]["priority"] == "high"
        assert not result["proposals"][0]["executionAuthorized"]
        assert not propose({"schemaVersion":1,"results":[]})["proposals"]
        print("Plasticity self-test passed")
    elif args.input:
        print(json.dumps(propose(json.loads(Path(args.input).read_text(encoding="utf-8"))), indent=2))
    else:
        parser.error("Supply input or --self-test")
