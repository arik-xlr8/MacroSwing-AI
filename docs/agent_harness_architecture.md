# Agent, harness, evidence and memory architecture

**Phase 07 grounding update:** the model's final output is now `GroundedChoice`: actual evidence identifiers, zero-based verified-fact indices and permitted interpretation codes. It cannot supply financial values or change the gate's action. The application rejects empty/duplicate/out-of-range selections, reconstructs the selected `Explanation` from deterministic facts and applies the original exact validator. Compact prompts exclude full artifact dumps. Two real representative runs (backend and UI form) passed with live evidence-validated explanations; earlier immutable fallback runs remain unchanged. Streamlit integration is now implemented in `presentation/`; native Mac/visual-browser verification remain pending.

The outer `ResearchApplication` owns model access, actual MCP transport, state progression, deterministic gates and persistence. Existing financial modules remain independent workers. `Provider` supports local/remote JSON generation and explicitly reports offline fallback. The six roles in `agents/roles.py` share that provider; each has responsibility, allowed tools, typed selections and evidence references. They are lightweight constrained roles, not distributed model servers.

| Role | Authority |
|---|---|
| Financial Orchestrator | Resolve bounded intent, request permitted evidence and produce a schema-validated explanation |
| Market & Relative-Value | Interpret price, indicators, sectors, events and calendar/pattern diagnostics |
| Fundamental & Macro | Request and interpret actual available quarterly and macro evidence |
| News & Speech Intelligence | Distinguish source metadata, missing coverage and untrusted claims |
| Strategy & Backtest | Preview predefined financial A–E variants and request existing/bounded simulations |
| Risk & Data Quality | Explain quality findings; deterministic code retains final enforcement |

## State machine

All original 17 `HarnessState` values are reused in order. Adjacent transitions require the current state's mandatory tool results. Quality checks cannot be skipped; risk and explanation states require their deterministic outputs. State and role tool allowlists both apply. Model-selected empty tool lists cannot omit required checks. Invalid model selections are recorded and replaced with deterministic permitted routing.

Normal execution stops durably at `HUMAN_REVIEW`, `PENDING_REVIEW`. Only a real review closes the normal workflow. Hard data blocks, call-budget exhaustion, tool errors or timeouts use an explicit `SAFE_TERMINATION` edge to `LOG_AND_CLOSE`; remaining states receive `NOT_RUN_HARD_BLOCK` with a reason. The review record remains pending even for a blocked case. This edge is not an invented normal-state transition or an automatic approval.

Default bounds are 40 tool calls, 180 seconds of workflow time, provider timeouts and limited retries. Intent generation has its own bounded provider timeout before workflow execution. MCP calls have independent read timeouts. State/result snapshots persist after each completed state and on failure. The progress callback supplies analysis ID, state and status for the next UI. No model can execute arbitrary code/files, change source versions, override gates, invoke review or emit an unsupported candidate action.

## Evidence and explanations

Observed context includes actual bounded tool outputs. Committed evidence is a smaller set of validated research references, extended with actual backtests at the risk stage. Stable IDs bind the result payload; artifact hashes bind the research source. The original strict historical evidence builder is preserved unchanged. New commitment is explicitly scoped to verified **retrospective tool output**, never to source vintages proven available at historical decisions.

Model explanations use a closed schema: allowed action, existing evidence IDs, field-path/value claims and supported interpretation codes. Every claim must match the referenced tool field exactly. Invented IDs, wrong numbers, wrong paths, unsupported interpretations or altered actions cause rejection and a bounded regeneration attempt, then a deterministic grounded fallback. Free model prose is not admitted into financial factual statements. The response separates facts, interpretations, hypotheses and limitations. This sacrifices unrestricted prose to make numerical and conclusion validation enforceable.

The current deterministic action is derived from existing backtest gates and inherited quality blocks. All candidate eligibility stays false because no supported MR03 pattern or verified historical candidate exists. Missing fundamentals, peer groups, news/speech and release/vintage proof remain explicit. Positive returns, Sharpe or win rates cannot bypass these facts. This application performs retrospective research, not simulated point-in-time approval.

## Three memories and review

Temporal memory reuses preserved market, feature, event, context and backtest artifacts. Procedural memory records the state sequence, role/tool permissions, limits, code hashes and rule hash with each case. Episodic memory is a local SQLite database under ignored `data/memory/`, with append-only revisions, payload hashes and chained previous hashes. It records the original question, resolved selections, transitions/timestamps, actual MCP arguments/results, observed/committed evidence, strategy/backtest/gates, provider identity/audits, explanation and human review.

`review` accepts ACCEPT/MODIFY/REJECT/PENDING_REVIEW with reviewer identity and rationale. Modifications cannot create candidate actions or remove ANALYSIS_UNSAFE. Acceptance acknowledges the educational report; it does not certify data vintages. The local service trusts the human UI/CLI boundary; it does not implement remote user authentication. Tests use explicitly synthetic reviewers only in temporary databases. Classroom runs have no generated approvals.

Exact replay verifies the SQLite revision chain and referenced artifact hashes, then returns recorded data and explanation without model or network calls. It is distinct from rerunning an LLM, whose output may differ. The database is an integrity-audited local record, not cryptographically signed external storage or a substitute for access controls.

## Application interface for Streamlit

```python
from macroswing.harness.application import ResearchApplication

app = ResearchApplication()
case = await app.analyze_query(
    "Explain why ASELS Bollinger strategies were rejected",
    ticker="ASELS",
    date_range=("2024-01-01", "2026-11-23"),
    horizon=5,
)
saved = app.get_analysis(case["analysis_id"])
replay = app.replay(case["analysis_id"])
```

Also available: module-level `analyze_query`, `history`, `provider_status`, service-level `review`, and a state progress callback. Inputs and model/tool outputs use Pydantic schemas; case responses are JSON-compatible dictionaries with a stable documented field layout, not a fully modeled UI response hierarchy. The UI should show mode/provider, requested versus effective dates, warnings, pending review and artifact-backed charts. No Streamlit app or launcher is implemented in this phase.

## Academic A–E experiment boundary

`harness.experiments` implements separate quarantined profiles: A gets common source information as text; B can select bounded MCP tools; C adds ordered state/role permissions; D validates claims and deterministic action before accepting output; E adds memory and pending review/replay. Underlying tools retain safety blocks in every profile. The bounded experiment has four applicable tool families; other workflow states are explicitly not applicable to that comparison. It is not the same as financial strategy variants A–E.

Reported rates concern structured scalar claims and explicit tool requests, not unrestricted prose semantics. A missing denominator yields null. Source preparation calls are disclosed separately. Exact recorded replay is not repeated stochastic generation; the latter's reproducibility rate remains unavailable. Provider cost is null when no tariff is known. Raw experimental outputs stay quarantined and cannot enter the production recommendation path. Small samples do not establish comparative model superiority.
