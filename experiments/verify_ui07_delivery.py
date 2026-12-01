"""Local relocation, secret-presence and actual launcher HTTP checks; no packaging."""

import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from urllib.request import urlopen

from macroswing.harness.application import ROOT
from macroswing.market.history import digest


def main():
    target = ROOT / "data/cache/ui07 relocation/BIST Intelligence Ç"
    if target.exists():
        raise ValueError("Use a new relocation target; existing files are preserved")
    target.mkdir(parents=True)
    paths = {
        "streamlit_app.py",
        "pyproject.toml",
        "README.md",
        "reports/phase02_coverage.json",
        "reports/agent06/verification.json",
        "reports/agent06/experiment_metrics_corrected.json",
    }
    for directory in ("src", "configs", ".streamlit"):
        paths.update(
            p.relative_to(ROOT).as_posix()
            for p in (ROOT / directory).rglob("*")
            if p.is_file() and "__pycache__" not in p.parts
        )
    directories = ["reports/mr03"]
    for phase in ("context04", "backtest05", "agent06"):
        pointer = f"reports/{phase}/latest.json"
        paths.add(pointer)
        directories.append(json.loads((ROOT / pointer).read_text())["path"])
    for directory in directories:
        paths.update(
            p.relative_to(ROOT).as_posix() for p in (ROOT / directory).rglob("*") if p.is_file()
        )
        manifest = ROOT / directory / "run_manifest.json"
        if manifest.exists():
            paths.update(
                json.loads(manifest.read_text()).get("identity", {}).get("input_hashes", {})
            )
    coverage = json.loads((ROOT / "reports/phase02_coverage.json").read_text())
    for row in coverage["instruments"]:
        if "snapshot" in row:
            paths.update(
                p.relative_to(ROOT).as_posix()
                for p in (ROOT / row["snapshot"]).iterdir()
                if p.is_file()
            )
    started = time.monotonic()
    for name in sorted(paths):
        dest = target / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, dest)
    database = target / "data/memory/analyses.sqlite3"
    database.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(ROOT / "data/memory/analyses.sqlite3") as source:
        with sqlite3.connect(database) as destination:
            source.backup(destination)
    script = """
import json
from pathlib import Path
from streamlit.testing.v1 import AppTest
from macroswing.harness.application import ROOT
from macroswing.presentation.services import Repository,application,run_query
from macroswing.mcp_server.catalog import ResearchTools
assert ROOT == Path.cwd()
repo=Repository(ROOT)
assert repo.summaries()['patterns']['events'] > 0
assert len(repo.stock_comparison('ASELS','2024-01-01','2026-11-23')[0]) > 0
ResearchTools(ROOT)
case=repo.recorded_demo(2)
app=application(ROOT,'offline')
assert app.replay(case['analysis_id'])['case']['analysis_id'] == case['analysis_id']
at=AppTest.from_file(str(ROOT/'streamlit_app.py'),default_timeout=60).run()
assert not at.exception and not at.error
case=run_query(app,'Analyze ASELS historical patterns','ASELS',5)
assert case['state']=='HUMAN_REVIEW' and len(case['tool_calls'])==17
assert app.replay(case['analysis_id'])['case']==case
print(json.dumps({'relocated_import':True,'dashboard':True,'market_read':True,'research_hashes':True,'sqlite_replay':True,'new_offline_mcp_analysis':True,'new_case':case['analysis_id']}))
"""
    env = dict(os.environ)
    env.update(
        PYTHONPATH=str(target / "src"),
        MACROSWING_PROVIDER="offline",
        BIST_ROOT=str(target),
        MACROSWING_MEMORY_PATH=str(database),
        PYTHONIOENCODING="utf-8",
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=target,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
    )
    relocation = {
        "status": "PASS" if result.returncode == 0 else "FAIL",
        "target": target.relative_to(ROOT).as_posix(),
        "copied_files": len(paths),
        "elapsed_seconds": time.monotonic() - started,
        "exit_code": result.returncode,
        "stdout": result.stdout,
        "stderr": result.stderr,
        "native_mac": "NOT_TESTED",
        "copied_virtual_environment": False,
    }
    # Scan for actual configured secrets without printing their values.
    from dotenv import dotenv_values

    secrets = [
        v
        for k, v in dotenv_values(ROOT / ".env").items()
        if v and any(s in k.upper() for s in ("KEY", "TOKEN", "PASSWORD", "SECRET")) and len(v) >= 8
    ]
    candidates = [
        p
        for base in ("src", "reports", "docs", "tests", "configs")
        for p in (ROOT / base).rglob("*")
        if p.is_file() and p.suffix in (".py", ".json", ".md", ".yaml", ".csv", ".txt")
    ]
    exposures, patterns = [], []
    token_pattern = re.compile(
        r"(?:sk-(?:proj-)?[A-Za-z0-9_-]{25,}|ghp_[A-Za-z0-9]{30,}|AKIA[A-Z0-9]{16})"
    )
    for path in candidates:
        content = path.read_text(encoding="utf-8", errors="replace")
        if any(secret in content for secret in secrets):
            exposures.append(path.relative_to(ROOT).as_posix())
        if token_pattern.search(content):
            patterns.append(path.relative_to(ROOT).as_posix())
    history = subprocess.run(
        ["git", "log", "--all", "-p", "--", ".env", ".env.example", "src", "configs"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    ignored = subprocess.run(
        ["git", "check-ignore", ".env"], cwd=ROOT, capture_output=True, text=True
    )
    tracked = subprocess.run(["git", "ls-files", ".env"], cwd=ROOT, capture_output=True, text=True)
    audit = {
        "env_ignored": ignored.returncode == 0,
        "env_tracked": bool(tracked.stdout.strip()),
        "configured_secret_count": len(secrets),
        "actual_secret_exposure_paths": exposures,
        "common_token_pattern_paths": patterns,
        "git_history_common_token_match": bool(token_pattern.search(history.stdout)),
        "git_history_actual_secret_match": any(s in history.stdout for s in secrets),
        "scanned_text_files": len(candidates),
        "scope_limit": "Finite local pattern/value audit; not a universal guarantee. No secret contents are included.",
        "environment_example_sha256": digest((ROOT / ".env.example").read_bytes()),
    }
    with urlopen("http://127.0.0.1:8501/_stcore/health", timeout=10) as response:
        http = {
            "status": response.status,
            "body": response.read().decode(),
            "launcher": "START_WINDOWS.bat --headless",
            "browser_visual": "UNAVAILABLE_NO_BROWSER_OR_NATIVE_PIPE",
        }
    out = ROOT / "reports/ui07"
    for name, data in [
        ("relocation.json", relocation),
        ("secrets_audit.json", audit),
        ("startup.json", http),
    ]:
        (out / name).write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(json.dumps({"relocation": relocation, "audit": audit, "http": http}), flush=True)
    if result.returncode:
        raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
