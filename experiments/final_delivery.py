"""Audited separate source/private archives and extracted-copy verification."""

import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
import zipfile
from pathlib import Path
from urllib.request import urlopen

from dotenv import dotenv_values

from macroswing.market.history import digest
from macroswing.presentation.services import Repository

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/final"
DEST = ROOT / "FINAL_SUBMISSION"
CACHE = ROOT / "data/cache/final_delivery"


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")


def run(args, cwd=ROOT, env=None, timeout=180):
    result = subprocess.run(
        args,
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    return {
        "command": " ".join(str(x) for x in args).replace(str(ROOT), "."),
        "exit_code": result.returncode,
        "stdout": result.stdout,
        "stderr": result.stderr,
    }


def verify_research():
    r = Repository(ROOT)
    commands = [
        ["-m", "ruff", "check", "src", "tests", "experiments"],
        ["-m", "ruff", "format", "--check", "src", "tests", "experiments"],
        ["-m", "pip", "check"],
        ["-m", "macroswing.market.cli", "verify", "--report", "reports/phase02_coverage.json"],
        ["-m", "macroswing.patterns.research", "--verify"],
        ["-m", "macroswing.evidence.research", "--verify", r.directory("context04")],
        ["-m", "macroswing.backtesting.research", "--verify", r.directory("backtest05")],
    ]
    results = [run([sys.executable, *args]) for args in commands]
    results.append(run(["git", "diff", "--check"]))
    assert all(x["exit_code"] == 0 for x in results), results
    assert (
        digest((ROOT / "docs/assignment.pdf").read_bytes())
        == "492fcdb9df6f0fda0165b8ff28ad3fd3e366b12ff2e17f10f8fcbf1ba2bc0bfa"
    )
    write(
        OUT / "verification.json",
        {
            "commands": results,
            "full_tests": "291 passed in 63.99s initial final regression; final rerun recorded in FINAL_ACCEPTANCE.md",
            "research_unchanged": True,
            "original_assignment_hash_unchanged": True,
        },
    )


def files_under(folder):
    return {
        p.relative_to(ROOT).as_posix()
        for p in (ROOT / folder).rglob("*")
        if p.is_file()
        and "__pycache__" not in p.parts
        and not any(x.endswith(".egg-info") for x in p.parts)
    }


def package():
    DEST.mkdir(exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    r = Repository(ROOT)
    common = set()
    for folder in ("src", "configs", "tests", "experiments", ".streamlit"):
        common |= files_under(folder)
    common |= {p.relative_to(ROOT).as_posix() for p in ROOT.glob("*.md")}
    common |= {p.relative_to(ROOT).as_posix() for p in (ROOT / "docs").glob("*.md")}
    common |= {p.name for p in ROOT.glob("requirements-*-lock.txt")}
    common |= {
        "pyproject.toml",
        "streamlit_app.py",
        ".env.example",
        ".gitignore",
        "START_MAC.command",
        "SETUP_MAC.command",
        "START_WINDOWS.bat",
        "SETUP_WINDOWS.bat",
        "Final_Technical_Report.pdf",
    }
    # Original analytical prose and aggregate outputs only in distributable source.
    common |= {
        p.relative_to(ROOT).as_posix()
        for p in (ROOT / "reports").rglob("*.md")
        if "replay" not in p.parts
    }
    common |= {
        "reports/phase02_coverage.json",
        "reports/mr03/summary.json",
        "reports/mr03/run_manifest.json",
        "reports/mr03/frozen_design.json",
        "reports/agent06/experiment_metrics_corrected.json",
    }
    for phase in ("context04", "backtest05", "agent06"):
        common.add(f"reports/{phase}/latest.json")
        folder = r.directory(phase)
        for name in ("summary.json", "run_manifest.json", "manifest.json", "source_catalog.json"):
            if (ROOT / folder / name).exists():
                common.add(folder + "/" + name)
    for folder in ("reports/ui07", "reports/final"):
        common |= {
            p
            for p in files_under(folder)
            if not p.endswith(
                (
                    "live_60_case.json",
                    "live_grounding_case.json",
                    "live_ui_case.json",
                    "packages.json",
                )
            )
            and "/figures/" in p
            or False
        }
    common |= {
        "reports/final/live_verification.json",
        "reports/final/verification.json",
        "reports/final/pdf_verification.json",
    }
    private = set(common)
    private |= files_under("reports/ui07") | files_under("reports/final")
    private.discard("reports/final/packages.json")
    for folder in ["reports/mr03"] + [
        r.directory(p) for p in ("context04", "backtest05", "agent06")
    ]:
        private |= files_under(folder)
        m = ROOT / folder / "run_manifest.json"
        if m.exists():
            private |= set(
                json.loads(m.read_text(encoding="utf-8"))
                .get("identity", {})
                .get("input_hashes", {})
            )
    for item in r.summaries()["market"]["instruments"]:
        if "snapshot" in item:
            private |= files_under(item["snapshot"])
    db_copy = CACHE / "analyses.sqlite3"
    with (
        sqlite3.connect(ROOT / "data/memory/analyses.sqlite3") as source,
        sqlite3.connect(db_copy) as target,
    ):
        source.backup(target)
    # Exact configured-secret values and token patterns, including every SQLite revision.
    secrets = [
        v
        for k, v in dotenv_values(ROOT / ".env").items()
        if v and any(x in k.upper() for x in ("KEY", "TOKEN", "SECRET", "PASSWORD")) and len(v) >= 8
    ]
    pattern = re.compile(
        rb"(?:sk-(?:proj-)?[A-Za-z0-9_-]{25,}|ghp_[A-Za-z0-9]{30,}|AKIA[A-Z0-9]{16})"
    )
    exposures = []
    for name in sorted(private):
        path = ROOT / name
        if (
            path.suffix.lower()
            in (".py", ".md", ".txt", ".json", ".yaml", ".csv", ".bat", ".command", ".toml")
            or path.name == ".env.example"
        ):
            content = path.read_bytes()
            if pattern.search(content) or any(v.encode() in content for v in secrets):
                exposures.append(name)
    with sqlite3.connect(db_copy) as db:
        payloads = [x[0] for x in db.execute("SELECT payload FROM revisions")]
    db_exposure = any(pattern.search(x.encode()) or any(v in x for v in secrets) for x in payloads)
    ignored = run(["git", "check-ignore", ".env"])["exit_code"] == 0
    tracked = bool(run(["git", "ls-files", ".env"])["stdout"].strip())
    audit = {
        "env_ignored": ignored,
        "env_tracked": tracked,
        "configured_secret_count": len(secrets),
        "scanned_package_candidates": len(private),
        "sqlite_revisions_scanned": len(payloads),
        "exposure_paths": exposures,
        "sqlite_secret_match": db_exposure,
        "scope": "All candidate text files plus all SQLite revision payloads; configured values and common token patterns. No secret values printed. Not a universal guarantee.",
    }
    assert ignored and not tracked and not exposures and not db_exposure, audit
    write(OUT / "secrets_audit.json", audit)
    common.add("reports/final/secrets_audit.json")
    private.add("reports/final/secrets_audit.json")
    results = []
    for title, paths, personal in [
        ("BIST_Intelligence_Source", common, False),
        ("BIST_Intelligence_Mac_Presentation", private, True),
    ]:
        zip_path = (ROOT if personal else DEST) / (title + ".zip")
        hashes = {}
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for name in sorted(paths):
                assert not name.startswith(("/", "..")) and not any(
                    x in name.split("/")
                    for x in (".env", ".git", ".venv", ".venv-mac", "__pycache__")
                )
                content = (ROOT / name).read_bytes()
                hashes[name] = digest(content)
                z.writestr(title + "/" + name, content)
            if personal:
                content = db_copy.read_bytes()
                hashes["data/memory/analyses.sqlite3"] = digest(content)
                z.writestr(title + "/data/memory/analyses.sqlite3", content)
            else:
                content = b"Academic source edition. Restricted datasets are excluded. See DATA_ACCESS_AND_RIGHTS.md.\n"
                hashes["SOURCE_EDITION.txt"] = digest(content)
                z.writestr(title + "/SOURCE_EDITION.txt", content)
            z.writestr(
                title + "/PACKAGE_MANIFEST.json",
                json.dumps({"personal_cache_only": personal, "files": hashes}, indent=2),
            )
        with zipfile.ZipFile(zip_path) as z:
            assert z.testzip() is None
            for info in z.infolist():
                name = info.filename.split("/", 1)[1]
                if name in hashes:
                    assert digest(z.read(info)) == hashes[name]
        results.append(
            {
                "path": zip_path.relative_to(ROOT).as_posix(),
                "bytes": zip_path.stat().st_size,
                "sha256": digest(zip_path.read_bytes()),
                "files": len(hashes) + 1,
                "crc_and_sha256": "PASS",
                "personal_cache_only": personal,
            }
        )
    for name in (
        "Final_Technical_Report.pdf",
        "Final_Technical_Report.md",
        "FINAL_DELIVERABLES_INDEX.md",
        "CLASSROOM_DEMO_GUIDE.md",
        "MAC_SETUP_GUIDE.md",
        "DATA_ACCESS_AND_RIGHTS.md",
        "FINAL_ACCEPTANCE.md",
    ):
        if (ROOT / name).exists():
            shutil.copy2(ROOT / name, DEST / name)
    write(OUT / "packages.json", results)
    print(json.dumps(results), flush=True)


def smoke():
    results = []
    for info in json.loads((OUT / "packages.json").read_text()):
        archive = ROOT / info["path"]
        target = CACHE / ("extracted Ç " + archive.stem)
        if target.exists():
            raise ValueError("Extraction target already exists; preserve prior verification")
        target.mkdir()
        with zipfile.ZipFile(archive) as z:
            z.extractall(target)
        extracted = target / archive.stem
        env = dict(
            os.environ,
            PYTHONPATH=str(extracted / "src"),
            BIST_ROOT=str(extracted),
            MACROSWING_PROVIDER="offline",
            MACROSWING_MEMORY_PATH=str(extracted / "data/memory/analyses.sqlite3"),
            PYTHONIOENCODING="utf-8",
        )
        script = """
import json
from pathlib import Path
from streamlit.testing.v1 import AppTest
from macroswing.harness.application import ROOT
from macroswing.presentation.launch import preflight
assert ROOT==Path.cwd()
preflight(ROOT)
at=AppTest.from_file(str(ROOT/'streamlit_app.py'),default_timeout=60).run()
assert not at.exception and not at.error
result={'portable_import':True,'preflight':True,'streamlit_AppTest':True}
if not (ROOT/'SOURCE_EDITION.txt').exists():
 from macroswing.presentation.services import Repository,application,run_query
 from macroswing.mcp_server.catalog import ResearchTools
 repo=Repository(ROOT);ResearchTools(ROOT)
 assert len(repo.stock_comparison('ASELS','2024-01-01','2026-11-23')[0])>0
 app=application(ROOT,'offline')
 replay=app.replay('0f0ccd32-7f1f-4b46-b060-6094f6e0a81a')
 case=run_query(app,'Analyze ASELS patterns over 60 trading sessions','ASELS',60)
 assert case['state']=='HUMAN_REVIEW' and len(case['tool_calls'])==17
 assert app.replay(case['analysis_id'])['case']==case
 assert repo.recorded_demo(2)
 result.update(mcp_tools=17,offline_query=True,exact_replay=True,recorded_classroom=True,research_integrity=True)
else:
 assert any('excluded' in w.value for w in at.warning)
 result['restricted_data_notice']=True
print(json.dumps(result))
"""
        check = run([sys.executable, "-c", script], cwd=extracted, env=env)
        assert check["exit_code"] == 0, check
        subset = None
        if not info["personal_cache_only"]:
            subset = run(
                [
                    sys.executable,
                    "-m",
                    "pytest",
                    "-q",
                    "tests/test_config.py",
                    "tests/test_contracts.py",
                    "tests/test_package.py",
                ],
                cwd=extracted,
                env=env,
            )
            assert subset["exit_code"] == 0, subset
        port = 8517 if info["personal_cache_only"] else 8518
        log = CACHE / (archive.stem + "_server.log")
        with log.open("w", encoding="utf-8") as stream:
            server = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "streamlit",
                    "run",
                    "streamlit_app.py",
                    "--server.address=127.0.0.1",
                    f"--server.port={port}",
                    "--server.headless=true",
                    "--browser.gatherUsageStats=false",
                ],
                cwd=extracted,
                env=env,
                stdout=stream,
                stderr=stream,
            )
            try:
                health = None
                for _ in range(30):
                    try:
                        with urlopen(
                            f"http://127.0.0.1:{port}/_stcore/health", timeout=2
                        ) as response:
                            health = {"status": response.status, "body": response.read().decode()}
                        break
                    except OSError:
                        time.sleep(0.5)
                assert health and health["status"] == 200
            finally:
                server.terminate()
                server.wait(timeout=15)
        results.append(
            {
                "package": archive.name,
                "extraction_path_has_spaces_and_unicode": True,
                "check": check,
                "source_only_tests": subset,
                "http_health": health,
                "test_server_stopped": True,
                "native_mac": "NOT_TESTED",
            }
        )
    write(OUT / "package_smoke.json", results)
    print(json.dumps(results), flush=True)


if __name__ == "__main__":
    {"verify": verify_research, "package": package, "smoke": smoke}[sys.argv[1]]()
