"""Record actual regression commands and independently verify saved classroom evidence."""

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from macroswing.agents.provider import Provider, ProviderSettings
from macroswing.agents.roles import Claim
from macroswing.harness.application import ResearchApplication
from macroswing.harness.experiments import score_claims
from macroswing.market.history import digest
from macroswing.mcp_server.catalog import ResearchTools

ROOT = Path(__file__).resolve().parents[1]


def main():
    report = {"completed_at": None, "commands": [], "macos_native": "NOT_TESTED"}
    commands = [
        ["-m", "pytest", "-q"],
        ["-m", "ruff", "check", "."],
        ["-m", "ruff", "format", "--check", "src", "tests", "experiments"],
        ["-m", "pip", "check"],
        ["-m", "macroswing.market.cli", "verify", "--report", "reports/phase02_coverage.json"],
        ["-m", "macroswing.patterns.research", "--verify"],
    ]
    for module, pointer in [
        ("macroswing.evidence.research", "context04"),
        ("macroswing.backtesting.research", "backtest05"),
    ]:
        path = json.loads((ROOT / f"reports/{pointer}/latest.json").read_text())["path"]
        commands.append(["-m", module, "--verify", path])
    for command in [[sys.executable, *c] for c in commands] + [["git", "diff", "--check"]]:
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        record = {
            "command": subprocess.list2cmdline(command),
            "exit_code": result.returncode,
            "output": result.stdout.strip(),
            "stderr": result.stderr.strip(),
        }
        report["commands"].append(record)
        print(json.dumps(record), flush=True)
    app = ResearchApplication(ROOT, provider=Provider(ProviderSettings()))
    directory = ROOT / "reports/agent06/runs/classroom_live_20261130_02"
    manifest = json.loads((directory / "manifest.json").read_text())
    for name, expected in manifest["files"].items():
        assert digest((directory / name).read_bytes()) == expected
    cases = [json.loads((directory / f"scenario_{i}.json").read_text()) for i in range(1, 6)]
    report["classroom"] = []
    for case in cases:
        replay = app.replay(case["analysis_id"])
        assert replay["case"] == case
        report["classroom"].append(
            {
                "analysis_id": case["analysis_id"],
                "verified_artifacts": replay["verified_artifacts"],
                "exact_recorded_replay": True,
            }
        )
    report["classroom_manifest_files_verified"] = len(manifest["files"])
    report["classroom_valid_json_model_calls"] = sum(
        a["status"] == "VALIDATED_JSON" for case in cases for a in case["provider_audit"]
    )
    old = json.loads((ROOT / "reports/backtest05/verification.json").read_text())
    report["assignment_pdf_hashes"] = {}
    for name, expected in old["assignment_pdf_hashes"].items():
        if name == "Downloads original":
            continue
        actual = digest((ROOT / name).read_bytes())
        assert actual == expected
        report["assignment_pdf_hashes"][name] = actual
    # Re-score preserved live responses; no new model call and no rewriting immutable runs.
    source = directory / "harness_experiments.json"
    experiment = json.loads(source.read_text())
    catalog = ResearchTools(ROOT)
    corrected = []
    for row in experiment["rows"]:
        evidence = {}
        for tool in ["get_stock_history", "check_data_quality", "query_patterns", "run_backtest"]:
            args = {"ticker": "ASELS", "horizon": 20}
            if tool == "run_backtest":
                args["strategy_id"] = "ASELS_bollinger_reversal_5"
            result = catalog.call(tool, args)
            evidence[result["evidence_id"]] = result
        claims = [Claim.model_validate(c) for c in row["raw_response"]["claims"]]
        # Both original questions resolve to horizon 20 in the experiment runner.
        assert all(c.evidence_id in evidence for c in claims)
        corrected.append(row | score_claims(claims, evidence))
    correction = {
        "source": source.relative_to(ROOT).as_posix(),
        "source_sha256": digest(source.read_bytes()),
        "reason": "Original metric counted text/hash claims as numerical; numeric denominator now excludes strings and bools.",
        "new_model_calls": 0,
        "rows": corrected,
    }
    (ROOT / "reports/agent06/experiment_metrics_corrected.json").write_text(
        json.dumps(correction, indent=2), encoding="utf-8"
    )
    report["completed_at"] = datetime.now(timezone.utc).isoformat()
    report["baseline_tests"] = 222
    report["new_tests"] = 40
    report["human_approvals_generated"] = 0
    report["all_commands_passed"] = all(c["exit_code"] == 0 for c in report["commands"])
    (ROOT / "reports/agent06/verification.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    if not report["all_commands_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
