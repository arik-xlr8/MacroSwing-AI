"""Finite educational strategy definitions, independent of UI and LLM providers."""

from datetime import date
from typing import Literal

import pandas as pd
from pydantic import Field, model_validator

from macroswing.core.contracts import Contract, Text, Ticker
from macroswing.patterns.rules import ResearchConfig, candidate_rules
from macroswing.sector.relative import sector_rules

HORIZONS = (1, 3, 5, 10, 20, 60, 120)
FAMILIES = {
    "bollinger_reversal": "bb_lower_touch",
    "rsi_recovery": "rsi_confirmed_trough",
    "combined_oversold": "lower_band_trough_kama",
    "trend_recovery": "supertrend_up",
    "sector_catchup": "sector_stabilized_laggard",
    "multiday_pattern": "three_down_rebound",
    "momentum_persistence": "momentum_persistence",
    "drawdown_recovery": "drawdown_recovery",
    "consolidation_breakout": "consolidation_breakout",
    "variant_comparison": "kama_cross_up",
    "fundamental_improvement": "kama_cross_up",
    "macro_conditioned": "kama_cross_up",
}


class StrategySpec(Contract):
    strategy_id: Text
    version: str = "1.0"
    hypothesis: Text
    family: str
    universe: tuple[Ticker, ...]
    variant: Literal["A", "B", "C", "D", "E"] = "A"
    holding_sessions: int = 20
    initial_capital: float = Field(100000, gt=0)
    allocation_per_position: float = Field(0.25, gt=0, le=1)
    maximum_positions: int = Field(4, ge=1, le=30)
    commission_bps: float = Field(10, ge=0, le=1000)
    slippage_bps: float = Field(5, ge=0, le=1000)
    fractional_positions: Literal[True] = True
    entry_rule: Literal["named_rule_close_then_next_open"] = "named_rule_close_then_next_open"
    exit_rule: Literal["holding_sessions_then_open"] = "holding_sessions_then_open"
    terminal_policy: Literal["mark_open_positions_no_invented_fill"] = (
        "mark_open_positions_no_invented_fill"
    )
    price_basis: Literal["ADJUSTED_OHLC_PROXY"] = "ADJUSTED_OHLC_PROXY"
    benchmark: Literal["XU100"] = "XU100"
    required_evidence: tuple[str, ...] = ("technical",)
    research_mode: Literal["EXPLORATORY", "STRICT"] = "EXPLORATORY"
    origin: str = "predefined_MR03_rule_new_execution_hypothesis"
    discovery: tuple[date, date] = (date(2015, 1, 1), date(2020, 12, 31))
    validation: tuple[date, date] = (date(2021, 1, 1), date(2023, 12, 31))
    test: tuple[date, date] = (date(2024, 1, 1), date(2026, 11, 23))
    minimum_trades: int = Field(20, ge=20)
    maximum_drawdown_limit: float = Field(0.30, gt=0, lt=1)
    allow_investigate: Literal[False] = False

    @model_validator(mode="after")
    def valid(self):
        if self.family not in FAMILIES or self.holding_sessions not in HORIZONS:
            raise ValueError("unknown family or unauthorized horizon")
        if not self.universe or len(set(self.universe)) != len(self.universe):
            raise ValueError("nonempty unique universe required")
        bounds = (*self.discovery, *self.validation, *self.test)
        if not all(a < b for a, b in zip(bounds, bounds[1:])):
            raise ValueError("ordered chronological partitions required")
        if not set(required_layers(self)) <= set(self.required_evidence):
            raise ValueError("required_evidence cannot omit variant prerequisites")
        return self


def required_layers(spec):
    layers = ["technical"]
    if spec.variant in "BCDE" or spec.family == "sector_catchup":
        layers.append("sector")
    if spec.variant in "CDE" or spec.family == "fundamental_improvement":
        layers.append("fundamental")
    if spec.variant in "DE" or spec.family == "macro_conditioned":
        layers.append("macro")
    if spec.variant == "E":
        layers += ["news", "speech"]
    return layers


def generate_strategy_variants(base: StrategySpec) -> list[StrategySpec]:
    variants = []
    for variant in "ABCDE":
        data = base.model_dump()
        data.update(
            strategy_id=f"{base.strategy_id}_{variant}",
            variant=variant,
            required_evidence=tuple(
                ["technical", "sector", "fundamental", "macro", "news", "speech"][
                    : {"A": 1, "B": 2, "C": 3, "D": 4, "E": 6}[variant]
                ]
            ),
        )
        variants.append(StrategySpec.model_validate(data))
    return variants


def strategy_signals(
    spec: StrategySpec, features: dict, *, contexts=None, config=ResearchConfig()
) -> tuple[pd.DataFrame, list[str]]:
    """Consume only the named causal MR03 feature rules; context must carry release proof."""
    contexts = contexts or {}
    masks, missing = {}, set()
    for ticker in spec.universe:
        f = features[ticker]
        rules = {r.identifier: r for r in candidate_rules(f, config) + sector_rules(f, config)}
        mask = rules[FAMILIES[spec.family]].mask.copy()
        for layer in required_layers(spec):
            if layer == "technical":
                continue
            if layer == "sector":
                eligible = f.peer_count.ge(config.minimum_other_peers) & f.lag_score.notna()
                condition = f.lag_score.lt(config.lag_threshold) & f.peer_median_return.gt(
                    config.strong_sector_return
                )
                if not eligible.any():
                    missing.add(f"{ticker}:insufficient_sector_peers")
            else:
                context = contexts.get(ticker, pd.DataFrame(index=f.index)).reindex(f.index)
                needed = [
                    f"{layer}_eligible",
                    f"{layer}_supportive",
                    f"{layer}_available_at",
                    f"{layer}_source_snapshot",
                    f"{layer}_vintage_reference",
                ]
                if not set(needed) <= set(context):
                    missing.add(f"{ticker}:missing_verified_{layer}")
                    mask &= False
                    continue
                available = pd.to_datetime(context[f"{layer}_available_at"], utc=True)
                cutoffs = pd.to_datetime(
                    [
                        pd.Timestamp(d).tz_localize("Europe/Istanbul")
                        + pd.Timedelta(hours=23, minutes=59, seconds=59)
                        for d in f.index
                    ],
                    utc=True,
                )
                if (available > cutoffs).any():
                    raise ValueError("future contextual evidence: hard block")
                eligible = (
                    context[f"{layer}_eligible"].eq(True)
                    & available.notna()
                    & context[f"{layer}_source_snapshot"].fillna("").astype(str).str.strip().ne("")
                    & context[f"{layer}_vintage_reference"]
                    .fillna("")
                    .astype(str)
                    .str.strip()
                    .ne("")
                )
                condition = context[f"{layer}_supportive"].eq(True)
                if not eligible.any():
                    missing.add(f"{ticker}:missing_verified_{layer}")
            mask &= eligible & condition
        masks[ticker] = mask.fillna(False)
    return pd.DataFrame(masks), sorted(missing)
