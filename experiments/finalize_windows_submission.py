"""Audit and package only the curated academic staging directory."""

import hashlib
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pymupdf
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "submission_staging/windows_academic/BIST_Intelligence"
OUT = ROOT / "reports/windows_final"
PDF_NAME = "Yagiz_Omur_Arik_20190808027_CSE481_Report.pdf"
ZIP_NAME = "Yagiz_Omur_Arik_20190808027_CSE481_Source.zip"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


report_path = STAGE / "Final_Technical_Report.md"
report = report_path.read_text(encoding="utf-8")
with pymupdf.open(STAGE / PDF_NAME) as pdf:
    headings = re.findall(r"^## ((?:\d+\.|Appendix A\.).+)$", report, re.M)
    page_map = {}
    for heading in headings:
        for n, page in enumerate(pdf):
            if n >= 3 and " ".join(heading.split()) in " ".join(page.get_text().split()):
                page_map[heading] = n + 1
                break
assert len(page_map) == 17, page_map
start, end = report.index("## Contents"), report.index("## 1.")
contents = "## Contents\n\n" + "\n".join(f"{h} — page {n}" for h, n in page_map.items()) + "\n\n"
report_path.write_text(report[:start] + contents + report[end:], encoding="utf-8")
subprocess.run([sys.executable, str(STAGE / "scripts/render_report.py")], check=True)

with pymupdf.open(STAGE / PDF_NAME) as pdf:
    pdf_text = "\n".join(page.get_text() for page in pdf)
    assert pdf.metadata["author"] == "Yağız Ömür Arık"
    assert "20190808027" in pdf.metadata["subject"]
    assert "[EDIT:" not in pdf_text and "Student details to be completed" not in pdf_text
    for value in (
        "Yağız Ömür Arık",
        "20190808027",
        "Akdeniz University",
        "Computer Engineering",
        "CSE-481 Engineering Economics",
        "Dr. Alper Özcan",
        "Fall 2026",
        "November 30, 2026",
    ):
        assert value in pdf[0].get_text(), value
    outliers = []
    for n, page in enumerate(pdf):
        assert len(page.get_text().strip()) > 100
        for block in page.get_text("blocks"):
            if (
                block[0] < 40
                or block[2] > page.rect.width - 40
                or block[1] < 35
                or block[3] > page.rect.height - 20
            ):
                outliers.append(n + 1)
    assert not outliers, outliers
    pdf_result = {
        "pages": len(pdf),
        "opens": True,
        "nonempty_pages": len(pdf),
        "text_geometry_outliers": outliers,
        "images": sum(len(p.get_images()) for p in pdf),
        "contents_pages": page_map,
        "editable_placeholders": [],
        "author": pdf.metadata["author"],
        "subject": pdf.metadata["subject"],
    }

files = sorted(p for p in STAGE.rglob("*") if p.is_file() and p.name != "SUBMISSION_MANIFEST.json")
forbidden_names = {
    "AGENTS.md",
    "BIST_INTELLIGENCE_PROJECT_VISION.md",
    "FINAL_ACCEPTANCE.md",
    "progress.md",
    "roadmap.md",
    ".env",
}
forbidden_parts = {
    ".git",
    ".venv",
    "__pycache__",
    ".codex",
    ".idea",
    "node_modules",
    ".ruff_cache",
    ".pytest_cache",
    ".mypy_cache",
}
forbidden_suffixes = {".pyc", ".sqlite", ".sqlite3", ".db", ".parquet", ".log"}
secrets = [
    value
    for key, value in dotenv_values(ROOT / ".env").items()
    if value
    and len(value) >= 8
    and any(word in key.upper() for word in ("KEY", "TOKEN", "SECRET", "PASSWORD"))
]
hits = []
personal_paths = []
prose_hits = []
text_count = 0
for p in files:
    rel = p.relative_to(STAGE).as_posix()
    assert not (set(p.relative_to(STAGE).parts) & forbidden_parts), rel
    assert p.name not in forbidden_names and p.suffix not in forbidden_suffixes, rel
    assert not p.name.endswith("_acceptance.md"), rel
    if p.suffix.lower() in {
        ".py",
        ".md",
        ".json",
        ".yaml",
        ".toml",
        ".txt",
        ".csv",
        ".bat",
        ".command",
        ".example",
    }:
        text_count += 1
        text = p.read_text(encoding="utf-8-sig")
        assert not re.search(
            r"\[EDIT:|\[Student details|\[student number\]|\[full name\]", text, re.I
        ), rel
        if any(value in text for value in secrets) or re.search(
            r"sk-(?:proj-)?[A-Za-z0-9_-]{24,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|ghp_[A-Za-z0-9]{30,}",
            text,
        ):
            hits.append(rel)
        if re.search(
            r"C:[\\/]Users[\\/](?!name[\\/])|Masaüstü|/Users/yagiz|/home/yagiz", text, re.I
        ):
            personal_paths.append(rel)
        # The requested academic AI-use appendix legitimately identifies the coding tool.
        inspected_prose = text
        if rel in {"AI_USE_APPENDIX.md", "Final_Technical_Report.md"}:
            inspected_prose = inspected_prose.split("## Appendix A.")[0]
        if p.suffix == ".md" and re.search(
            r"Codex|ChatGPT|AGENTS\.md|BIST_INTELLIGENCE_PROJECT_VISION|user authorized|phase implementation|deadline|workstream|roadmap|_acceptance\.md|reports/final|reports/ui07/verification",
            inspected_prose,
            re.I,
        ):
            prose_hits.append(rel)
assert not hits and not personal_paths and not prose_hits, (hits, personal_paths, prose_hits)
assert "C:\\Users" not in pdf_text
index = (STAGE / "FINAL_DELIVERABLES_INDEX.md").read_text(encoding="utf-8")
rows = [line.split("|")[1:-1] for line in index.splitlines() if re.match(r"\| \d+ \|", line)]
assert len(rows) == 13
for row in rows:
    for item in row[2].split(";"):
        relative = item.strip().split(" §")[0]
        assert (STAGE / relative).exists(), relative
manifest = {
    "edition": "ACADEMIC_SOURCE",
    "source_datasets_included": False,
    "files": [
        {"path": p.relative_to(STAGE).as_posix(), "bytes": p.stat().st_size, "sha256": sha(p)}
        for p in files
    ],
}
save(STAGE / "SUBMISSION_MANIFEST.json", manifest)
archive = OUT / ZIP_NAME
with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for p in [*files, STAGE / "SUBMISSION_MANIFEST.json"]:
        z.write(p, "BIST_Intelligence/" + p.relative_to(STAGE).as_posix())
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    assert len(z.namelist()) == len(files) + 1
    for item in manifest["files"]:
        assert (
            hashlib.sha256(z.read("BIST_Intelligence/" + item["path"])).hexdigest()
            == item["sha256"]
        )
result = {
    "archive_bytes": archive.stat().st_size,
    "archive_sha256": sha(archive),
    "archive_entries": len(files) + 1,
    "crc_and_manifest_hashes": "PASS",
    "text_files_inspected": text_count,
    "secret_pattern_hits": hits,
    "known_local_secret_hits": hits,
    "personal_path_hits": personal_paths,
    "development_prose_hits": prose_hits,
    "explicit_exceptions": [
        "Operational role/system prompts retained",
        "Genuine experimental questions and hash-based model claims retained",
        "Synthetic test path C:/Users/name/data is a path-rejection fixture",
        "Historical MR03/phase identifiers in executable schemas and provenance are stable research identifiers, not implementation instructions",
    ],
    "deliverables": {str(int(row[0].strip())): row[3].strip() for row in rows},
    "pdf": pdf_result,
}
save(OUT / "identified_archive_audit.json", result)
print(json.dumps(result, ensure_ascii=False, indent=2))
