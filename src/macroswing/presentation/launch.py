"""Portable localhost launcher; never installs packages or acquires financial data."""

import argparse
import importlib
import os
import subprocess
import sys
from pathlib import Path

from macroswing.harness.application import ROOT


def preflight(root):
    if sys.version_info[:2] != (3, 12):
        raise RuntimeError("Use a native Python 3.12 environment; run the platform SETUP launcher.")
    for name in ("streamlit", "plotly", "pyarrow", "mcp"):
        importlib.import_module(name)
    if (root / "SOURCE_EDITION.txt").exists() and not (root / "data/processed/market").exists():
        print(
            "Academic source edition: data access instructions only; full research requires authorized cache."
        )
        return
    for name in (
        "streamlit_app.py",
        "configs/universe.yaml",
        "reports/mr03/summary.json",
        "reports/context04/latest.json",
        "reports/backtest05/latest.json",
        "reports/agent06/latest.json",
        "data/processed/market",
    ):
        if not (root / name).exists():
            raise RuntimeError(
                "Missing local research/application file: "
                + name
                + ". See docs/ui_setup.md for lawful offline transfer."
            )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--port", type=int, default=int(os.environ.get("BIST_PORT", "8501")))
    args = parser.parse_args()
    root = Path(os.environ.get("BIST_ROOT", str(ROOT))).resolve()
    try:
        preflight(root)
        if not 1024 <= args.port <= 65535:
            raise ValueError("BIST_PORT must be between 1024 and 65535")
        print(
            "BIST Intelligence: environment and edition-specific startup checks passed.", flush=True
        )
        if args.check:
            return
        print(f"Open http://127.0.0.1:{args.port} · Ctrl+C stops the application.", flush=True)
        subprocess.run(
            [
                sys.executable,
                "-m",
                "streamlit",
                "run",
                str(root / "streamlit_app.py"),
                "--server.address=127.0.0.1",
                f"--server.port={args.port}",
                "--server.headless=" + str(args.headless).lower(),
                "--browser.gatherUsageStats=false",
            ],
            cwd=root,
            check=True,
        )
    except (ImportError, RuntimeError, ValueError, subprocess.CalledProcessError) as exc:
        print(
            f"Startup failed: {exc}\nRun SETUP_WINDOWS.bat or SETUP_MAC.command, then retry.",
            file=sys.stderr,
        )
        raise SystemExit(1) from exc
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
