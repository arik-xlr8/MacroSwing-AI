"""Read-only interpretation of recorded execution; never changes historical cases."""

import re


def horizon_warnings(question, horizon):
    text = question.lower()
    numbers = {
        int(x) for x in re.findall(r"\b(\d+)\s*[- ]?(?:trading[- ]?)?(?:days?|sessions?)\b", text)
    }
    warnings = []
    if numbers and numbers != {horizon}:
        warnings.append(
            f"Question requests {sorted(numbers)} sessions; explicit control remains {horizon} sessions."
        )
    if horizon < 20 and any(
        x in text
        for x in ("medium-term", "medium term", "long-term", "long term", "orta vade", "uzun vade")
    ):
        warnings.append(
            f"Medium/long-term wording conflicts with {horizon} sessions. Consider 20, 60 or 120 sessions; the selected control is not overridden."
        )
    return warnings


def execution_status(case):
    audit = case.get("provider_audit", [])
    valid = sum(x.get("status") == "VALIDATED_JSON" for x in audit)
    mode = case.get("explanation", {}).get("mode", "")
    return {
        "initial_readiness_snapshot": case.get("provider", {}).get("availability", {}),
        "live_inference_attempted": bool(audit),
        "live_inference_succeeded": bool(valid),
        "schema_validated_responses": valid,
        "final_explanation_evidence_validated": mode == "LIVE_LLM_EVIDENCE_VALIDATED",
        "final_explanation_mode": mode,
        "deterministic_role_fallbacks": sum("fallback:" in x for x in case.get("warnings", [])),
        "deterministic_final_fallback": "FALLBACK" in mode or "TERMINATION" in mode,
        "mcp_successes": sum(x.get("status") == "SUCCESS" for x in case.get("tool_calls", [])),
        "mcp_failures": sum(x.get("status") == "ERROR" for x in case.get("tool_calls", [])),
        "basis": "Derived from recorded attempts/schema acceptance; historical records are unchanged.",
    }


def committed_tables(case):
    """Values copied only from committed deterministic envelopes, with scope labels."""
    patterns, backtests = [], []
    for item in case.get("committed_evidence", []):
        data = item.get("data", {})
        if item["tool"] == "query_patterns":
            for row in data.get("results", []):
                patterns.append(
                    {"evidence_id": item["evidence_id"], "partition": data.get("stage"), **row}
                )
        if item["tool"] == "run_backtest":
            result = data.get("result", {})
            metrics = result.get("metrics", result)
            backtests.append(
                {
                    "evidence_id": item["evidence_id"],
                    "strategy": result.get(
                        "strategy_id", result.get("spec", {}).get("strategy_id")
                    ),
                    "holding_sessions": result.get(
                        "holding_sessions", result.get("spec", {}).get("holding_sessions")
                    ),
                    "mode": data.get("mode"),
                    **{
                        k: metrics.get(k)
                        for k in (
                            "cumulative_return",
                            "win_rate",
                            "trades",
                            "sharpe",
                            "maximum_drawdown",
                        )
                    },
                    "relative_XU100": result.get("relative_XU100"),
                    "reasons": result.get("evaluation", {}).get("reasons", []),
                }
            )
    return patterns, backtests
