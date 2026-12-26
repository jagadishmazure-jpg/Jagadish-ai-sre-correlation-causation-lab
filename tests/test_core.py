import pytest

from correlation_causation.core import (
    DEFAULT_GRAPH, Signal, assess, causal_path, causal_score, cluster,
    demo_signals,
)


def test_direct_dependency_path():
    assert causal_path(DEFAULT_GRAPH, "checkout", "payment") == ["checkout", "payment"]


def test_multi_hop_path():
    assert causal_path(DEFAULT_GRAPH, "checkout", "ledger-db") == [
        "checkout", "payment", "ledger-db"]


def test_same_service_zero_hops():
    assert causal_path(DEFAULT_GRAPH, "checkout", "checkout") == ["checkout"]


def test_unrelated_service_has_no_path():
    assert causal_path(DEFAULT_GRAPH, "checkout", "marketing-site") is None


def test_reverse_dependency_is_not_causal():
    # billing-batch depends on ledger-db; it cannot cause checkout.
    assert causal_path(DEFAULT_GRAPH, "checkout", "billing-batch") is None


def test_unknown_symptom_raises():
    with pytest.raises(ValueError):
        causal_path(DEFAULT_GRAPH, "nope", "payment")


def test_signal_validation():
    with pytest.raises(ValueError):
        Signal("x", "payment", 1.5, 1.0)
    with pytest.raises(ValueError):
        Signal("", "payment", 0.5, 1.0)


def test_cluster_groups_co_moving_signals():
    names = [s.name for s in cluster(demo_signals())]
    assert "marketing-site deploy" in names  # cluster includes coincidence
    assert "search traffic dip" not in names  # below correlation floor


def test_cluster_window_excludes_distant_signals():
    sigs = [Signal("old", "payment", 0.9, 60.0)]
    assert cluster(sigs, window_minutes=5.0) == []


def test_cluster_negative_window_raises():
    with pytest.raises(ValueError):
        cluster([], window_minutes=-1)


def test_spurious_flag_for_strongest_correlation():
    result = assess(demo_signals(), "checkout")
    flagged = [f["signal"] for f in result["spurious_flags"]]
    # Highest correlation in the incident, yet no causal path: flagged.
    assert "marketing-site deploy" in flagged
    assert "cdn cache purge" in flagged


def test_top_candidate_is_on_causal_path():
    result = assess(demo_signals(), "checkout")
    assert result["top_candidate"] == "payment queue depth spike"
    assert all(r["path"][0] == "checkout" for r in result["causal_ranking"])


def test_distant_cause_still_ranked():
    result = assess(demo_signals(), "checkout")
    ledger = [r for r in result["causal_ranking"]
              if r["signal"] == "ledger-db disk saturation"][0]
    assert ledger["hops"] == 2 and ledger["timing_ok"] is True


def test_signal_after_symptom_is_discounted():
    result = assess(demo_signals(), "checkout")
    retry = [r for r in result["causal_ranking"]
             if r["signal"] == "checkout retry storm"][0]
    assert retry["timing_ok"] is False
    assert retry["score"] < 0.3


def test_weak_unrelated_signal_ruled_out_not_spurious():
    result = assess(demo_signals(), "checkout")
    assert "search traffic dip" in [r["signal"] for r in result["ruled_out"]]


def test_causal_score_distance_discount():
    sig = Signal("x", "ledger-db", 1.0, 5.0)
    assert causal_score(sig, ["checkout", "payment", "ledger-db"]) == 0.81


def test_causal_score_timing_order():
    before = causal_score(Signal("a", "payment", 1.0, 2.0), ["checkout", "payment"])
    after = causal_score(Signal("b", "payment", 1.0, -2.0), ["checkout", "payment"])
    assert before > after


def test_empty_signals():
    result = assess([], "checkout")
    assert result["top_candidate"] is None
    assert result["causal_ranking"] == [] and result["spurious_flags"] == []


def test_custom_graph():
    graph = {"api": ["db"], "db": [], "blog": []}
    result = assess([Signal("db slow", "db", 0.9, 3.0),
                     Signal("blog deploy", "blog", 0.95, 3.0)], "api", graph)
    assert result["top_candidate"] == "db slow"
    assert result["spurious_flags"][0]["signal"] == "blog deploy"


@pytest.mark.parametrize("corr,expected", [(0.69, "ruled_out"), (0.7, "spurious_flags"),
                                           (0.99, "spurious_flags")])
def test_spurious_threshold_boundary(corr, expected):
    result = assess([Signal("s", "marketing-site", corr, 1.0)], "checkout")
    assert [r["signal"] for r in result[expected]] == ["s"]
