"""Offline integration checks on actual locally generated MR03 artifacts.

No synthetic market data is created. A checkout without licensed local snapshots/results
skips this integration module; the separate synthetic unit suite remains runnable.
"""

import json
from pathlib import Path

import pandas as pd
import pytest

from macroswing.market.history import digest, get_stock_history
from macroswing.patterns.research import query_patterns, verify_run
from macroswing.patterns.statistics import freeze_selection
from macroswing.technical.engine import calculate_indicators

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "reports/mr03"
pytestmark = pytest.mark.skipif(
    not (RUN / "run_manifest.json").exists(), reason="genuine local MR03 run not present"
)


@pytest.fixture(scope="module")
def summary():
    return json.loads((RUN / "summary.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def registry():
    return json.loads((RUN / "pattern_registry.json").read_text(encoding="utf-8"))


def test_real_artifact_and_source_code_checksums():
    assert verify_run(RUN) >= 40
    design = json.loads((RUN / "frozen_design.json").read_text(encoding="utf-8"))
    for relative, expected in design["code_sha256"].items():
        assert digest((ROOT / relative).read_bytes()) == expected
    assert all(
        item["provenance"]["source_kind"].startswith("genuine_")
        for item in design["inputs"].values()
    )


def test_real_universe_and_ccola_block(summary):
    assert summary["mandatory_analyzed"] == 29
    assert summary["genuine_input_stock_observations"] == 84022
    assert summary["synthetic_observations"] == 0
    assert summary["blocked"]["CCOLA"]["status"] == "HARD_BLOCK"
    with pytest.raises(ValueError, match="discontinuity"):
        get_stock_history(
            "CCOLA",
            "2015-01-02",
            "2026-11-23",
            snapshot=ROOT / summary["blocked"]["CCOLA"]["snapshot"],
        )
    assert len(summary["sector_coverage"]) == 24
    assert (
        sum(
            s["status"] == "EXPLORATORY_PEER_COMPARISON"
            for s in summary["sector_coverage"].values()
        )
        == 1
    )


def test_real_signal_identity_and_no_future_columns(summary):
    events = pd.read_parquet(RUN / "events.parquet")
    assert len(events) == summary["events"]
    assert events.event_id.is_unique
    assert not events.ticker.eq("CCOLA").any()
    assert not events.historically_actionable.any()
    assert events.snapshot_available_at.notna().all()
    assert not {"forward_return", "success", "outcome_date"} & set(events)
    assert events.observation_date.le(events.event_date).all()
    assert events.confirmation_at.eq(events.decision_not_before).all()
    assert set(events.family) == {"reversal", "calendar", "combined", "medium_long", "sector"}


def test_real_feature_reproduction_and_causal_prefix():
    features = pd.read_parquet(RUN / "features/ASELS.parquet")
    raw = features[["open", "high", "low", "close", "volume", "source_price_volume_proxy"]].iloc[
        :350
    ]
    repeated = calculate_indicators(raw)
    restored = features.loc[repeated.index, repeated.columns].copy()
    # Parquet restores object-bool nulls as None; compare the same nullable logical type.
    restored["trend_up"] = restored.trend_up.astype("boolean")
    repeated["trend_up"] = repeated.trend_up.astype("boolean")
    pd.testing.assert_frame_equal(
        restored,
        repeated,
        check_dtype=False,
        check_names=False,
    )


def test_real_outcome_boundaries_and_censoring(summary):
    columns = [
        "event_session",
        "outcome_date",
        "horizon",
        "research_partition",
        "partition_eligible",
        "outcome_status",
        "forward_return",
        "success",
    ]
    outcomes = pd.read_parquet(RUN / "event_outcomes.parquet", columns=columns)
    assert len(outcomes) == summary["outcome_rows"]
    assert int(outcomes.partition_eligible.sum()) == summary["eligible_partition_outcomes"]
    design = json.loads((RUN / "frozen_design.json").read_text(encoding="utf-8"))
    index = pd.read_parquet(RUN / "features/ASELS.parquet").index
    for stage in ("discovery", "validation", "test"):
        valid = outcomes[outcomes.partition_eligible & outcomes.research_partition.eq(stage)]
        start, end = map(pd.Timestamp, design["partitions"][stage])
        assert valid.event_session.between(start, end).all()
        assert valid.outcome_date.between(start, end).all()
        if stage != "test":
            last = index[index <= end][-121]
            assert valid.event_session.le(last).all()
    censored = outcomes[outcomes.outcome_status.eq("RIGHT_CENSORED")]
    assert censored.forward_return.isna().all() and censored.success.isna().all()
    assert (
        outcomes.outcome_date.dropna()
        > outcomes.loc[outcomes.outcome_date.notna(), "event_session"]
    ).all()


def test_real_registry_selection_and_query_consistency(registry, summary):
    assert len(registry) == summary["registry_combinations"]
    selection = json.loads((RUN / "frozen_selection.json").read_text(encoding="utf-8"))
    assert freeze_selection(registry, 0.1) == selection
    rows = query_patterns(
        registry,
        ticker="AKBNK",
        sector="Banking",
        horizon=20,
        family="sector",
        research_period="test",
    )
    assert len(rows) == 2
    for row in registry:
        for stage in ("discovery", "validation", "test"):
            stats = row[stage]
            assert stats["successes"] + stats["failures"] == stats["eligible_events"]
            assert 0 <= stats["q_BH"] <= stats["q_BY"] <= 1
        if row["validation_status"] == "OUT_OF_SAMPLE_SUPPORTED":
            assert row["selected_for_oos"]


def test_real_replay_is_byte_identical():
    replay = ROOT / "data/cache/mr03_replay/run_manifest.json"
    if not replay.exists():
        pytest.skip("full offline replay has not been generated")
    assert replay.read_bytes() == (RUN / "run_manifest.json").read_bytes()
