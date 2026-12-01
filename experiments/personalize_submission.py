"""Apply confirmed academic identity and a provenance-backed AI-use appendix."""

import ast
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "submission_staging/windows_academic/BIST_Intelligence"
HISTORY = ROOT / "data/cache/submission_history/identification_20261130"
HISTORY.mkdir(parents=True, exist_ok=True)
PDF_NAME = "Yagiz_Omur_Arik_20190808027_CSE481_Report.pdf"
IDENTITY = """Student: Yağız Ömür Arık

Student ID: 20190808027

University: Akdeniz University

Department: Computer Engineering

Course: CSE-481 Engineering Economics

Instructor: Dr. Alper Özcan

Semester: Fall 2026

Submission Date: November 30, 2026"""


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


for name in ["src/macroswing/presentation/app.py", "tests/test_final_delivery.py"]:
    shutil.copy2(ROOT / name, STAGE / name)
for path in [
    STAGE / "README.md",
    STAGE / "FINAL_DELIVERABLES_INDEX.md",
    STAGE / "CLASSROOM_DEMO_GUIDE.md",
    *(STAGE / "reports").glob("*.md"),
]:
    original = path.read_text(encoding="utf-8")
    if "Student ID: 20190808027" not in original:
        first, rest = original.split("\n", 1)
        path.write_text(first + "\n\n" + IDENTITY + "\n" + rest, encoding="utf-8")

records = []
specs = [
    (
        "c8c88d94-0183-46b7-9015-b846b0d58ebf",
        "The central idea of our project is an AI-powered historical financial pattern discovery and investment research system for BIST 100.",
        "Historical-data research design",
        "src/macroswing/market/history.py",
    ),
    (
        "2630b0a3-e32d-4d6c-a89b-98fa85e2497d",
        "Implement or complete deterministic calculations for all technical indicator families required by the instructor:",
        "Technical indicators and event research",
        "src/macroswing/technical/engine.py",
    ),
    (
        "73c1798e-2a6b-4cdf-8670-e2265b03c511",
        "If a provider requires credentials that are unavailable, document the blocker and implement a legitimate offline import path.",
        "Context and unavailable-source handling",
        "src/macroswing/evidence/context.py",
    ),
    (
        "ba006dc7-5a4f-43ee-b889-e5fb2aed5a82",
        "Implement a genuine execution-aware educational backtesting engine.",
        "Execution and accounting",
        "src/macroswing/backtesting/engine.py",
    ),
    (
        "ddcbde7f-60d2-4ed2-a52c-371cf5d68773",
        "Implement an actual MCP server exposing the instructor-required deterministic tools.",
        "MCP and constrained orchestration",
        "src/macroswing/mcp_server/server.py",
    ),
    (
        "89b98644-36ea-4ced-8b46-82435ffa072b",
        "Reuse all existing services and generated artifacts. Do not recreate the analytical engine, repeat market downloads or alter previous research findings.",
        "Research interface",
        "src/macroswing/presentation/app.py",
    ),
    (
        "afb72a1a-beed-4b59-94ce-436cc9ee83bb",
        "Display actual committed evidence values directly from deterministic outputs.",
        "Evidence presentation and academic documentation",
        "src/macroswing/presentation/audit.py",
    ),
]
for n, (attachment, prompt, purpose, artifact) in enumerate(specs, 1):
    original = Path("C:/Users/yagiz/.codex/attachments") / attachment / "Pasted text.txt"
    assert prompt in original.read_text(encoding="utf-8")
    records.append(
        {
            "id": f"D{n}",
            "tool": "OpenAI Codex coding assistant",
            "model_identifier": "not retained in project records",
            "prompt_excerpt_verbatim": prompt,
            "source_request_sha256": sha(original),
            "purpose": purpose,
            "material_output_artifact": artifact,
            "output_sha256": sha(STAGE / artifact),
            "output_record_type": "Final AI-assisted implementation artifact; not a verbatim historical assistant response",
            "original_complete_response": "not retained in supplied project records",
        }
    )

case = json.loads((ROOT / "reports/final/live_60_case.json").read_text(encoding="utf-8"))
provider_tree = ast.parse((ROOT / "src/macroswing/agents/provider.py").read_text(encoding="utf-8"))
system = next(
    n.value
    for n in ast.walk(provider_tree)
    if isinstance(n, ast.Constant)
    and isinstance(n.value, str)
    and n.value.startswith("Educational financial research. Return")
)
app_tree = ast.parse((ROOT / "src/macroswing/harness/application.py").read_text(encoding="utf-8"))
instruction = next(
    n.value
    for n in ast.walk(app_tree)
    if isinstance(n, ast.Constant)
    and isinstance(n.value, str)
    and n.value.startswith("Select the fact_indices")
)
runtime = {
    "case_id": case["analysis_id"],
    "provider": "Ollama",
    "model": "llama3.1:8b",
    "question_verbatim": case["question"],
    "current_operational_system_prefix": system,
    "current_operational_selection_instruction": instruction,
    "prompt_record_limit": "Question and accepted structured output are retained. The operational templates are quoted from submitted source; the complete original serialized network request was not archived and is not reconstructed here.",
    "accepted_model_output_verbatim_structured": case["grounding_selection"],
    "deterministically_rendered_mode": case["explanation"]["mode"],
    "deterministic_action": case["action"],
    "review": case["review"],
    "source_export_sha256": sha(ROOT / "reports/final/live_60_case.json"),
}
experiment = json.loads((STAGE / "reports/experiment_metrics.json").read_text(encoding="utf-8"))[
    "rows"
][0]
policy = [
    "AI tools may support idea generation, coding assistance and understanding.",
    "Students remain responsible for the analysis, interpretation and final work.",
    "Prompts and materially used AI outputs should be documented in the appendix.",
    "Financial outputs must be verified against the underlying data and code.",
]
evidence = {
    "policy_source": "Instructor Week 1 lecture slides, week_1_BIST_Python_MCP.pdf, page 31; exact wording supplied by the student",
    "policy_wording": policy,
    "development_records": records,
    "runtime_record": runtime,
    "experiment_example": {
        "question_verbatim": experiment["question"],
        "profile": experiment["version"],
        "recorded_raw_response": experiment["raw_response"],
        "acceptance": "Quarantined experimental output, not accepted financial evidence",
    },
}
(STAGE / "reports/ai_use_records.json").write_text(
    json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8"
)

table = "| Record | Genuine prompt excerpt | Materially used output / treatment |\n|---|---|---|\n"
for record in records:
    table += f"| {record['id']} | {record['prompt_excerpt_verbatim']} | {record['purpose']}; {record['material_output_artifact']} |\n"
appendix = (
    """## Appendix A. AI use, prompts and materially used outputs

### A.1 Policy and responsibility

The course policy is attributed to the instructor's Week 1 lecture slides, week_1_BIST_Python_MCP.pdf, page 31. Its exact wording was supplied by the student; the slide file itself was not available for independent inspection. The policy permits AI assistance for ideas, coding and understanding, retains student responsibility for analysis and the final work, requires documentation of prompts/materially used outputs, and requires financial outputs to be checked against data and code.

OpenAI Codex assisted with implementation, testing, debugging, document preparation and packaging. The development assistant's per-call model identifier and complete historical response transcripts were not retained in the supplied project records. This appendix therefore distinguishes exact retained excerpts, final implementation artifacts and measured runtime responses. It does not reconstruct missing conversations or claim that every historical response has been recovered. Yağız Ömür Arık remains responsible for the analysis, interpretation and final submitted work; this declaration does not imply that a pending application review has occurred.

### A.2 Development assistance: retained prompts and used artifacts

The following are verbatim, academically relevant excerpts from genuine project requests. The output column identifies the submitted AI-assisted implementation material, rather than claiming a verbatim historical assistant reply. Source-request hashes and output-file hashes are recorded in reports/ai_use_records.json. Unrelated personal exchanges, timing instructions and temporary development logs are excluded.

"""
    + table
    + """

The technical report, installation documentation, deliverable index and demonstration guide also used AI-assisted drafting and revision. Their factual claims were checked against the preserved research artifacts and executed verification records. The student's subsequent identification request supplied the cover details; those details were not inferred by an AI tool. Original generated prose before editing is not available as a complete historical response transcript.

### A.3 Actual research-model prompt and accepted output

The genuine recorded case used local Ollama llama3.1:8b. Its retained user question is quoted verbatim:

"""
    + case["question"]
    + """

The operational system instruction in the submitted implementation states:

"""
    + system
    + """

The final-selection instruction in the submitted implementation states:

"""
    + instruction
    + """

These are source-code templates, not a reconstructed wire-level request log. The full serialized original request, including source-bearing payloads, is unavailable in this appendix. The actual accepted model choice retained by the case was:

Evidence IDs: """
    + ", ".join(case["grounding_selection"]["evidence_ids"])
    + ".\n\nFact indices: "
    + ", ".join(map(str, case["grounding_selection"]["fact_indices"]))
    + ".\n\nInterpretation codes: "
    + ", ".join(case["grounding_selection"]["interpretations"])
    + """.

The structured model choice is preserved exactly in reports/ai_use_records.json. Python rendered the financial values from verified tool facts; the model choice itself supplied no financial arithmetic. The run recorded 17 successful MCP calls, 13 schema-valid responses and LIVE_LLM_EVIDENCE_VALIDATED. The deterministic action was REJECT_SIGNAL and genuine human review remained PENDING_REVIEW.

### A.4 Experimental outputs and verification

Ten genuine A–E experimental cells and their recorded structured outputs are retained in reports/experiment_metrics.json. They include the actual questions, artifact-hash claims, tool counts, timings and validation results. For example, profile A's first recorded response selected REJECT_SIGNAL and cited three string/hash claims using filesystem paths where scalar JSON field paths were required. These were quarantined unverified claims, not accepted numerical evidence. All 30 experimental claims were nonnumerical; numerical hallucination rate is unavailable, not zero. The appendix JSON reproduces that first recorded response exactly and points to all ten cells.

Financial results were verified against deterministic code and preserved datasets: 35 market snapshots, 44 pattern artifacts, 22 contextual artifacts and 20 backtest artifacts passed immutable checks. The full-cache baseline suite passed 292 tests before the identification-only revision; targeted identity/About and document checks cover that revision. The reported ASELS return, benchmark returns, trade count and risk measures were checked on the common 724-session grid. No AI-generated price, favorable strategy, speech transcript or human approval was substituted for missing evidence. Hashes establish stored-byte integrity, not historical source-vintage truth.

This appendix implements the supplied course disclosure requirements using available genuine records. Completeness is bounded by the unavailable historical assistant responses and full network prompt payloads; no missing record has been invented. Source-data exclusions and remaining empirical limitations are unchanged.
"""
)
(STAGE / "AI_USE_APPENDIX.md").write_text(
    "# Academic appendix: AI use and disclosure\n\n" + IDENTITY + "\n\n" + appendix,
    encoding="utf-8",
)
report_path = STAGE / "Final_Technical_Report.md"
report = report_path.read_text(encoding="utf-8")
if "## Appendix A." in report:
    report = report[: report.index("## Appendix A.")]
abstract = report.index("## Abstract")
title = report.splitlines()[0]
report = (
    title
    + "\n\n"
    + IDENTITY
    + "\n\nEducational retrospective research. No brokerage integration, real orders, managed funds or personalized investment advice.\n\n"
    + report[abstract:]
)
report = report.replace(
    "No separate institutional AI-use policy was supplied for verification.",
    "The course AI Use Policy and retained prompt/output evidence are documented in Appendix A.",
)
report = report.replace("Student details to be completed", "Yağız Ömür Arık")
report_path.write_text(report.rstrip() + "\n\n" + appendix + "\n", encoding="utf-8")

renderer = STAGE / "scripts/render_report.py"
s = renderer.read_text(encoding="utf-8").replace(
    'str(ROOT / "Final_Technical_Report.pdf")', f'str(ROOT / "{PDF_NAME}")'
)
s = s.replace(
    'author="[Student details to be completed]",',
    'author="Yağız Ömür Arık",\n    subject="Student ID: 20190808027; Akdeniz University; Computer Engineering; CSE-481 Engineering Economics; Instructor: Dr. Alper Özcan; Fall 2026; Submission Date: November 30, 2026",\n    keywords="Yağız Ömür Arık, 20190808027, CSE-481, Fall 2026, historical financial research, AI-use disclosure",',
)
renderer.write_text(s, encoding="utf-8")
old_pdf = STAGE / "Final_Technical_Report.pdf"
if old_pdf.exists():
    assert old_pdf.resolve().is_relative_to(STAGE.resolve())
    assert HISTORY.resolve().is_relative_to(ROOT.resolve())
    shutil.move(str(old_pdf), str(HISTORY / "pre_identification_report.pdf"))
for p in STAGE.rglob("*.md"):
    s = p.read_text(encoding="utf-8").replace("Final_Technical_Report.pdf", PDF_NAME)
    s = s.replace(
        "editable student identifiers and future live presentation remain.",
        "the future live presentation remains; student identification is supplied.",
    )
    s = s.replace("personal identifiers, human review", "human review")
    p.write_text(s, encoding="utf-8")
for name in ["README.md", "FINAL_DELIVERABLES_INDEX.md", "CLASSROOM_DEMO_GUIDE.md"]:
    p = STAGE / name
    p.write_text(
        p.read_text(encoding="utf-8")
        + "\nAI-use disclosure: see AI_USE_APPENDIX.md, Appendix A of the report and reports/ai_use_records.json.\n",
        encoding="utf-8",
    )
root_readme = ROOT / "README.md"
if "Student ID: 20190808027" not in root_readme.read_text(encoding="utf-8"):
    shutil.copy2(root_readme, HISTORY / "README_before_identification.md")
    root_readme.write_text(
        "# Submission identification\n\n"
        + IDENTITY
        + "\n\n---\n\n"
        + root_readme.read_text(encoding="utf-8"),
        encoding="utf-8",
    )
print("Identification and genuine AI-use disclosure inserted; report is ready to render.")
