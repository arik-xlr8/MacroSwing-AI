"""QA edge cases: configuration loader and time-aware contracts.

SYNTHETIC FIXTURES ONLY. Configuration mutations run on a copy in pytest tmp_path;
the tracked configs/ directory is only read.
"""

import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from pydantic import ValidationError

from macroswing.core.config import ConfigurationError, load_config
from macroswing.core.contracts import (
    AnalysisTimestamp,
    DataAvailability,
    EducationalAction,
    HarnessState,
    Observation,
    RiskGateStatus,
    StockIdentity,
    Timestamp,
)

REPO = Path(__file__).resolve().parents[1]
UTC = timezone.utc


@pytest.fixture
def configs(tmp_path):
    target = tmp_path / "configs"
    shutil.copytree(REPO / "configs", target)
    return target


def test_tracked_configs_load_with_documented_counts():
    cfg = load_config(REPO / "configs")
    assert len(cfg.universe.stocks) == 30
    assert len({s.ticker for s in cfg.universe.stocks}) == 30
    assert all(s.yahoo_symbol == s.ticker + ".IS" for s in cfg.universe.stocks)
    assert len(cfg.harness.states) == 17
    assert len(cfg.harness.actions) == 8 and len(cfg.harness.gate_statuses) == 5


def test_enum_sizes():
    assert (len(HarnessState), len(EducationalAction), len(RiskGateStatus)) == (17, 8, 5)


def test_duplicate_yaml_key_rejected(configs):
    path = configs / "market.yaml"
    path.write_text(path.read_text(encoding="utf-8") + "\nprovider: yahoo_finance\n", "utf-8")
    with pytest.raises(ConfigurationError, match="duplicate YAML key"):
        load_config(configs)


def test_missing_config_file_named_in_error(configs):
    (configs / "harness.yaml").unlink()
    with pytest.raises(ConfigurationError, match="harness.yaml"):
        load_config(configs)


def test_empty_config_file_rejected(configs):
    (configs / "macro.yaml").write_text("", encoding="utf-8")
    with pytest.raises(ConfigurationError):
        load_config(configs)


def test_unknown_key_rejected(configs):
    path = configs / "strategies.yaml"
    path.write_text(path.read_text(encoding="utf-8") + "\nsecret_backdoor: true\n", "utf-8")
    with pytest.raises(ConfigurationError):
        load_config(configs)


def test_swapping_one_roster_sector_breaks_checksum(configs):
    path = configs / "universe.yaml"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("Technology / Defense", "Technology / Defence", 1), "utf-8")
    with pytest.raises(ConfigurationError, match="differs from assignment"):
        load_config(configs)


def test_reordered_harness_states_rejected(configs):
    path = configs / "harness.yaml"
    text = path.read_text(encoding="utf-8")
    assert "RISK_GATE" in text and "RUN_BACKTEST" in text
    swapped = text.replace("RISK_GATE", "@@").replace("RUN_BACKTEST", "RISK_GATE")
    path.write_text(swapped.replace("@@", "RUN_BACKTEST"), "utf-8")
    with pytest.raises(ConfigurationError):
        load_config(configs)


def test_python_object_tag_not_executed(configs):
    path = configs / "market.yaml"
    path.write_text("!!python/object/apply:os.system ['echo QA']\n", "utf-8")
    with pytest.raises(ConfigurationError):
        load_config(configs)


# ---------------------------------------------------------------- contracts


def ts(*args, tz=UTC):
    return datetime(*args, tzinfo=tz)


def observation(**kw):
    base = {
        "dataset": {
            "dataset_id": "QA_SYNTHETIC",
            "version": "1",
            "source": {
                "provider": "QA",
                "source_reference": "synthetic",
                "retrieved_at": ts(2025, 1, 10),
            },
        },
        "observed_at": ts(2025, 1, 1),
        "published_at": ts(2025, 1, 2),
        "available_at": ts(2025, 1, 3),
        "status": "AVAILABLE",
        "value": 1.5,
    }
    return Observation[float].model_validate(base | kw)


def test_timestamp_normalized_to_utc_and_naive_rejected():
    istanbul = timezone(timedelta(hours=3))
    t = Timestamp(ts(2025, 1, 1, 3, 0, tz=istanbul))
    assert t.root == ts(2025, 1, 1, 0, 0)
    with pytest.raises(ValidationError):
        Timestamp(datetime(2025, 1, 1))


def test_availability_boundaries_are_inclusive():
    obs = observation(available_at=ts(2025, 1, 10))  # == retrieved_at
    assert obs.value_as_of(AnalysisTimestamp(ts(2025, 1, 10))) == 1.5
    obs = observation(published_at=None, available_at=ts(2025, 1, 1))  # == observed_at
    assert obs.value_as_of(AnalysisTimestamp(ts(2025, 1, 10))) == 1.5


@pytest.mark.parametrize(
    "kw",
    [
        {"available_at": ts(2025, 1, 10, 0, 0, 1)},  # after retrieval
        {"available_at": ts(2025, 1, 1, 12)},  # before publication
        {"published_at": ts(2024, 12, 31)},  # before observation
        {"observed_at": ts(2025, 1, 11)},  # observed after retrieval
        {"value": float("nan")},
        {"value": float("inf")},
        {"value": None},  # AVAILABLE without value
        {"available_at": None},  # AVAILABLE without availability
        {"missing_reason": "x"},  # AVAILABLE with missing reason
        {"status": "MISSING"},  # MISSING with value and no reason
    ],
)
def test_observation_rejects(kw):
    with pytest.raises(ValidationError):
        observation(**kw)


def test_value_as_of_one_microsecond_early_raises():
    obs = observation()
    with pytest.raises(ValueError, match="unavailable at the decision"):
        obs.value_as_of(AnalysisTimestamp(ts(2025, 1, 3) - timedelta(microseconds=1)))


def test_value_as_of_before_retrieval_requires_vintage_evidence():
    obs = observation()
    with pytest.raises(ValueError, match="historical vintage"):
        obs.value_as_of(AnalysisTimestamp(ts(2025, 1, 5)))
    vintage = observation(historical_vintage_reference="QA vintage ref")
    assert vintage.value_as_of(AnalysisTimestamp(ts(2025, 1, 5))) == 1.5


def test_missing_observation_returns_none():
    obs = observation(status=DataAvailability.MISSING, value=None, missing_reason="QA gap")
    assert obs.value_as_of(AnalysisTimestamp(ts(2025, 1, 10))) is None


@pytest.mark.parametrize(
    ("ticker", "symbol"),
    [("ASELS", "ASELS.IS"), ("ASELS", "asels.IS"), ("ASELS", "ASELS"), ("asels", "asels.IS")],
)
def test_stock_identity(ticker, symbol):
    data = {"ticker": ticker, "yahoo_symbol": symbol, "sector": {"label": "QA"}}
    if (ticker, symbol) == ("ASELS", "ASELS.IS"):
        assert StockIdentity(**data).ticker == "ASELS"
    else:
        with pytest.raises(ValidationError):
            StockIdentity(**data)


def test_contracts_are_frozen():
    obs = observation()
    with pytest.raises(ValidationError):
        obs.value = 2.0
