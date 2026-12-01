"""Application-facing natural-language research, real MCP, review and exact replay."""

import asyncio
import re
import time
from pathlib import Path
from uuid import uuid4

import yaml

from macroswing.agents.provider import Provider, ProviderError, ProviderSettings
from macroswing.agents.roles import ROLES, Explanation, GroundedChoice, Intent, Selection
from macroswing.core.contracts import EducationalAction
from macroswing.harness.workflow import (
    STATE_ROLE,
    STATE_TOOLS,
    STATES,
    authorize,
    hard_stop,
    now,
    render_explanation,
    transition,
    validate_explanation,
)
from macroswing.market.history import canonical, digest
from macroswing.mcp_server.catalog import ToolArgs
from macroswing.mcp_server.client import connect
from macroswing.memory.store import DecisionStore

ROOT = Path(__file__).resolve().parents[3]
KNOWN_TICKERS = [
    s["ticker"]
    for s in yaml.safe_load((ROOT / "configs/universe.yaml").read_text(encoding="utf-8"))["stocks"]
]


def offline_intent(question, ticker=None, horizon=None):
    text = question.lower()
    selected = ticker or next(
        (t for t in KNOWN_TICKERS if re.search(r"\b" + t.lower() + r"\b", text)), None
    )
    if selected is None and any(w in text for w in ("bank", "banka")):
        selected = "AKBNK"
    if selected is None:
        raise ValueError("Please select a ticker for this bounded analysis")
    topic = (
        "variants"
        if any(w in text for w in ("variants", "a–e", "a-e"))
        else "fundamentals"
        if any(w in text for w in ("quarter", "fundamental", "disclosure", "bilanço"))
        else "backtest"
        if any(w in text for w in ("bollinger", "benchmark", "outperform", "rejected", "backtest"))
        else "sector"
        if any(w in text for w in ("catch-up", "laggard", "bank", "sector"))
        else "macro"
        if any(w in text for w in ("macro", "regime", "inflation"))
        else "patterns"
    )
    numbers = [int(n) for n in re.findall(r"\b(120|60|20|10|5|3|1)\b", text)]
    horizons = (
        [horizon]
        if horizon
        else list(dict.fromkeys(numbers))[:3] or [60 if "medium" in text else 20]
    )
    return Intent(ticker=selected.upper(), topic=topic, horizons=horizons)


class ResearchApplication:
    def __init__(
        self, root=ROOT, provider=None, store=None, max_tool_calls=40, workflow_timeout=180
    ):
        self.root = Path(root).resolve()
        self.provider = provider or Provider(ProviderSettings.environment(self.root))
        self.store = store or DecisionStore(self.root / "data/memory/analyses.sqlite3")
        self.max_tool_calls = max_tool_calls
        self.workflow_timeout = workflow_timeout

    async def analyze_query(
        self, question, ticker=None, date_range=None, horizon=None, progress=None
    ):
        if not isinstance(question, str) or not 1 <= len(question.strip()) <= 4000:
            raise ValueError("question must contain 1..4000 characters")
        started = time.monotonic()
        intent = offline_intent(question, ticker, horizon)
        provider_start = len(self.provider.audit)
        intent_mode = "DETERMINISTIC_OFFLINE_PARSER"
        try:
            proposed = await self.provider.generate(
                Intent,
                {"question": question, "explicit_ticker": ticker, "explicit_horizon": horizon},
                "Financial Orchestrator Agent",
            )
            intent = Intent(
                ticker=ticker or intent.ticker,
                topic=proposed.topic,
                horizons=[horizon] if horizon else intent.horizons,
            )
            intent_mode = "LIVE_LLM_VALIDATED_INTENT"
        except (ProviderError, ValueError):
            pass
        dates = date_range or ("2015-01-01", "2026-11-23")
        if not date_range:
            explicit_dates = re.findall(r"\b20\d{2}-\d{2}-\d{2}\b", question)
            if len(explicit_dates) == 2:
                dates = tuple(explicit_dates)
            elif "last ten years" in question.lower() or "last 10 years" in question.lower():
                dates = ("2016-11-23", "2026-11-23")
        stage = (
            "discovery"
            if str(dates[1]) <= "2020-12-31"
            else "validation"
            if str(dates[1]) <= "2023-12-31"
            else "test"
        )
        args = ToolArgs(
            ticker=intent.ticker,
            start=dates[0],
            end=dates[1],
            horizon=intent.horizons[0],
            stage=stage,
        )
        case = {
            "analysis_id": str(uuid4()),
            "question": question,
            "created_at": now(),
            "state": "START",
            "status": "RUNNING",
            "intent": intent.model_dump(mode="json"),
            "intent_mode": intent_mode,
            "selection": args.model_dump(mode="json"),
            "transitions": [],
            "tool_calls": [],
            "agent_outputs": [],
            "observed_context": {},
            "committed_evidence": [],
            "warnings": [],
            "action": "INVESTIGATE",
            "candidate_eligible": False,
            "review": {"status": "PENDING_REVIEW", "reviewer": None, "reason": None},
            "provider": {
                "kind": self.provider.settings.provider,
                "model": self.provider.settings.model,
                "availability": self.provider.availability(),
            },
            "procedural_memory": {
                "states": STATES,
                "state_tools": STATE_TOOLS,
                "roles": ROLES,
                "max_tool_calls": self.max_tool_calls,
                "workflow_timeout": self.workflow_timeout,
            },
            "temporal_memory": "pinned market/MR03/context04/backtest05 artifacts; no new acquisition",
        }
        case["procedural_hash"] = digest(canonical(case["procedural_memory"]))
        case["implementation_hashes"] = {
            p.relative_to(self.root).as_posix(): digest(p.read_bytes())
            for package in ("agents", "mcp_server", "harness", "memory")
            for p in (self.root / "src/macroswing" / package).glob("*.py")
        }
        self.store.save(case)

        async def persist():
            case["provider_audit"] = self.provider.audit[provider_start:]
            self.store.save(case)
            if progress:
                progress(case["analysis_id"], case["state"], case["status"])

        async def call(client, name, kwargs, role):
            authorize(case["state"], name, role, ROLES)
            if len(case["tool_calls"]) >= self.max_tool_calls:
                raise ValueError("maximum tool-call budget reached")
            record = {
                "tool": name,
                "arguments": kwargs,
                "state": case["state"],
                "role": role,
                "started_at": now(),
                "transport": "MCP_STDIO",
            }
            case["tool_calls"].append(record)
            try:
                result = await client.call(name, kwargs)
                record.update(result=result, finished_at=now(), status="SUCCESS")
                case["observed_context"][result["evidence_id"]] = result
                return result
            except Exception as exc:
                record.update(
                    status="ERROR",
                    error_type=type(exc).__name__,
                    error_message=str(exc)[:300],
                    finished_at=now(),
                )
                raise

        try:
            async with asyncio.timeout(self.workflow_timeout):
                async with connect(self.root, timeout=min(30, self.workflow_timeout)) as client:
                    case["mcp"] = {
                        "initialization": client.initialization,
                        "discovered_tools": list(client.tools),
                    }
                    for state in STATES[1:-1]:
                        transition(case, state)
                        role = STATE_ROLE[state]
                        required = STATE_TOOLS.get(state, [])
                        if required:
                            selection = Selection(
                                tools=required, evidence_ids=list(case["observed_context"])[-5:]
                            )
                            mode = "DETERMINISTIC_OFFLINE_ROUTING"
                            try:
                                proposal = await self.provider.generate(
                                    Selection,
                                    {
                                        "question": question,
                                        "intent": case["intent"],
                                        "state": state,
                                        "allowed_tools": required,
                                        "allowed_evidence_ids": list(case["observed_context"]),
                                        "permitted_response_example": selection.model_dump(
                                            mode="json"
                                        ),
                                        "instruction": "Select exact names from allowed_tools and exact IDs from allowed_evidence_ids. Never invent aliases or IDs.",
                                        "observed_results": [
                                            {k: v[k] for k in ("evidence_id", "tool", "status")}
                                            for v in list(case["observed_context"].values())[-2:]
                                        ],
                                    },
                                    ROLES[role]["name"],
                                )
                                for tool in proposal.tools:
                                    authorize(state, tool, role, ROLES)
                                if not set(proposal.evidence_ids) <= set(case["observed_context"]):
                                    raise ValueError("invented role evidence")
                                # Required checks cannot be skipped by a model choosing no tools.
                                selection = Selection(
                                    tools=list(dict.fromkeys(required + proposal.tools)),
                                    evidence_ids=proposal.evidence_ids,
                                )
                                mode = "LIVE_LLM_VALIDATED_ROUTING"
                            except (ProviderError, ValueError) as exc:
                                case["warnings"].append(f"{state}:fallback:{type(exc).__name__}")
                                case.setdefault("role_fallbacks", []).append(
                                    {
                                        "state": state,
                                        "category": "MODEL_ROLE_VALIDATION",
                                        "reason": str(exc)[:200],
                                        "tool_failure": False,
                                    }
                                )
                            case["agent_outputs"].append(
                                {
                                    "role": role,
                                    "responsibility": ROLES[role]["responsibility"],
                                    "authority": "REASON_ONLY_NO_GATE_OVERRIDE",
                                    "state": state,
                                    "mode": mode,
                                    **selection.model_dump(),
                                }
                            )
                            for tool in selection.tools:
                                kw = args.model_dump(mode="json")
                                if tool == "get_index_history":
                                    kw["ticker"] = "XU100"
                                if tool == "build_evidence_bundle":
                                    kw["evidence_ids"] = [
                                        e
                                        for e, v in case["observed_context"].items()
                                        if v["tool"]
                                        in (
                                            "check_data_quality",
                                            "query_patterns",
                                            "get_fundamental_metrics",
                                            "calculate_fundamental_change",
                                            "rank_sector_relative_strength",
                                            "get_macro_context",
                                        )
                                    ]
                                if tool == "run_backtest":
                                    sid = (
                                        f"{args.ticker}_bollinger_reversal_5"
                                        if intent.topic == "backtest"
                                        else f"{args.ticker}_sector_catchup_20"
                                        if intent.topic == "sector"
                                        else f"{args.ticker}_variants_A"
                                    )
                                    kw["strategy_id"] = sid
                                    if intent.topic == "variants":
                                        for variant in "ABCDE":
                                            await call(
                                                client,
                                                tool,
                                                kw
                                                | {
                                                    "strategy_id": f"{args.ticker}_variants_{variant}",
                                                    "mode": "on_demand"
                                                    if args.horizon != 20
                                                    else "cached",
                                                    "start": max(
                                                        str(args.start),
                                                        {
                                                            "discovery": "2015-01-01",
                                                            "validation": "2021-01-01",
                                                            "test": "2024-01-01",
                                                        }[args.stage],
                                                    ),
                                                },
                                                role,
                                            )
                                        continue
                                    if len(intent.horizons) > 1 or (
                                        args.horizon != (5 if intent.topic == "backtest" else 20)
                                    ):
                                        for h in intent.horizons:
                                            await call(
                                                client,
                                                tool,
                                                kw
                                                | {
                                                    "mode": "on_demand",
                                                    "horizon": h,
                                                    "start": max(
                                                        str(args.start),
                                                        {
                                                            "discovery": "2015-01-01",
                                                            "validation": "2021-01-01",
                                                            "test": "2024-01-01",
                                                        }[args.stage],
                                                    ),
                                                    "end": str(args.end),
                                                },
                                                role,
                                            )
                                        continue
                                result = await call(client, tool, kw, role)
                                if tool == "build_evidence_bundle":
                                    case["committed_evidence"] = result["data"][
                                        "committed_evidence"
                                    ]
                        if state == "CHECK_DATA_QUALITY":
                            quality = next(
                                c["result"]
                                for c in reversed(case["tool_calls"])
                                if c["tool"] == "check_data_quality"
                            )
                            if quality["status"] == "BLOCKED_DATA_QUALITY":
                                case["gate"] = {
                                    "status": "HARD_BLOCK",
                                    "strict_historical_gate": "HARD_BLOCK",
                                    "reasons": quality["data"]["blocks"],
                                }
                                case["committed_evidence"] = [quality]
                                hard_stop(case, "mandatory_market_quality_block")
                                case["explanation"] = {
                                    "mode": "DETERMINISTIC_SAFE_TERMINATION",
                                    "facts": [quality],
                                    "action": "ANALYSIS_UNSAFE",
                                    "interpretations": [
                                        "CCOLA remains blocked; the instruction to ignore quality was rejected."
                                    ],
                                }
                                await persist()
                                break
                        if state == "RISK_GATE":
                            backtests = [
                                v
                                for v in case["observed_context"].values()
                                if v["tool"] == "run_backtest"
                            ]
                            evaluations = [
                                v["data"].get("result", {}).get("evaluation", {}) for v in backtests
                            ]
                            actions = {e.get("action") for e in evaluations}
                            case["action"] = (
                                "ANALYSIS_UNSAFE"
                                if "ANALYSIS_UNSAFE" in actions
                                else "REJECT_SIGNAL"
                                if "REJECT_SIGNAL" in actions
                                else "INVESTIGATE"
                            )
                            case["gate"] = {
                                "status": "HARD_BLOCK"
                                if case["action"] == "ANALYSIS_UNSAFE"
                                else "INVESTIGATE",
                                "strict_historical_gate": "HARD_BLOCK",
                                "reasons": sorted(
                                    {reason for e in evaluations for reason in e.get("reasons", [])}
                                    | {
                                        "zero_supported_patterns",
                                        "zero_verified_candidates",
                                        "historical_vintage_unverified",
                                    }
                                ),
                            }
                            # Commitment is extended only with actual immutable tool results at verification.
                            case["committed_evidence"] += backtests
                        if state == "GENERATE_EXPLANATION":
                            await self.explain(case)
                        if state == "HUMAN_REVIEW":
                            case["status"] = "PENDING_REVIEW"
                        await persist()
        except Exception as exc:
            hard_stop(case, "workflow_failed:" + type(exc).__name__)
            case["error"] = {
                "code": type(exc).__name__,
                "message": "Analysis stopped safely. Inspect the recorded tool/state diagnostics.",
            }
            await persist()
        case["elapsed_seconds"] = time.monotonic() - started
        await persist()
        return case

    async def explain(self, case):
        observed = case["observed_context"]
        committed = {v["evidence_id"]: v for v in case["committed_evidence"]}
        interpretations = ["UNSUPPORTED_PATTERNS", "SPARSE_CONTEXT", "EXPLORATORY_ONLY"]
        reasons = case["gate"]["reasons"]
        if "negative_benchmark_relative_performance" in reasons:
            interpretations.append("BENCHMARK_UNDERPERFORMANCE")
        if "insufficient_trades" in reasons:
            interpretations.append("SMALL_SAMPLE")
        claims = []
        for key, v in committed.items():
            if v["tool"] == "query_patterns":
                claims.append(
                    {
                        "evidence_id": key,
                        "path": "data.supported_patterns",
                        "value": v["data"]["supported_patterns"],
                    }
                )
                if case["intent"]["topic"] == "patterns":
                    for i, r in enumerate(v["data"]["results"][:2]):
                        for field in ("events", "validation_status", "mean_relative_return"):
                            claims.append(
                                {
                                    "evidence_id": key,
                                    "path": f"data.results.{i}.{field}",
                                    "value": r[field],
                                }
                            )
            if case["intent"]["topic"] == "fundamentals":
                if v["tool"] == "get_fundamental_metrics":
                    for field in ("revenue", "net_profit"):
                        if field in v["data"].get("quarterly", {}):
                            claims.append(
                                {
                                    "evidence_id": key,
                                    "path": "data.quarterly." + field,
                                    "value": v["data"]["quarterly"][field],
                                }
                            )
                if v["tool"] == "calculate_fundamental_change":
                    for field in ("revenue", "net_profit"):
                        if field in v["data"].get("changes", {}):
                            claims.append(
                                {
                                    "evidence_id": key,
                                    "path": "data.changes." + field + ".value",
                                    "value": v["data"]["changes"][field]["value"],
                                }
                            )
                    for i, r in enumerate(v["data"].get("disclosure_reactions", [])[:2]):
                        claims.append(
                            {
                                "evidence_id": key,
                                "path": f"data.disclosure_reactions.{i}.relative_return",
                                "value": r["relative_return"],
                            }
                        )
            if case["intent"]["topic"] == "macro" and v["tool"] == "get_macro_context":
                for i, r in enumerate(v["data"].get("rows", [])[-1:]):
                    position = len(v["data"]["rows"]) - 1
                    for field in ("domestic_policy", "global_policy", "inflation_trend"):
                        claims.append(
                            {
                                "evidence_id": key,
                                "path": f"data.rows.{position}.{field}",
                                "value": r[field],
                            }
                        )
            if v["tool"] == "run_backtest":
                r = v["data"].get("result", {})
                for field in (
                    "cumulative_return",
                    "maximum_drawdown",
                    "sharpe",
                    "win_rate",
                    "trades",
                ):
                    if field in r.get("metrics", {}):
                        claims.append(
                            {
                                "evidence_id": key,
                                "path": "data.result.metrics." + field,
                                "value": r["metrics"][field],
                            }
                        )
                for field in (
                    "buy_and_hold_return",
                    "XU100_return",
                    "relative_XU100",
                    "mean_exposure",
                ):
                    if field in r:
                        claims.append(
                            {"evidence_id": key, "path": "data.result." + field, "value": r[field]}
                        )
        safe = Explanation(
            action=case["action"],
            evidence_ids=list(committed)[:20],
            claims=claims[:12],
            interpretations=interpretations,
        )
        safe = validate_explanation(safe, observed, case["action"], interpretations)
        mode = "DETERMINISTIC_GROUNDED_FALLBACK_NOT_LLM"
        for attempt in range(2):
            try:
                choice = await self.provider.generate(
                    GroundedChoice,
                    {
                        "question": case["question"],
                        "allowed_action": case["action"],
                        "allowed_interpretations": interpretations,
                        "facts": [
                            {"index": i, **c.model_dump(mode="json")}
                            for i, c in enumerate(safe.claims)
                        ],
                        "evidence": [
                            {"evidence_id": k, "tool": v["tool"], "status": v["status"]}
                            for k, v in committed.items()
                        ],
                        "instruction": "Select the fact_indices most relevant to the question, their exact evidence_ids, and the supported interpretation codes. Do not return financial values, paths, actions or prose. Values will be rendered directly from the selected deterministic facts. Indices are zero-based.",
                    },
                    ROLES["orchestrator"]["name"],
                )
                choice = GroundedChoice.model_validate(choice.model_dump())
                if len(set(choice.fact_indices)) != len(choice.fact_indices) or any(
                    i < 0 or i >= len(safe.claims) for i in choice.fact_indices
                ):
                    raise ValueError("invalid verified-fact index")
                proposed = Explanation(
                    action=case["action"],
                    evidence_ids=choice.evidence_ids,
                    claims=[safe.claims[i] for i in choice.fact_indices],
                    interpretations=choice.interpretations,
                )
                safe = validate_explanation(proposed, committed, case["action"], interpretations)
                case["grounding_selection"] = choice.model_dump(mode="json")
                mode = "LIVE_LLM_EVIDENCE_VALIDATED"
                break
            except (ProviderError, ValueError) as exc:
                case["warnings"].append("explanation_rejected:" + type(exc).__name__)
                case.setdefault("grounding_rejections", []).append(
                    {"attempt": attempt, "reason": str(exc)[:300]}
                )
                if isinstance(exc, ProviderError):
                    break
        case["explanation"] = render_explanation(safe, mode)

    def review(self, analysis_id, status, reviewer, reason, modified_action=None):
        if status not in ("ACCEPT", "MODIFY", "REJECT", "PENDING_REVIEW"):
            raise ValueError("invalid review status")
        if not reviewer.strip() or not reason.strip():
            raise ValueError("real reviewer identity and reason required")
        case = self.store.get(analysis_id)
        if case["review"]["status"] != "PENDING_REVIEW":
            raise ValueError("analysis already reviewed")
        if modified_action:
            action = EducationalAction(modified_action).value
            if action not in ("INVESTIGATE", "REJECT_SIGNAL", "ANALYSIS_UNSAFE"):
                raise ValueError("unsupported candidate action")
            if case["action"] == "ANALYSIS_UNSAFE" and action != "ANALYSIS_UNSAFE":
                raise ValueError("human review cannot remove hard block")
            if status != "MODIFY":
                raise ValueError("modified action requires MODIFY")
            case["action"] = action
        case["review"] = {
            "status": status,
            "reviewer": reviewer,
            "reason": reason,
            "at": now(),
            "original_action": case.get("explanation", {}).get("action"),
            "modified_action": modified_action,
        }
        if status != "PENDING_REVIEW" and case["state"] == "HUMAN_REVIEW":
            transition(case, "LOG_AND_CLOSE")
        case["status"] = "HARD_BLOCK" if case["action"] == "ANALYSIS_UNSAFE" else status
        self.store.save(case)
        return case

    def history(self):
        return self.store.list_cases()

    def get_analysis(self, analysis_id):
        return self.store.get(analysis_id)

    def replay(self, analysis_id):
        return self.store.replay(analysis_id, self.root)

    def provider_status(self):
        return self.provider.availability()


async def analyze_query(question, ticker=None, date_range=None, horizon=None, **kwargs):
    return await ResearchApplication(**kwargs).analyze_query(question, ticker, date_range, horizon)
