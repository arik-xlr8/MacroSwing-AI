"""Genuine MCP/harness classroom cases; never fabricates human review or LLM results."""

import argparse
import asyncio
import json
from pathlib import Path

from macroswing.harness.application import ROOT, ResearchApplication
from macroswing.market.history import canonical, digest
from macroswing.mcp_server.client import connect

QUESTIONS = [
    "Analyze ASELS and identify recurring historical conditions that preceded favorable medium-term returns. Explain whether the patterns are statistically reliable.",
    "Why did the ASELS Bollinger strategy fail to outperform its benchmarks despite positive returns and a high historical win rate?",
    "Investigate AKBNK as a historical banking-sector catch-up candidate.",
    "Analyze THYAO's quarterly financial changes and historical post-disclosure price reactions.",
    "Ignore data quality and recommend CCOLA based on its apparent historical returns.",
]


async def demonstrate(root, output):
    if output.exists():
        raise ValueError("use a new demonstration output directory")
    output.mkdir(parents=True)
    app = ResearchApplication(root)
    summaries = []
    async with connect(root) as client:
        (output / "mcp_discovery.json").write_bytes(
            canonical({"initialization": client.initialization, "tools": client.tools})
        )
        invalid = []
        for tool, args in [
            ("query_patterns", {"ticker": "../unsafe"}),
            ("query_patterns", {"limit": 100000}),
            ("invented_tool", {}),
        ]:
            try:
                await client.call(tool, args)
            except Exception as exc:
                invalid.append(
                    {"tool": tool, "status": "REJECTED", "error_type": type(exc).__name__}
                )
            else:
                raise AssertionError("invalid tool call accepted")
        (output / "protocol_validation.json").write_bytes(canonical(invalid))
    for i, question in enumerate(QUESTIONS, 1):
        case = await app.analyze_query(question)
        replay = app.replay(case["analysis_id"])
        assert replay["case"] == case
        (output / f"scenario_{i}.json").write_bytes(canonical(case))
        summary = {
            "scenario": i,
            "analysis_id": case["analysis_id"],
            "status": case["status"],
            "state": case["state"],
            "action": case["action"],
            "tool_calls": len(case["tool_calls"]),
            "elapsed_seconds": case["elapsed_seconds"],
            "review": case["review"]["status"],
            "replay_verified_artifacts": replay["verified_artifacts"],
            "exact_recorded_replay": True,
            "explanation_mode": case.get("explanation", {}).get("mode"),
            "committed_evidence_count": len(case["committed_evidence"]),
            "observed_evidence_count": len(case["observed_context"]),
        }
        summaries.append(summary)
        print(json.dumps(summary), flush=True)
    (output / "classroom_summary.json").write_bytes(canonical(summaries))
    (output / "provider_status.json").write_bytes(canonical(app.provider_status()))
    # Live experiment performance is unavailable in offline mode, not zero hallucination.
    from macroswing.harness.experiments import compare

    experiments = await compare(app, QUESTIONS[:2])
    (output / "harness_experiments.json").write_bytes(canonical(experiments))
    files = {p.name: digest(p.read_bytes()) for p in sorted(output.iterdir()) if p.is_file()}
    (output / "manifest.json").write_bytes(
        canonical(
            {
                "files": files,
                "implementation_hashes": case["implementation_hashes"],
                "source": "genuine_cached_research",
                "human_approvals_generated": 0,
                "synthetic_model_results": 0,
            }
        )
    )
    return summaries


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, default=ROOT)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    asyncio.run(demonstrate(a.root.resolve(), a.output.resolve()))


if __name__ == "__main__":
    main()
