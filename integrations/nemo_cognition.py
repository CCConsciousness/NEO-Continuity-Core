"""Analyze verified operational outcomes; never modify policy or execute actions."""
import argparse
import json
from collections import Counter
from pathlib import Path

OPERATIONS = {"snapshot", "diagnostics", "recommendations", "verify_gate", "verify_memory"}

def analyze(records):
    counts = {op: Counter() for op in sorted(OPERATIONS)}
    seen = set()
    rejected = 0
    for record in records:
        if not isinstance(record, dict):
            rejected += 1
            continue
        op, run, outcome = (record.get(k) for k in ("operation", "runId", "outcome"))
        if not isinstance(op, str) or op not in OPERATIONS or not isinstance(run, str) or not run or outcome not in ("passed", "failed", "unknown"):
            rejected += 1
            continue
        key = (op, run)
        if key in seen:
            rejected += 1
            continue
        seen.add(key)
        counts[op][outcome] += 1
    results = []
    for op, count in counts.items():
        observed = count["passed"] + count["failed"]
        recommendation = ("investigate recurring reported failures" if count["failed"] >= 2
                          else "investigate reported failure" if count["failed"]
                          else "collect more evidence" if observed < 2
                          else "continue verification")
        results.append({"operation": op, "reportedOutcomes": dict(count),
                        "recommendation": recommendation})
    return {"schemaVersion": 1, "sourceAuthenticityVerified": False,
            "executionEnabled": False, "rejectedRecords": rejected, "results": results}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        rows = [{"operation":"snapshot","runId":str(i),"outcome":"failed"} for i in range(2)]
        result = analyze(rows + rows)
        assert result["rejectedRecords"] == 2
        assert next(r for r in result["results"] if r["operation"] == "snapshot")["recommendation"] == "investigate recurring reported failures"
        assert not result["executionEnabled"]
        print("Cognition self-test passed")
    elif args.input:
        data = json.loads(Path(args.input).read_text(encoding="utf-8"))
        if not isinstance(data, list):
            parser.error("Expected an array of outcome records")
        print(json.dumps(analyze(data), indent=2))
    else:
        parser.error("Supply input or --self-test")
