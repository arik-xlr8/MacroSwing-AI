"""Verify the source archive in an external directory and a newly created Windows venv."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/windows_final"
archive = OUT / "BIST_Intelligence_Source.zip"
external = Path(tempfile.mkdtemp(prefix="BIST Instructor Check Ç "))
assert not external.is_relative_to(ROOT)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    z.extractall(external)
target = external / "BIST_Intelligence"
assert not (target / ".venv").exists()
env = dict(os.environ)
for key in list(env):
    if key.lower() in {"http_proxy", "https_proxy", "all_proxy", "pythonpath", "virtual_env"}:
        env.pop(key)
env["MACROSWING_PROVIDER"] = "offline"
env["PYTHONUTF8"] = "1"
result = {
    "external_directory": str(target),
    "archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
    "fresh_venv": True,
    "outside_repository": True,
    "spaces_and_non_ascii_path": True,
    "commands": [],
}


def save():
    (OUT / "clean_windows.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def run(args, timeout=180):
    completed = subprocess.run(
        args,
        cwd=target,
        env=env,
        input="\n",
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    entry = {
        "command": [str(x).replace(str(target), ".") for x in args],
        "exit_code": completed.returncode,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
    }
    result["commands"].append(entry)
    save()
    print(
        json.dumps(
            {
                "command": entry["command"],
                "exit_code": entry["exit_code"],
                "tail": completed.stdout[-900:],
            },
            ensure_ascii=False,
        ),
        flush=True,
    )
    assert completed.returncode == 0, entry
    return completed


save()
run(["cmd.exe", "/c", "SETUP_WINDOWS.bat"], timeout=600)
python = target / ".venv/Scripts/python.exe"
assert python.exists() and python.resolve() != Path(sys.executable).resolve()
run([python, "-m", "pip", "check"])
run(["cmd.exe", "/c", "START_WINDOWS.bat", "--check"])
run(
    [
        python,
        "-m",
        "pytest",
        "-q",
        "tests/test_config.py",
        "tests/test_contracts.py",
        "tests/test_package.py",
        "tests/test_market.py",
        "tests/test_context.py",
        "tests/test_backtesting.py",
    ]
)
run(
    [
        python,
        "-m",
        "pytest",
        "-q",
        "tests/test_final_delivery.py::test_source_edition_launcher_does_not_claim_research_files",
        "tests/test_final_delivery.py::test_horizon_transparency",
    ]
)
run(
    [
        python,
        "-c",
        """
import json
from pathlib import Path
import macroswing
from streamlit.testing.v1 import AppTest
from macroswing.harness.application import ROOT
assert ROOT == Path.cwd()
assert Path(macroswing.__file__).resolve().is_relative_to(ROOT)
at = AppTest.from_file(str(ROOT / 'streamlit_app.py'), default_timeout=60).run()
assert not at.exception and not at.error
assert any('excluded' in w.value for w in at.warning)
case = json.loads((ROOT / 'reports/decision_case.json').read_text(encoding='utf-8'))
assert case['selection']['horizon'] == 60
assert case['review']['status'] == 'PENDING_REVIEW'
assert case['exact_replay_available'] is False
assert len(case['tool_calls']) == 17
print(json.dumps({'portable_import': True, 'AppTest': 'PASS_SOURCE_NOTICE', 'offline_report_and_case_read': True, 'full_research': 'UNAVAILABLE_WITHOUT_AUTHORIZED_CACHE', 'exact_original_replay': 'UNAVAILABLE_WITHOUT_AUTHORIZED_CACHE_AND_DATABASE'}))
""",
    ]
)
log = (OUT / "clean_server.txt").open("w", encoding="utf-8")
server = subprocess.Popen(
    ["cmd.exe", "/c", "START_WINDOWS.bat", "--headless", "--port", "8523"],
    cwd=target,
    env=env,
    stdout=log,
    stderr=subprocess.STDOUT,
    creationflags=subprocess.CREATE_NO_WINDOW,
)
try:
    for _ in range(60):
        if server.poll() is not None:
            raise RuntimeError("owned launcher exited before HTTP health check")
        try:
            with urlopen("http://127.0.0.1:8523/_stcore/health", timeout=2) as response:
                assert response.status == 200
                assert response.read() == b"ok"
                result["http_health"] = {"status": 200, "body": "ok", "port": 8523}
                break
        except OSError:
            time.sleep(1)
    else:
        raise RuntimeError("health endpoint did not start")
finally:
    stopped = subprocess.run(
        ["taskkill", "/PID", str(server.pid), "/T", "/F"], capture_output=True, text=True
    )
    server.wait(timeout=30)
    log.close()
    result["owned_test_server_stopped"] = server.poll() is not None
    save()
print(
    json.dumps(
        {
            "complete": True,
            "http": result.get("http_health"),
            "owned_server_stopped": result["owned_test_server_stopped"],
        }
    ),
    flush=True,
)
