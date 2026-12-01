"""Execute bounded genuine final query and preserve new acceptance evidence."""

import json
from pathlib import Path

from macroswing.market.history import digest
from macroswing.presentation.audit import execution_status
from macroswing.presentation.services import application, run_query

out = Path("reports/final")
out.mkdir(exist_ok=True)
app = application(provider_name="ollama")
old = app.get_analysis("c8adb117-ed7b-40de-b032-36d6147e1d68")
question = "Analyze ASELS using the available historical data from 2015 to 2026. Identify recurring patterns associated with favorable 60-trading-day returns. Compare their historical performance against XU100, report sample sizes, explain their validation status, and determine whether the evidence supports further investigation."
case = run_query(app, question, "ASELS", 60)
(out / "live_60_case.json").write_text(
    json.dumps(case, indent=2, ensure_ascii=False), encoding="utf-8"
)
replay = app.replay(case["analysis_id"])
assert replay["case"] == case
assert app.get_analysis(old["analysis_id"]) == old
assert case["selection"]["horizon"] == 60
for call in case["tool_calls"]:
    if call["tool"] == "run_backtest":
        assert call["result"]["data"]["result"]["spec"]["holding_sessions"] == 60
result = {
    "analysis_id": case["analysis_id"],
    "execution": execution_status(case),
    "elapsed_seconds": case["elapsed_seconds"],
    "action": case["action"],
    "state": case["state"],
    "replay_artifacts": replay["verified_artifacts"],
    "old_case_unchanged": True,
    "review": case["review"],
    "role_fallbacks": case.get("role_fallbacks", []),
    "file_sha256": digest((out / "live_60_case.json").read_bytes()),
}
(out / "live_verification.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
print(json.dumps(result), flush=True)
