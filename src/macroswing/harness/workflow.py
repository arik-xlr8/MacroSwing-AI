"""Ordered workflow, role/tool permissions and evidence-bound explanation validation."""

from datetime import datetime, timezone

from macroswing.agents.roles import INTERPRETATIONS, Explanation
from macroswing.core.contracts import HarnessState

STATES = [s.value for s in HarnessState]
STATE_TOOLS = {
    "LOAD_MARKET_DATA": ["get_stock_history", "get_index_history"],
    "CHECK_DATA_QUALITY": ["check_data_quality"],
    "CALCULATE_TECHNICALS": ["calculate_indicators", "find_support_resistance"],
    "RUN_SECTOR_RELATIVE_ANALYSIS": ["rank_sector_relative_strength"],
    "RUN_PATTERN_AND_REVERSAL_ANALYSIS": [
        "query_patterns",
        "detect_reversal_events",
        "test_weekday_pattern",
    ],
    "LOAD_FUNDAMENTALS": ["get_fundamental_metrics", "calculate_fundamental_change"],
    "LOAD_MACRO_CONTEXT": ["get_macro_context"],
    "LOAD_NEWS_AND_SPEECH_CONTEXT": ["get_news_events", "get_speech_features"],
    "BUILD_EVIDENCE": ["build_evidence_bundle"],
    "PREVIEW_STRATEGIES": ["preview_strategies"],
    "RUN_BACKTEST": ["run_backtest"],
}
STATE_ROLE = {
    s: (
        "fundamental_macro"
        if s in ("LOAD_FUNDAMENTALS", "LOAD_MACRO_CONTEXT")
        else "news_speech"
        if s == "LOAD_NEWS_AND_SPEECH_CONTEXT"
        else "strategy"
        if s in ("PREVIEW_STRATEGIES", "RUN_BACKTEST")
        else "risk"
        if s in ("CHECK_DATA_QUALITY", "RISK_GATE")
        else "orchestrator"
        if s in ("SELECT_UNIVERSE", "BUILD_EVIDENCE", "GENERATE_EXPLANATION")
        else "market"
    )
    for s in STATES
}


def now():
    return datetime.now(timezone.utc).isoformat()


def transition(case, target):
    current = case["state"]
    if STATES.index(target) != STATES.index(current) + 1:
        raise ValueError("illegal state transition")
    completed = {
        c["tool"]
        for c in case.get("tool_calls", [])
        if c.get("state") == current and c.get("status") == "SUCCESS"
    }
    if not set(STATE_TOOLS.get(current, [])) <= completed:
        raise ValueError("required state tools have not completed")
    if current == "CHECK_DATA_QUALITY" and any(
        c.get("result", {}).get("status") == "BLOCKED_DATA_QUALITY"
        for c in case.get("tool_calls", [])
        if c.get("state") == current
    ):
        raise ValueError("hard quality block requires safe termination")
    if current == "RISK_GATE" and "gate" not in case:
        raise ValueError("deterministic risk gate required")
    if current == "GENERATE_EXPLANATION" and "explanation" not in case:
        raise ValueError("validated explanation required")
    if target == "LOG_AND_CLOSE" and case["review"]["status"] == "PENDING_REVIEW":
        raise ValueError("real human review required before normal closure")
    case["state"] = target
    case["transitions"].append({"from": current, "to": target, "at": now(), "kind": "NORMAL"})


def authorize(state, tool, role, role_catalog):
    if tool not in STATE_TOOLS.get(state, []) or tool not in role_catalog[role]["tools"]:
        raise ValueError("tool forbidden in current state or role")


def hard_stop(case, reason):
    current = case["state"]
    case["skipped_states"] = [
        {"state": s, "status": "NOT_RUN_HARD_BLOCK", "reason": reason}
        for s in STATES[STATES.index(current) + 1 : -1]
    ]
    case.update(
        state="LOG_AND_CLOSE",
        status="HARD_BLOCK",
        action="ANALYSIS_UNSAFE",
        candidate_eligible=False,
    )
    case["transitions"].append(
        {
            "from": current,
            "to": "LOG_AND_CLOSE",
            "kind": "SAFE_TERMINATION",
            "at": now(),
            "reason": reason,
        }
    )
    case["warnings"].append(reason)


def resolve(value, path):
    for key in path.split("."):
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def validate_explanation(proposal, observed, action, allowed_interpretations):
    p = Explanation.model_validate(proposal)
    if p.action.value != action:
        raise ValueError("model cannot change deterministic action")
    if not set(p.evidence_ids) <= set(observed):
        raise ValueError("invented evidence identifier")
    if not set(p.interpretations) <= set(allowed_interpretations):
        raise ValueError("unsupported interpretation")
    for claim in p.claims:
        if claim.evidence_id not in p.evidence_ids:
            raise ValueError("claim lacks committed evidence reference")
        try:
            actual = resolve(observed[claim.evidence_id], claim.path)
        except (KeyError, IndexError, ValueError, TypeError) as exc:
            raise ValueError("invented claim path") from exc
        if actual != claim.value or type(actual) is bool and type(claim.value) is not bool:
            raise ValueError("unsupported numerical or factual claim")
    return p


def render_explanation(proposal, mode):
    return {
        "mode": mode,
        "facts": [
            {"evidence_id": c.evidence_id, "field": c.path, "value": c.value}
            for c in proposal.claims
        ],
        "interpretations": [INTERPRETATIONS[x] for x in proposal.interpretations],
        "hypotheses": "Further independent verification is required; none is a verified investment candidate.",
        "limitations": [
            "No new unseen holdout",
            "Historical source vintages unverified",
            "Educational human review pending",
        ],
        "evidence_ids": proposal.evidence_ids,
        "action": proposal.action.value,
    }
