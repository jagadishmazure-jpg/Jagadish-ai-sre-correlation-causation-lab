"""Offline demo: cluster view vs causal ranking on a fictional incident."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from correlation_causation.core import assess, demo_signals


def main():
    result = assess(demo_signals(), "checkout")
    print("Symptom: checkout latency (fictional incident)")
    print("\nAlert cluster (moved together, cause unknown):")
    for name in result["cluster"]:
        print(f"  - {name}")
    print("\nCausal ranking (dependency path + timing order):")
    for r in result["causal_ranking"]:
        print(f"  {r['score']:.3f}  {r['signal']}  via {' -> '.join(r['path'])}")
    print("\nSpurious-correlation flags (strong, but no causal path):")
    for f in result["spurious_flags"]:
        print(f"  {f['correlation']:.2f}  {f['signal']}  ({f['reason']})")
    print(f"\nTop causal candidate: {result['top_candidate']}")
    print("Lesson: the strongest correlation was a coincidence.")


if __name__ == "__main__":
    main()
