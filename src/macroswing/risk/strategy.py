"""Preliminary educational strategy gate; simulation success is not validation."""

from macroswing.core.contracts import EducationalAction
from macroswing.core.contracts import RiskGateStatus as RiskStatus


def evaluate_strategy(
    result,
    metrics=None,
    *,
    minimum_trades=20,
    drawdown_limit=0.30,
    benchmark_difference=None,
    pattern_supported=False,
    historically_valid=False,
    cost_drag=None,
    chronological_returns=None,
):
    reasons = list(result.get("quality", {}).get("blocks", []))
    missing = result.get("missing", [])
    if reasons or result["status"] == "BLOCKED_DATA_QUALITY":
        return {
            "action": EducationalAction.ANALYSIS_UNSAFE.value,
            "gate": RiskStatus.HARD_BLOCK.value,
            "reasons": reasons or ["blocked_data_quality"],
            "candidate_eligible": False,
        }
    if missing or result["status"] in ("BLOCKED_MISSING_CONTEXT", "NOT_EVALUABLE"):
        return {
            "action": EducationalAction.INVESTIGATE.value,
            "gate": RiskStatus.INVESTIGATE.value,
            "reasons": missing or ["not_evaluable"],
            "candidate_eligible": False,
        }
    metrics = metrics or {}
    if metrics.get("trades", 0) < minimum_trades:
        reasons.append("insufficient_trades")
    if metrics.get("maximum_drawdown", 0) < -drawdown_limit:
        reasons.append("excessive_drawdown")
    if benchmark_difference is None:
        reasons.append("benchmark_unavailable")
    elif benchmark_difference < 0:
        reasons.append("negative_benchmark_relative_performance")
    if cost_drag is not None and cost_drag > 0.05:
        reasons.append("high_cost_sensitivity")
    if chronological_returns and min(chronological_returns) < 0 < max(chronological_returns):
        reasons.append("unstable_chronological_returns")
    if metrics.get("stale_valuation_sessions", 0):
        reasons.append("stale_valuation_marks")
    if result.get("open_positions"):
        reasons.append("unliquidated_terminal_position")
    if not pattern_supported:
        reasons.append("unsupported_pattern_hypothesis")
    if not historically_valid:
        reasons.append("historical_publication_or_vintage_unverified")
    reject = any(
        r in reasons
        for r in (
            "negative_benchmark_relative_performance",
            "excessive_drawdown",
            "high_cost_sensitivity",
            "unstable_chronological_returns",
        )
    )
    return {
        "action": EducationalAction.REJECT_SIGNAL.value
        if reject
        else EducationalAction.INVESTIGATE.value,
        "gate": RiskStatus.INVESTIGATE.value,
        "reasons": sorted(set(reasons)),
        "candidate_eligible": False,
        "human_review": "PENDING",
        "simulation_execution_status": result["status"],
        "strict_historical_gate": "HARD_BLOCK" if not historically_valid else "PENDING_REVIEW",
    }
