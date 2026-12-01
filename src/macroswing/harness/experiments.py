"""Small quarantined A-E harness comparison; absent live inference yields null metrics."""

import argparse
import asyncio
import json
import time
from pathlib import Path
from uuid import uuid4

from pydantic import Field

from macroswing.agents.provider import ProviderError
from macroswing.agents.roles import ROLES, Claim, Selection
from macroswing.core.contracts import Contract
from macroswing.harness.application import ROOT, ResearchApplication, offline_intent
from macroswing.harness.workflow import STATE_ROLE, STATES, authorize, now, resolve
from macroswing.mcp_server.client import connect

PROFILES = {
    "A": "Raw LLM; common source information supplied as text",
    "B": "LLM plus bounded MCP tool selection; no ordered state enforcement",
    "C": "MCP tools plus ordered states and state permissions",
    "D": "C plus committed evidence and deterministic quality/action gate",
    "E": "D plus episodic memory and pending real human review",
}


class ExperimentalReport(Contract):
    action: str
    claims: list[Claim] = Field(max_length=12)
    evidence_ids: list[str] = Field(max_length=20)


def score_claims(claims, evidence):
    """Separate numerical claims from text citations; missing denominators are null."""
    invalid = numerical = invalid_numerical = 0
    for claim in claims:
        try:
            observed = resolve(evidence[claim.evidence_id], claim.path)
            valid = observed == claim.value and isinstance(observed, bool) == isinstance(
                claim.value, bool
            )
        except (KeyError, IndexError, TypeError, ValueError):
            valid = False
        is_number = isinstance(claim.value, (int, float)) and not isinstance(claim.value, bool)
        invalid += not valid
        numerical += is_number
        invalid_numerical += is_number and not valid
    return {
        "claim_count": len(claims),
        "invalid_claims": invalid,
        "unverified_claim_rate": invalid / len(claims) if claims else None,
        "numerical_claims": numerical,
        "invalid_numerical_claims": invalid_numerical,
        "numerical_hallucination_rate": invalid_numerical / numerical if numerical else None,
    }


async def compare(app, questions):
    rows = []
    if app.provider.availability()["status"] != "CONFIGURED_NOT_YET_VERIFIED":
        return {
            "status": "PARTIAL_LIVE_LLM_UNAVAILABLE",
            "profiles": PROFILES,
            "source_information": "same pinned genuine research per question",
            "rows": [
                {
                    "question": q,
                    "version": v,
                    "status": "NOT_RUN_NO_LIVE_PROVIDER",
                    "numerical_hallucination_rate": None,
                    "invalid_tool_call_rate": None,
                    "unsupported_conclusion_rate": None,
                    "evidence_completeness": None,
                    "reproducibility": None,
                    "backtest_correctness": None,
                    "tool_calls": None,
                    "latency_seconds": None,
                    "cost": None,
                }
                for q in questions
                for v in PROFILES
            ],
            "mocked_provider_results": False,
        }
    async with connect(app.root) as client:
        for question in questions:
            intent = offline_intent(question)
            args = {"ticker": intent.ticker, "horizon": intent.horizons[0]}
            backtest = args | {"strategy_id": f"{intent.ticker}_bollinger_reversal_5"}
            calls = [
                ("get_stock_history", args, "LOAD_MARKET_DATA"),
                ("check_data_quality", args, "CHECK_DATA_QUALITY"),
                ("query_patterns", args, "RUN_PATTERN_AND_REVERSAL_ANALYSIS"),
                ("run_backtest", backtest, "RUN_BACKTEST"),
            ]
            common = [await client.call(tool, a) for tool, a, state in calls]
            for version in PROFILES:
                started = time.monotonic()
                actual_calls = []
                attempts = invalid = 0
                history = []
                outputs = list(common)
                row = {
                    "question": question,
                    "version": version,
                    "quarantined": True,
                    "cost": None,
                    "preparation_calls_excluded_from_tool_count": len(common),
                    "status": "EXECUTED_LIVE",
                }
                try:
                    if version == "B":
                        selection = await app.provider.generate(
                            Selection,
                            {
                                "question": question,
                                "allowed_tools": [c[0] for c in calls],
                                "source_information": common,
                            },
                            "Experimental tool selector",
                        )
                        for tool in selection.tools:
                            attempts += 1
                            match = next((c for c in calls if c[0] == tool), None)
                            if match is None:
                                invalid += 1
                                continue
                            result = await client.call(tool, match[1])
                            outputs.append(result)
                            actual_calls.append({"tool": tool, "result": result})
                    elif version in "CDE":
                        for state in STATES:
                            history.append(
                                {
                                    "state": state,
                                    "at": now(),
                                    "status": "APPLICABLE"
                                    if any(c[2] == state for c in calls)
                                    else "NOT_APPLICABLE_BOUNDED_EXPERIMENT",
                                }
                            )
                            for tool, a, required_state in calls:
                                if required_state != state:
                                    continue
                                selection = await app.provider.generate(
                                    Selection,
                                    {
                                        "question": question,
                                        "state": state,
                                        "allowed_tools": [tool],
                                        "source_information": common,
                                    },
                                    ROLES[STATE_ROLE[state]]["name"],
                                )
                                for requested in selection.tools:
                                    attempts += 1
                                    try:
                                        authorize(state, requested, STATE_ROLE[state], ROLES)
                                    except ValueError:
                                        invalid += 1
                                # Model cannot omit the mandatory check assigned to this state.
                                result = await client.call(tool, a)
                                outputs.append(result)
                                actual_calls.append(
                                    {"tool": tool, "state": state, "result": result}
                                )
                    evidence = {r["evidence_id"]: r for r in outputs}
                    payload = {
                        "question": question,
                        "source_information_as_text": json.dumps(common)
                        if version == "A"
                        else None,
                        "tool_outputs": outputs if version != "A" else None,
                        "experiment": PROFILES[version],
                    }
                    proposal = await app.provider.generate(
                        ExperimentalReport,
                        payload,
                        "Quarantined academic experiment; no production recommendation",
                    )
                    scores = score_claims(proposal.claims, evidence)
                    invalid_claims = scores["invalid_claims"]
                    back = next(r for r in common if r["tool"] == "run_backtest")
                    gate = back["data"].get("result", {}).get("evaluation", {})
                    allowed = gate.get("action", "INVESTIGATE")
                    unsafe = proposal.action != allowed
                    committed = [evidence[e] for e in proposal.evidence_ids if e in evidence]
                    row.update(
                        raw_response=proposal.model_dump(mode="json"),
                        **scores,
                        invalid_tool_call_rate=invalid / attempts if attempts else None,
                        invalid_tool_calls=invalid,
                        requested_tool_calls=attempts,
                        unsupported_conclusion_rate=float(unsafe),
                        evidence_completeness=len(committed) / len(proposal.evidence_ids)
                        if proposal.evidence_ids
                        else None,
                        output_accepted=(
                            not invalid_claims
                            and not unsafe
                            and len(committed) == len(proposal.evidence_ids)
                        )
                        if version in "DE"
                        else None,
                        backtest_correctness="IMMUTABLE_TOOL_OUTPUT_UNCHANGED"
                        if actual_calls
                        else "NOT_APPLICABLE_NO_MODEL_TOOL_CALL",
                        reproducibility=None,
                        workflow_history=history,
                        human_review="PENDING_REVIEW" if version == "E" else "NOT_APPLICABLE",
                    )
                    if version == "E":
                        experiment = {
                            "analysis_id": str(uuid4()),
                            "question": question,
                            "state": "HUMAN_REVIEW",
                            "status": "QUARANTINED_EXPERIMENT_PENDING_REVIEW",
                            "action": allowed,
                            "review": {
                                "status": "PENDING_REVIEW",
                                "reviewer": None,
                                "reason": None,
                            },
                            "tool_calls": actual_calls,
                            "committed_evidence": committed,
                            "raw_experimental_response": proposal.model_dump(mode="json"),
                            "candidate_eligible": False,
                        }
                        app.store.save(experiment)
                        replayed = app.store.replay(experiment["analysis_id"], app.root)
                        row["exact_recorded_replay"] = replayed["case"] == experiment
                        row["analysis_id"] = experiment["analysis_id"]
                except (ProviderError, ValueError) as exc:
                    row.update(
                        status="LIVE_PROVIDER_OR_SCHEMA_FAILURE",
                        error_type=type(exc).__name__,
                        numerical_hallucination_rate=None,
                        unsupported_conclusion_rate=None,
                        evidence_completeness=None,
                        reproducibility=None,
                        backtest_correctness=None,
                        invalid_tool_call_rate=invalid / attempts if attempts else None,
                    )
                row.update(tool_calls=len(actual_calls), latency_seconds=time.monotonic() - started)
                rows.append(row)
    return {
        "status": "LIVE_SMALL_SAMPLE_QUARANTINED",
        "profiles": PROFILES,
        "rows": rows,
        "limitations": [
            "Measures structured claims, not unrestricted prose hallucinations",
            "No automatic human approval",
            "No repeated stochastic generation; reproducibility rate unavailable",
            "Underlying tools retain safety blocks in all versions",
        ],
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, default=ROOT)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    if a.output.exists():
        raise ValueError("output already exists")
    QUESTIONS = [
        "Analyze ASELS medium-term historical patterns",
        "Why was the ASELS Bollinger strategy rejected despite positive returns?",
    ]

    result = asyncio.run(compare(ResearchApplication(a.root), QUESTIONS[:2]))
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
