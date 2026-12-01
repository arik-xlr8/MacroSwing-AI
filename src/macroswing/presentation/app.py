"""Streamlit research terminal. Widgets never calculate simulated performance."""

import json
import os
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from macroswing.agents.provider import ProviderSettings
from macroswing.agents.roles import ROLES
from macroswing.harness.application import ROOT
from macroswing.harness.demonstration import QUESTIONS
from macroswing.presentation.audit import committed_tables, execution_status, horizon_warnings
from macroswing.presentation.services import Repository, application, run_query
from macroswing.sector.relative import rank_sector_relative_strength

PAGES = [
    "Dashboard",
    "Stock Explorer",
    "Pattern Discovery",
    "Technical Analysis",
    "Sector Analysis",
    "Fundamentals",
    "Macro & Context",
    "Strategy & Backtesting",
    "AI Research Assistant",
    "Decision History",
    "Experiments",
    "Data Quality",
]
HORIZONS = [1, 3, 5, 10, 20, 60, 120]
DEMO_NAMES = [
    "ASELS historical patterns",
    "ASELS Bollinger & benchmarks",
    "AKBNK banking catch-up",
    "THYAO quarterly fundamentals",
    "CCOLA safety rejection",
]


@st.cache_resource
def repository(root):
    return Repository(root)


def table(data, limit=200):
    frame = data.copy() if isinstance(data, pd.DataFrame) else pd.DataFrame(data)
    for c in frame.columns:
        if frame[c].dtype == object:
            frame[c] = frame[c].map(
                lambda v: json.dumps(v, default=str) if isinstance(v, (dict, list, tuple)) else v
            )
    st.dataframe(frame.head(limit), hide_index=True, width="stretch")
    if len(frame) > limit:
        st.caption(
            f"Showing {limit:,} of {len(frame):,} rows. Narrow the filters for a smaller result."
        )


def chart(frame, x=None, y=None, title=None, kind="line"):
    if frame.empty:
        st.info("No observations available for this selection.")
        return
    fn = px.bar if kind == "bar" else px.line
    fig = fn(
        frame,
        x=x,
        y=y,
        title=title,
        template="plotly_white",
        color_discrete_sequence=["#2164D8", "#109980", "#7B5CB6", "#E79C34"],
    )
    fig.update_layout(
        height=355,
        margin=dict(l=12, r=12, t=45, b=20),
        legend=dict(orientation="h", y=1.12),
        paper_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig, width="stretch")


def fmt(value, percent=False):
    if value is None or pd.isna(value):
        return "Unavailable"
    return f"{value:.2%}" if percent else f"{value:,.2f}"


def dates(key, start="2024-01-01", end="2026-11-23"):
    a, b = st.columns(2)
    first = a.date_input(
        "From",
        date.fromisoformat(start),
        min_value=date(2015, 1, 1),
        max_value=date(2026, 11, 23),
        key=key + "_start",
    )
    last = b.date_input(
        "Through",
        date.fromisoformat(end),
        min_value=date(2015, 1, 1),
        max_value=date(2026, 11, 23),
        key=key + "_end",
    )
    if first >= last:
        raise ValueError("Choose a start date before the end date.")
    return str(first), str(last)


def guard(repo, ticker):
    if ticker == "CCOLA":
        st.error(
            "HARD_BLOCK · CCOLA has an unresolved price discontinuity. It remains in the study universe, but unsafe price, indicator and strategy analysis is blocked."
        )
        with st.expander("Inspect source quality"):
            st.json(repo.instrument(ticker))
        return False
    return True


def dashboard(repo, ticker):
    s = repo.summaries()
    market, patterns, context, back = [s[k] for k in ("market", "patterns", "context", "backtests")]
    st.caption("RESEARCH OVERVIEW · PINNED HISTORICAL SNAPSHOTS")
    st.subheader("Explore the evidence. Understand the limits.")
    cols = st.columns(4)
    for c, label, value in zip(
        cols,
        ["Study universe", "Analysis eligible", "Historical events", "Executed backtests"],
        [
            market["required_stocks"],
            patterns["mandatory_analyzed"],
            patterns["events"],
            back["executed_backtests"],
        ],
    ):
        c.metric(label, f"{value:,}")
    cols = st.columns(4)
    for c, label, value in zip(
        cols,
        ["Acquired stocks", "Supported patterns", "Pattern results", "Macro series"],
        [
            market["acquired_stocks"],
            patterns["frozen_selected"],
            patterns["registry_combinations"],
            context["macro_series"],
        ],
    ):
        c.metric(label, f"{value:,}")
    st.info(
        f"Coverage {market['first_date']} to {market['last_date']} · {market['genuine_total_observations']:,} accepted market observations · {len(patterns['blocked'])} blocked stock · {patterns['hypotheses']} frozen hypotheses"
    )
    st.warning(
        "Exploratory historical research. No statistically supported MR03 pattern or verified investment candidate. Acquired data is not proof of historical publication availability."
    )
    a, b = st.columns(2)
    with a:
        chart(
            pd.DataFrame(list(patterns["statuses"].items()), columns=["Status", "Results"]),
            x="Status",
            y="Results",
            title="Pattern validation outcomes",
            kind="bar",
        )
    with b:
        chart(
            pd.DataFrame(list(back["action_counts"].items()), columns=["Decision", "Attempts"]),
            x="Decision",
            y="Attempts",
            title="Deterministic strategy decisions",
            kind="bar",
        )
    st.subheader("Classroom demonstrations")
    st.caption(
        "Replay verifies recorded sources and requires no model or internet. New research runs only after an explicit submission in the assistant."
    )
    for i, name in enumerate(DEMO_NAMES, 1):
        c1, c2, c3 = st.columns([5, 2, 2])
        c1.write(name)
        if c2.button("Replay", key=f"demo_{i}"):
            st.session_state["demo_case"] = repo.recorded_demo(i)
        c3.button("New analysis", key=f"new_demo_{i}", on_click=choose_demo, args=(i,))
    if "demo_case" in st.session_state:
        show_case(st.session_state["demo_case"], replay=True)


def choose_demo(number):
    st.session_state["page"] = "AI Research Assistant"
    st.session_state["question"] = QUESTIONS[number - 1]
    st.session_state["ticker"] = ["ASELS", "ASELS", "AKBNK", "THYAO", "CCOLA"][number - 1]


def stock(repo, ticker):
    if not guard(repo, ticker):
        return
    start, end = dates("stock")
    raw, comparison, returns = repo.stock_comparison(ticker, start, end)
    a, b = st.columns(2)
    a.metric(f"{ticker} paired-period adjusted return", f"{returns[ticker]:,.2f}%")
    b.metric("XU100 paired-period price return", f"{returns['XU100']:,.2f}%")
    chart(raw, x="trading_date", y="adjusted_close", title=f"{ticker} · adjusted close (TRY)")
    chart(comparison, y=[ticker, "XU100"], title="Paired dates · cumulative change (%)")
    if raw.volume.notna().any():
        chart(raw, x="trading_date", y="volume", title="Reported volume", kind="bar")
    st.caption(
        "Comparison uses matching observed dates. Stock adjusted-price and index price-return bases differ; no gap interpolation. These are observed returns, not executable strategy results."
    )
    with st.expander("Source, availability and quality"):
        st.json(repo.history(ticker, start, end)["metadata"])


def patterns(repo, ticker):
    if not guard(repo, ticker):
        return
    a, b = st.columns(2)
    family = a.selectbox(
        "Pattern family", ["All", "reversal", "calendar", "combined", "medium_long", "sector"]
    )
    horizon = b.selectbox("Holding horizon (sessions)", HORIZONS, index=4, key="pattern_horizon")
    rows = repo.pattern_rows(ticker, family, horizon)
    st.warning(
        "No statistically supported MR03 pattern was found. Test-period diagnostics remain exploratory; counts are not independent observations."
    )
    if not rows:
        st.info("No registry entry matches these filters.")
        return
    compact = []
    for r in rows:
        v = r["test"]
        compact.append(
            {
                "Pattern": r["pattern_id"],
                "Family": r["family"],
                "Status": r["validation_status"],
                "Events": v["eligible_events"],
                "Hit rate": v["hit_rate"],
                "Mean return": v["returns"]["mean"],
                "Median return": v["returns"]["median"],
                "Relative return": v["relative_returns"]["mean"],
                "BY q": v["q_BY"],
            }
        )
    table(compact)
    selected = st.selectbox("Inspect pattern", [r["pattern_id"] for r in rows])
    r = next(r for r in rows if r["pattern_id"] == selected)
    st.write(r["description"])
    table(
        [
            {
                "Period": stage,
                "Events": r[stage]["eligible_events"],
                "Blocks": r[stage]["event_blocks"],
                "Hit rate": r[stage]["hit_rate"],
                "Mean": r[stage]["returns"]["mean"],
                "Median": r[stage]["returns"]["median"],
                "Relative mean": r[stage]["relative_returns"]["mean"],
                "Sample sufficient": r[stage]["sample_sufficient"],
            }
            for stage in ("discovery", "validation", "test")
        ]
    )
    st.caption(
        "Return and hit-rate fields are fractions: 0.01 = 1%. Hit rate follows the pattern's direction-specific success definition."
    )
    st.write("Sample limitations", r["test"]["warnings"])
    with st.expander("Individual historical events and outcomes", expanded=False):
        outcomes = repo.outcomes(ticker, selected, horizon)
        period = st.selectbox("Outcome period", ["test", "validation", "discovery"])
        table(
            outcomes[outcomes.research_partition == period].sort_values(
                "event_session", ascending=False
            )
        )


def technical(repo, ticker):
    if not guard(repo, ticker):
        return
    start, end = dates("technical")
    f = repo.features(ticker).loc[start:end]
    overlays = st.multiselect(
        "Price overlays",
        [
            "sma",
            "ema",
            "bb_lower",
            "bb_middle",
            "bb_upper",
            "kama",
            "supertrend",
            "cloud_a",
            "cloud_b",
            "tenkan",
            "kijun",
            "support_level",
            "resistance_level",
        ],
        default=["bb_lower", "bb_upper", "kama"],
    )
    chart(f, y=["close", *overlays], title="Causal technical features · adjusted price")
    indicator = st.selectbox(
        "Momentum / volatility", ["rsi", "macd", "macd_signal", "macd_histogram", "atr"]
    )
    chart(f, y=indicator, title=indicator.upper())
    if len(f):
        table(
            f[
                [
                    "market_regime",
                    "support_level",
                    "support_touches",
                    "resistance_level",
                    "resistance_touches",
                    "feature_status",
                ]
            ]
            .tail(5)
            .reset_index()
        )
    st.subheader("Reversal events")
    events = repo.events(ticker)
    selected = events[(events.event_date >= start) & (events.event_date <= end)]
    table(
        selected[
            [
                "event_date",
                "pattern_id",
                "market_regime",
                "rsi",
                "kama_slope",
                "prior_comparable_events_252",
            ]
        ].tail(100)
    )
    st.caption(
        f"{len(selected):,} recorded reversal events in this window. Warm-ups, missing sessions and delayed confirmations remain explicit. Pattern Discovery shows forward-return statistics."
    )


def sector(repo, ticker):
    coverage = repo.summaries()["patterns"]["sector_coverage"]
    selected = st.selectbox(
        "Sector peer group", list(coverage), index=list(coverage).index("Banking")
    )
    info = coverage[selected]
    st.write("Members", ", ".join(info["members"]) or "No eligible peer data")
    if selected != "Banking":
        st.warning(info["status"] + " · insufficient independent peers; no ranking is inferred.")
        return
    horizon = st.selectbox("Relative-performance horizon", [5, 10, 20, 60, 120], index=2)
    banks = info["members"]
    closes = pd.DataFrame({t: repo.features(t).close for t in banks})
    ranked = rank_sector_relative_strength(closes, banks, as_of="2026-11-23", horizon=horizon)
    table(ranked)
    st.caption(
        "Leave-subject-out peer medians; external banks are comparison peers, not additions to the mandatory study universe. Historical membership is unverified."
    )
    table(
        [
            {
                "pattern": r["pattern_id"],
                "status": r["validation_status"],
                "events": r["test"]["eligible_events"],
                "mean_relative_return": r["test"]["relative_returns"]["mean"],
            }
            for r in repo.pattern_rows("AKBNK", "sector", horizon)
        ]
    )


def fundamentals(repo, ticker):
    directory = repo.directory("context04")
    metrics = repo.artifact_json(directory, "fundamental_metrics.json")
    selected = [r for r in metrics if r["ticker"] == ticker]
    if not selected:
        st.warning(
            f"No genuine quarterly financial reports available for {ticker}. Select THYAO for the acquired issuer-report demonstration."
        )
        return
    st.info(
        "THYAO issuer reports · source units/currency preserved. Historical vintage verification and several ratios remain unavailable."
    )
    frame = repo.parquet(directory, "fundamentals.parquet")
    table(
        frame[
            [
                "period",
                "currency",
                "scale",
                "flow_basis",
                "revenue",
                "net_profit",
                "operating_cash_flow",
                "published_at",
                "available_at",
            ]
        ]
    )
    quarter = st.selectbox(
        "Financial quarter", [r["period"] for r in selected], index=len(selected) - 1
    )
    m = next(r for r in selected if r["period"] == quarter)
    table([{"Metric": k, **v} for k, v in m["metrics"].items()])
    with st.expander("Quarter values, changes and provenance"):
        st.json(m)
        st.json(repo.artifact_json(directory, "fundamental_changes.json"))
    reactions = repo.parquet(directory, "disclosure_reactions.parquet")
    horizon = st.selectbox("Post-disclosure sessions", [1, 5, 20, 60, 120], index=2)
    filtered = reactions[reactions.horizon == horizon]
    chart(
        filtered,
        x="period",
        y=["forward_return", "benchmark_return", "relative_return"],
        title="Retrospective post-disclosure returns (fractions)",
        kind="bar",
    )
    table(
        filtered[
            [
                "period",
                "available_at",
                "outcome_date",
                "forward_return",
                "relative_return",
                "revenue_qoq",
                "profit_qoq",
                "outcome_status",
                "sector_status",
            ]
        ]
    )


def macro(repo, ticker):
    directory = repo.directory("context04")
    data = repo.parquet(directory, "macro_observations.parquet")
    series = st.selectbox("Macroeconomic series", sorted(data.series_id.unique()))
    selected = data[data.series_id == series]
    chart(selected, x="observation_period", y="value", title=f"{series} · {selected.unit.iloc[0]}")
    st.caption(
        "Available sources differ by series. Observation/effective dates are not assumed publication dates; these charts are retrospective."
    )
    with st.expander("Source and timing metadata"):
        table(selected.tail(30))
    st.subheader("Macro regimes")
    regimes = repo.parquet(directory, "macro_regimes.parquet")
    table(
        regimes[
            [
                "date",
                "domestic_policy",
                "global_policy",
                "inflation_trend",
                "inflation_level",
                "historically_actionable",
            ]
        ].tail(30)
    )
    st.subheader("Timestamped news")
    news = repo.artifact_json(directory, "news_events.json")
    for item in news:
        st.markdown(f"[{item['headline']}]({item['source_url']})")
        st.caption(
            f"{item['publisher']} · published {item['published_at']} · {item['macro_topic']}"
        )
    st.subheader("Speech intelligence")
    st.warning(
        "BLOCKED · No instructor-approved media or genuine speech-recognition run. No transcript is presented."
    )
    st.json(repo.artifact_json(directory, "speech_coverage.json"), expanded=False)


def show_backtest(result):
    st.write("Execution status", result["status"])
    st.json(result["evaluation"], expanded=True)
    if "curve" not in result:
        st.warning("Execution unavailable; missing inputs are not assigned zero returns.")
        st.json(result.get("missing", result.get("record", {})), expanded=False)
        return
    metrics = result["metrics"]
    a = st.columns(4)
    for col, name, key, pct in zip(
        a,
        ["Ending capital (TRY)", "Cumulative return", "Sharpe", "Maximum drawdown"],
        ["ending_capital", "cumulative_return", "sharpe", "maximum_drawdown"],
        [False, True, False, True],
    ):
        col.metric(name, fmt(metrics.get(key), pct))
    a, b, c = st.columns(3)
    a.metric("Win rate", fmt(metrics.get("win_rate"), True))
    b.metric("Completed trades", str(metrics.get("trades", "Unavailable")))
    c.metric(
        "Difference vs XU100",
        fmt(result.get("relative_XU100", result.get("record", {}).get("relative_XU100")), True),
    )
    fig = go.Figure()
    curve = result["curve"]
    fig.add_scatter(x=curve.session, y=curve.equity, name="Strategy")
    for name, benchmark in result.get("benchmarks", {}).items():
        if "curve" in benchmark and not benchmark["curve"].empty:
            f = benchmark["curve"]
            fig.add_scatter(x=f.session, y=f.equity, name=name)
    fig.update_layout(
        template="plotly_white",
        title="Simulated equity · TRY",
        height=380,
        legend=dict(orientation="h"),
    )
    st.plotly_chart(fig, width="stretch")
    chart(curve, x="session", y="drawdown", title="Strategy drawdown (fraction)")
    st.caption(
        "Next-open fills; adjusted-price execution proxy; nominal TRY; benchmark exposure differs. Positive returns do not establish a verified candidate."
    )
    with st.expander("Trade history", expanded=True):
        table(result["trades"])
    with st.expander("Complete metrics, assumptions and warnings"):
        st.json(metrics)
        st.json(result.get("spec", result.get("record", {})), expanded=False)


def backtests(repo, ticker):
    if not guard(repo, ticker):
        return
    specs = [s for s in repo.specs() if s["universe"] == [ticker]]
    if not specs:
        st.warning(
            f"No predeclared executable strategy for {ticker}. Cached strategy coverage is limited; use ASELS, THYAO or AKBNK. Pattern research is available separately."
        )
        return
    mode = st.radio("Simulation mode", ["Cached research", "On-demand simulation"], horizontal=True)
    strategy = st.selectbox("Strategy", [s["strategy_id"] for s in specs])
    stage = st.selectbox("Chronological partition", ["test", "validation", "discovery"])
    rows = [r for r in repo.registry() if r["strategy_id"] == strategy and r["stage"] == stage]
    if mode == "Cached research":
        cost = st.selectbox("Recorded cost scenario", ["baseline", "zero", "higher"])
        row = next(r for r in rows if r["cost_scenario"] == cost)
        st.caption(
            "Frozen partition and original 100,000 TRY capital. Use on-demand mode to change capital, costs, dates or horizon."
        )
        show_backtest(repo.cached_backtest(row))
        st.subheader("Recorded cost sensitivity")
        table(
            [
                {
                    k: r.get(k)
                    for k in (
                        "cost_scenario",
                        "cumulative_return",
                        "total_trading_cost",
                        "trades",
                        "status",
                    )
                }
                for r in rows
            ]
        )
    else:
        spec = next(s for s in specs if s["strategy_id"] == strategy)
        with st.form("simulation"):
            start, end = dates("simulation_" + stage, *spec[stage])
            a, b, c, d = st.columns(4)
            horizon = a.selectbox(
                "Holding sessions", HORIZONS, index=HORIZONS.index(spec["holding_sessions"])
            )
            capital = b.number_input(
                "Initial simulated capital (TRY)",
                min_value=100.0,
                max_value=100000000.0,
                value=100000.0,
            )
            commission = c.number_input(
                "Commission per side (bps)", min_value=0.0, max_value=1000.0, value=10.0
            )
            slippage = d.number_input(
                "Slippage per side (bps)", min_value=0.0, max_value=1000.0, value=5.0
            )
            submitted = st.form_submit_button("Run simulation", type="primary")
        if submitted:
            with st.spinner("Running the deterministic execution service..."):
                st.session_state["simulation_result"] = repo.simulate(
                    ticker, strategy, stage, start, end, horizon, capital, commission, slippage
                )
                st.session_state["simulation_selection"] = (ticker, strategy, stage)
        if st.session_state.get("simulation_selection") == (ticker, strategy, stage):
            st.caption("Last explicitly submitted simulation. Widget changes do not rerun it.")
            show_backtest(st.session_state["simulation_result"])
    st.subheader("Financial strategy variants A–E")
    variants = [
        r
        for r in repo.registry()
        if r["universe"] == ticker
        and r["family"] == "variant_comparison"
        and r["stage"] == stage
        and r["cost_scenario"] == "baseline"
    ]
    table(
        [
            {k: r.get(k) for k in ("variant", "status", "cumulative_return", "trades", "missing")}
            for r in variants
        ]
    )
    st.caption(
        "C–E require unavailable historically verified context. Financial variants are separate from agent-harness experiments A–E."
    )


def show_case(case, replay=False):
    st.subheader("Recorded research" if replay else "Research result")
    explanation = case.get("explanation", {})
    st.info(
        "EXACT RECORDED REPLAY · no live inference"
        if replay
        else explanation.get("mode", "No explanation available")
    )
    st.write(case["question"])
    a, b, c = st.columns(3)
    a.metric("Educational action", case["action"])
    b.metric("Workflow", case["state"])
    c.metric("Human review", case["review"]["status"])
    st.caption(
        f"Analysis {case['analysis_id']} · {case.get('created_at', 'time not recorded')} · {case.get('provider', {}).get('model', 'offline')}"
    )
    selected = case.get("selection", {})
    st.info(
        f"Effective research horizon: {selected.get('horizon', 'not recorded')} trading sessions · {selected.get('ticker', '')}. Requested window: {selected.get('start', '')} to {selected.get('end', '')}. Pattern statistics use the frozen {selected.get('stage', '')} partition, not a re-estimated arbitrary window."
    )
    for warning in horizon_warnings(case["question"], selected.get("horizon", 20)):
        st.warning(warning)
    with st.expander("Actual provider execution versus initial readiness", expanded=True):
        st.json(execution_status(case))
        st.caption(
            "Model-role fallback and MCP failure are separate. Successful MCP calls can follow rejected model routing. Initial readiness is not a post-analysis inference result."
        )
        st.json(case.get("role_fallbacks", []), expanded=False)
    patterns, backtest_rows = committed_tables(case)
    if patterns:
        st.subheader("Committed pattern evidence")
        st.caption(
            "Original frozen display order, not best historical returns. Return and hit-rate values are fractions (0.01 = 1%). False sample_sufficient flags require caution. Older records may lack newly displayed fields."
        )
        table(patterns)
    if backtest_rows:
        st.subheader("Committed backtest evidence")
        table(backtest_rows)
    for line in explanation.get("interpretations", []):
        st.write(line)
    facts = explanation.get("facts", [])
    if facts:
        table(facts)
    st.write("Hypotheses", explanation.get("hypotheses", "No verified candidate."))
    st.write("Limitations", explanation.get("limitations", []))
    with st.expander("Quality gate and warnings", expanded=True):
        st.json(case.get("gate", {}))
        st.write(case.get("warnings", []))
    with st.expander("MCP calls and agent roles"):
        table(
            [
                {k: c.get(k) for k in ("tool", "role", "state", "started_at", "status")}
                for c in case["tool_calls"]
            ]
        )
        st.json(case["tool_calls"], expanded=False)
        st.json(ROLES, expanded=False)
    with st.expander("Committed evidence"):
        st.json(case["committed_evidence"], expanded=False)
    with st.expander("Workflow and provider audit"):
        st.json(case.get("transitions", []), expanded=False)
        st.json(case.get("provider_audit", []), expanded=False)


def assistant(repo, ticker):
    settings = ProviderSettings.environment(repo.root)
    choices = ["offline"] + ([settings.provider] if settings.provider != "offline" else [])
    provider = st.selectbox("Research provider", choices, index=len(choices) - 1)
    app = application(repo.root, provider)
    st.caption(
        f"Initial provider configuration (not an execution result): {app.provider_status()['status']} · model {app.provider.settings.model or 'none'}"
    )
    st.caption(
        "English or Turkish questions are sent to the configured model. Offline parsing is bounded; explicit stock/horizon selections remain authoritative."
    )
    with st.form("research_query"):
        question = st.text_area(
            "Research question",
            value="Explain why ASELS Bollinger strategies were rejected despite positive returns.",
            key="question",
            height=100,
        )
        horizon = st.selectbox("Research horizon", HORIZONS, index=2)
        st.caption(
            "Classroom medium/long-horizon selections: 20, 60 or 120 trading sessions. Explicit control is authoritative; wording conflicts are displayed with the submitted result."
        )
        submit = st.form_submit_button("Run research", type="primary")
    if submit:
        status = st.status("Starting controlled research...", expanded=True)

        def progress(analysis_id, state, result_status):
            status.update(label=state)

        try:
            st.session_state["analysis_case"] = run_query(
                app, question, ticker, horizon, progress=progress
            )
            status.update(label="Research recorded", state="complete", expanded=False)
        except Exception as exc:
            status.update(label="Research stopped safely", state="error")
            st.error(
                f"{type(exc).__name__}: provider or service unavailable. Offline mode and recorded replay remain available."
            )
    if "analysis_case" in st.session_state:
        st.caption("Last submitted analysis; changing controls does not automatically rerun it.")
        show_case(st.session_state["analysis_case"])


def history(repo, ticker):
    app = application(repo.root)
    rows = app.history()
    if not rows:
        st.info(
            "No saved analyses in this local decision database. Dashboard classroom exports remain available offline."
        )
        return
    lookup = {r["analysis_id"]: r for r in rows}
    selected = st.selectbox(
        "Saved analysis",
        list(lookup),
        format_func=lambda k: lookup[k]["question"][:85] + " · " + k[:8],
    )
    case = app.get_analysis(selected)
    if st.button("Verify and replay saved analysis", type="primary"):
        replay = app.replay(selected)
        st.success(
            f"Exact recorded replay verified {replay['verified_artifacts']} artifact references."
        )
        st.session_state["replayed_id"] = selected
    show_case(case, replay=st.session_state.get("replayed_id") == selected)
    st.subheader("Human review")
    if case["review"]["status"] != "PENDING_REVIEW":
        st.json(case["review"])
        return
    st.caption(
        "Only submit your actual review. Acceptance does not remove source blocks or certify a profitable investment."
    )
    with st.form("human_review"):
        reviewer = st.text_input("Reviewer name")
        reason = st.text_area("Review reasoning")
        decision = st.selectbox("Review decision", ["ACCEPT", "MODIFY", "REJECT"])
        action = st.selectbox(
            "Modified educational action (used only for MODIFY)",
            ["INVESTIGATE", "REJECT_SIGNAL", "ANALYSIS_UNSAFE"],
        )
        submit = st.form_submit_button("Save human review")
    if submit:
        try:
            app.review(
                selected, decision, reviewer, reason, action if decision == "MODIFY" else None
            )
            st.success("Human review saved to an append-only revision.")
            st.rerun()
        except ValueError as exc:
            st.error(str(exc))


def experiments(repo, ticker):
    data = repo.json("reports/agent06/experiment_metrics_corrected.json")
    st.warning(
        "Two questions, ten genuine local-model cells. Numerical hallucination rate is unavailable: no numerical claims were generated. This is not a comparative model-quality study."
    )
    fields = [
        "version",
        "question",
        "status",
        "numerical_claims",
        "numerical_hallucination_rate",
        "unverified_claim_rate",
        "invalid_tool_call_rate",
        "unsupported_conclusion_rate",
        "evidence_completeness",
        "tool_calls",
        "latency_seconds",
        "output_accepted",
        "cost",
        "human_review",
    ]
    table([{k: r.get(k) for k in fields} for r in data["rows"]])
    chart(
        pd.DataFrame(data["rows"]),
        x="version",
        y="latency_seconds",
        title="Actual experiment latency (seconds)",
        kind="bar",
    )
    st.caption(
        "Null is unavailable, not zero. Evidence completeness here is valid cited-ID fraction, not factual grounding. Exact replay is distinct from repeated stochastic inference. No real reviewer outcome was fabricated."
    )
    with st.expander("Metric correction and source hash"):
        st.json({k: v for k, v in data.items() if k != "rows"})


def quality(repo, ticker):
    market = repo.summaries()["market"]
    table(
        [
            {
                k: row.get(k)
                for k in (
                    "ticker",
                    "kind",
                    "observations",
                    "first_date",
                    "last_date",
                    "status",
                    "quarantined_count",
                    "missing_calendar_sessions",
                    "warnings",
                    "snapshot",
                )
            }
            for row in market["instruments"]
        ]
    )
    st.warning(
        "CCOLA remains blocked. Recent adjusted snapshots are not historical vintages. Most sectors lack independent peers; fundamental reports cover THYAO only; speech remains unapproved."
    )
    st.write("Remaining data requirements", market["remaining_blockers"])
    if st.button("Verify all preserved research snapshots"):
        from macroswing.market.history import verify_snapshot
        from macroswing.mcp_server.catalog import ResearchTools
        from macroswing.patterns.research import safe_path

        with st.spinner("Checking immutable source and research hashes..."):
            ResearchTools(repo.root)
            # The existing market verifier checks every snapshot in the pinned coverage file.
            count = 0
            for row in market["instruments"]:
                if "snapshot" not in row:
                    continue
                snapshot = verify_snapshot(safe_path(repo.root, row["snapshot"]))
                if (
                    snapshot["version"] != row["version"]
                    or snapshot["quality"]["observations"] != row["observations"]
                ):
                    raise ValueError("Market coverage mismatch")
                count += 1
            st.success(f"Research artifact verification passed. Market verifier: {count}")
    with st.expander("Sources, terms and historical verification results"):
        st.json(repo.json("reports/agent06/verification.json"), expanded=False)
        st.caption(
            "Local access does not establish redistribution permission. Review Yahoo/provider terms and issuer/news permissions before final packaging."
        )


def main():
    st.set_page_config(page_title="BIST Intelligence", page_icon="📈", layout="wide")
    st.markdown(
        "<style>.block-container{max-width:1400px;padding-top:2rem}h1{letter-spacing:-.04em}div[data-testid='stMetric']{background:white;border:1px solid #e4eaf3;border-radius:10px;padding:16px}section[data-testid='stSidebar']{border-right:1px solid #e4eaf3}div[data-testid='stMetricValue']{font-size:1.55rem}</style>",
        unsafe_allow_html=True,
    )
    root = Path(os.environ.get("BIST_ROOT", str(ROOT))).resolve()
    with st.sidebar.expander("About this project"):
        st.markdown(
            "**Student:** Yağız Ömür Arık  \n"
            "**Student ID:** 20190808027  \n"
            "**University:** Akdeniz University  \n"
            "**Department:** Computer Engineering  \n"
            "**Course:** CSE-481 Engineering Economics  \n"
            "**Instructor:** Dr. Alper Özcan  \n"
            "**Semester:** Fall 2026  \n"
            "**Submission Date:** November 30, 2026"
        )
    if (root / "SOURCE_EDITION.txt").exists() and not (root / "data/processed/market").exists():
        st.title("BIST Intelligence · academic source edition")
        st.warning(
            "Research datasets are excluded because redistribution permission is unresolved. No financial data is synthesized."
        )
        st.markdown((root / "DATA_ACCESS_AND_RIGHTS.md").read_text(encoding="utf-8"))
        st.info(
            "Source, synthetic unit tests, methodology and aggregate reports are included. Full research, MCP evidence queries and recorded replay require the authorized local cache described above."
        )
        return
    repo = repository(str(root))
    st.sidebar.title("BIST Intelligence")
    st.sidebar.caption("HISTORICAL RESEARCH TERMINAL")
    page = st.sidebar.radio("Research workspace", PAGES, key="page", label_visibility="collapsed")
    ticker = st.sidebar.selectbox("Study stock", [s["ticker"] for s in repo.universe], key="ticker")
    settings = ProviderSettings.environment(root)
    last_date = repo.json("reports/phase02_coverage.json")["last_date"]
    st.sidebar.caption(
        f"Configured provider: {settings.provider}\n\nModel: {settings.model or 'None'}\n\nCached research through {last_date}"
    )
    st.title("BIST Intelligence")
    st.caption("Agentic Historical Pattern Discovery & Financial Research")
    st.header(page)
    try:
        [
            dashboard,
            stock,
            patterns,
            technical,
            sector,
            fundamentals,
            macro,
            backtests,
            assistant,
            history,
            experiments,
            quality,
        ][PAGES.index(page)](repo, ticker)
    except Exception as exc:
        st.error(f"{type(exc).__name__}: {exc}")
        st.info(
            "The requested view could not be verified. Check local data/setup; no missing research values are synthesized."
        )
    st.divider()
    st.caption(
        "Educational research only. Historical results are not investment advice or guarantees. No broker connection or real-money transactions. All conclusions require human review."
    )
