"""Evaluation gate: exit 0 only if causal ranking beats raw correlation."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from correlation_causation.core import assess, demo_signals


def main():
    signals = demo_signals()
    result = assess(signals, "checkout")
    strongest = max(signals, key=lambda s: s.correlation).name
    checks = {
        "top candidate is on a causal path":
            result["top_candidate"] == "payment queue depth spike",
        "strongest correlation is flagged spurious":
            strongest in [f["signal"] for f in result["spurious_flags"]],
        "multi-hop cause is ranked":
            any(r["hops"] == 2 for r in result["causal_ranking"]),
        "post-symptom signal is discounted":
            all(r["score"] < 0.3 for r in result["causal_ranking"]
                if not r["timing_ok"]),
    }
    for name, ok in checks.items():
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    if all(checks.values()):
        print("EVAL GATE: PASS")
        return 0
    print("EVAL GATE: FAIL")
    return 1


if __name__ == "__main__":
    sys.exit(main())
