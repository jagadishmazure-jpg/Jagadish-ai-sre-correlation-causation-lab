"""Correlation cluster vs causal path ranking on a fictional service graph.

Offline, stdlib only. All services and signals are fictional. The point of
the lab: signals that move together form a cluster, but only candidates on
a real dependency path to the symptom, starting before it, earn a causal
ranking. Strongly correlated signals with no causal path are flagged as
likely spurious instead of being promoted to root cause.
"""
from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class Signal:
    name: str
    service: str
    correlation: float          # 0.0-1.0 strength of co-movement with symptom
    started_minutes_before: float  # >0 started before symptom, <0 after

    def __post_init__(self):
        if not 0.0 <= self.correlation <= 1.0:
            raise ValueError("correlation must be between 0 and 1")
        if not self.name or not self.service:
            raise ValueError("signal needs a name and a service")


# Fictional dependency graph: service -> services it depends on (calls).
DEFAULT_GRAPH = {
    "checkout": ["payment", "inventory", "recommendations"],
    "payment": ["ledger-db", "fraud-check"],
    "inventory": ["warehouse-api"],
    "recommendations": ["vector-index"],
    "search": ["vector-index"],
    "marketing-site": ["cdn"],
    "billing-batch": ["ledger-db"],
    "ledger-db": [],
    "fraud-check": [],
    "warehouse-api": [],
    "vector-index": [],
    "cdn": [],
}


def causal_path(graph, symptom_service, candidate_service):
    """Shortest dependency path symptom -> ... -> candidate, or None.

    A candidate can only cause the symptom if the symptom (transitively)
    depends on it. Same service is a zero-hop path.
    """
    if symptom_service not in graph:
        raise ValueError(f"unknown symptom service: {symptom_service}")
    if candidate_service == symptom_service:
        return [symptom_service]
    queue = deque([[symptom_service]])
    seen = {symptom_service}
    while queue:
        path = queue.popleft()
        for dep in graph.get(path[-1], []):
            if dep == candidate_service:
                return path + [dep]
            if dep not in seen:
                seen.add(dep)
                queue.append(path + [dep])
    return None


def cluster(signals, window_minutes=5.0, min_correlation=0.5):
    """Alert-cluster view: signals that moved together near the symptom.

    This is the narrow, valid AIOps view — it shortens the alert list.
    It says nothing about which signal caused which.
    """
    if window_minutes < 0:
        raise ValueError("window_minutes must be non-negative")
    return sorted(
        (s for s in signals
         if s.correlation >= min_correlation
         and abs(s.started_minutes_before) <= window_minutes),
        key=lambda s: -s.correlation,
    )


def causal_score(signal, path):
    """Rank a candidate that lies on a causal path.

    Correlation counts, distance discounts, and timing order matters:
    a cause must start before its effect.
    """
    hops = len(path) - 1
    score = signal.correlation * (0.9 ** hops)
    if signal.started_minutes_before > 0:
        score *= 1.0
    elif signal.started_minutes_before == 0:
        score *= 0.7
    else:
        score *= 0.25  # started after the symptom: cannot be its cause
    return round(score, 4)


def assess(signals, symptom_service, graph=None, spurious_threshold=0.7):
    """Return cluster, causal ranking, and spurious-correlation flags."""
    graph = DEFAULT_GRAPH if graph is None else graph
    ranked, spurious, ruled_out = [], [], []
    for sig in signals:
        path = causal_path(graph, symptom_service, sig.service)
        if path is None:
            entry = {"signal": sig.name, "service": sig.service,
                     "correlation": sig.correlation,
                     "reason": "no dependency path to symptom"}
            if sig.correlation >= spurious_threshold:
                spurious.append(entry)
            else:
                ruled_out.append(entry)
        else:
            ranked.append({"signal": sig.name, "service": sig.service,
                           "correlation": sig.correlation,
                           "path": path, "hops": len(path) - 1,
                           "score": causal_score(sig, path),
                           "timing_ok": sig.started_minutes_before > 0})
    ranked.sort(key=lambda r: -r["score"])
    spurious.sort(key=lambda r: -r["correlation"])
    return {
        "symptom": symptom_service,
        "cluster": [s.name for s in cluster(signals)],
        "causal_ranking": ranked,
        "spurious_flags": spurious,
        "ruled_out": ruled_out,
        "top_candidate": ranked[0]["signal"] if ranked else None,
    }


def demo_signals():
    """Fictional incident: checkout latency; cause sits two hops away."""
    return [
        Signal("ledger-db disk saturation", "ledger-db", 0.91, 4.0),
        Signal("payment queue depth spike", "payment", 0.94, 2.0),
        Signal("checkout retry storm", "checkout", 0.88, -1.0),
        Signal("marketing-site deploy", "marketing-site", 0.96, 3.0),
        Signal("cdn cache purge", "cdn", 0.83, 3.5),
        Signal("warehouse-api latency", "warehouse-api", 0.55, 1.0),
        Signal("search traffic dip", "search", 0.40, 2.0),
    ]
