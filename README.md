# AI SRE Correlation vs Causation Lab

**By Aventure Cloud**

A small offline lab showing why correlation is not causation in production
operations. Signals that move together form an alert cluster — useful for
shortening an alert storm — but only candidates on a real dependency path
to the symptom, starting before it, earn a causal ranking. Strongly
correlated signals with no causal path are flagged as likely spurious.

In the fictional demo incident, the strongest correlation (a marketing-site
deploy, 0.96) is a coincidence, while the real candidates sit one and two
dependency hops away from the checkout symptom.

## Run

```bash
python3 scripts/demo.py
python3 scripts/eval_gate.py   # prints PASS and exits 0
python3 -m pytest -q           # or: uv run --with pytest python -m pytest -q
```

## What it teaches

- Alert clustering and anomaly co-movement: narrow, valid, not explanation.
- Multi-hop root cause: the cause can sit several dependencies from the symptom.
- Spurious correlation: more monitored metrics means more coincidences.
- Timing order: a cause must start before its effect.
- A ranking is a hypothesis list, not proof — each candidate still needs
  evidence that could rule it out.

## Honest limits

Fictional services, fictional signals, offline simulation, standard library
only. Correlation values are supplied, not computed from telemetry. The
dependency graph is hand-written; real graphs drift and must be maintained.
Scores are teaching weights, not probabilities. Nothing here connects to a
real system, and no result should be read as a production diagnosis.
