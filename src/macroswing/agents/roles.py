"""Six constrained roles sharing one provider; deterministic workers remain separate."""

from typing import Literal

from pydantic import Field

from macroswing.core.contracts import Contract, EducationalAction

ROLES = {
    "orchestrator": {
        "name": "Financial Orchestrator Agent",
        "responsibility": "Resolve bounded research intent and merge verified evidence",
        "tools": ["build_evidence_bundle", "query_patterns"],
    },
    "market": {
        "name": "Market & Relative-Value Agent",
        "responsibility": "Interpret historical prices, technicals, sectors and patterns",
        "tools": [
            "get_stock_history",
            "get_index_history",
            "calculate_indicators",
            "find_support_resistance",
            "detect_reversal_events",
            "rank_sector_relative_strength",
            "test_weekday_pattern",
            "query_patterns",
        ],
    },
    "fundamental_macro": {
        "name": "Fundamental & Macro Agent",
        "responsibility": "Interpret available statements and retrospective macro context",
        "tools": ["get_fundamental_metrics", "calculate_fundamental_change", "get_macro_context"],
    },
    "news_speech": {
        "name": "News & Speech Intelligence Agent",
        "responsibility": "Distinguish source metadata, unverified claims and missing speech",
        "tools": ["get_news_events", "get_speech_features"],
    },
    "strategy": {
        "name": "Strategy & Backtest Agent",
        "responsibility": "Preview predefined evidence variants and request actual simulations",
        "tools": ["preview_strategies", "run_backtest"],
    },
    "risk": {
        "name": "Risk & Data Quality Agent",
        "responsibility": "Explain immutable deterministic blocks; cannot override gates",
        "tools": ["check_data_quality"],
    },
}


class Intent(Contract):
    ticker: str
    topic: Literal["patterns", "backtest", "sector", "fundamentals", "macro", "variants"]
    horizons: list[Literal[1, 3, 5, 10, 20, 60, 120]] = Field(min_length=1, max_length=3)


class Selection(Contract):
    tools: list[str] = Field(max_length=5)
    evidence_ids: list[str] = Field(max_length=20)


class Claim(Contract):
    evidence_id: str
    path: str
    value: float | int | str | bool | None


class Explanation(Contract):
    action: EducationalAction
    evidence_ids: list[str] = Field(max_length=20)
    claims: list[Claim] = Field(max_length=12)
    interpretations: list[
        Literal[
            "UNSUPPORTED_PATTERNS",
            "BENCHMARK_UNDERPERFORMANCE",
            "SPARSE_CONTEXT",
            "EXPLORATORY_ONLY",
            "SMALL_SAMPLE",
            "DATA_UNSAFE",
        ]
    ] = Field(max_length=6)


class GroundedChoice(Contract):
    """The model selects verified facts; only deterministic code supplies their values."""

    evidence_ids: list[str] = Field(min_length=1, max_length=20)
    fact_indices: list[int] = Field(min_length=1, max_length=12)
    interpretations: list[
        Literal[
            "UNSUPPORTED_PATTERNS",
            "BENCHMARK_UNDERPERFORMANCE",
            "SPARSE_CONTEXT",
            "EXPLORATORY_ONLY",
            "SMALL_SAMPLE",
            "DATA_UNSAFE",
        ]
    ] = Field(min_length=1, max_length=6)


INTERPRETATIONS = {
    "UNSUPPORTED_PATTERNS": "No statistically supported MR03 pattern was found; observations remain exploratory.",
    "BENCHMARK_UNDERPERFORMANCE": "The referenced strategy underperformed its benchmark; exposure and return-basis differences remain relevant.",
    "SPARSE_CONTEXT": "Required contextual coverage is incomplete; missing evidence does not count as favorable evidence.",
    "EXPLORATORY_ONLY": "Historical simulations are adjusted-price proxies and do not establish future returns or verified investment candidates.",
    "SMALL_SAMPLE": "The referenced experiment has insufficient completed trades for the configured minimum.",
    "DATA_UNSAFE": "Data quality blocks this analysis. A human acceptance cannot remove the underlying block.",
}
