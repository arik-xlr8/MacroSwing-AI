"""Bounded Yahoo acquisition. No alternate hosts, repair, or rate-limit retries."""

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import yfinance as yf

from macroswing.core.config import load_config

START = "2015-01-01"
END_EXCLUSIVE = "2026-11-24"
INDEX_SYMBOLS = (
    "XU100",
    "XBANK",
    "XHOLD",
    "XULAS",
    "XTCRT",
    "XKMYA",
    "XGIDA",
    "XILTM",
    "XMANA",
    "XELKT",
    "XTAST",
    "XSGRT",
    "XGMYO",
    "XTEKS",
    "XINSA",
    "XMADN",
    "XUTEK",
)


def acquire(destination: Path, config_dir: Path, *, pilot: bool = False) -> Path:
    """Create a new raw run; resume is deliberately offline via the importer."""
    config = load_config(config_dir)
    destination.mkdir(parents=True, exist_ok=False)
    yf.set_tz_cache_location(str(destination.parent.parent / "cache" / "yfinance"))
    yf.config.debug.hide_exceptions = False
    targets = [(s.ticker, s.yahoo_symbol, "stock") for s in config.universe.stocks]
    if pilot:
        targets = targets[:1]
    else:
        targets += [(s, s + ".IS", "index") for s in INDEX_SYMBOLS]
        # Assignment section 11 explicitly identifies these comparison peers.
        targets += [(s, s + ".IS", "external_peer") for s in ("GARAN", "ISCTR", "YKBNK")]
    manifest = {
        "provider": "yahoo_finance",
        "yfinance_version": yf.__version__,
        "start": START,
        "end_exclusive": END_EXCLUSIVE,
        "auto_adjust": False,
        "back_adjust": False,
        "repair": False,
        "source_kind": "genuine_live",
        "attempts": [],
        "terms_reference": "https://github.com/ranaroussi/yfinance#legal-stuff",
        "usage": "Personal educational research; no redistribution license asserted",
    }
    manifest_path = destination / "manifest.json"
    for ticker, symbol, kind in targets:
        attempt = {"ticker": ticker, "symbol": symbol, "kind": kind}
        try:
            instrument = yf.Ticker(symbol)
            frame = instrument.history(
                start=START,
                end=END_EXCLUSIVE,
                interval="1d",
                auto_adjust=False,
                back_adjust=False,
                repair=False,
                actions=True,
                keepna=True,
                timeout=15,
            )
            if frame.empty:
                raise ValueError("provider returned no observations")
            metadata = instrument.history_metadata
            attempt.update(
                {
                    "retrieved_at": datetime.now(timezone.utc).isoformat(),
                    "provider_metadata": {
                        k: metadata.get(k)
                        for k in (
                            "symbol",
                            "currency",
                            "exchangeName",
                            "exchangeTimezoneName",
                            "instrumentType",
                            "longName",
                            "firstTradeDate",
                        )
                    },
                    "source_reference": f"https://finance.yahoo.com/quote/{symbol}/history/",
                    "file": ticker + ".csv",
                    "raw_rows": len(frame),
                    "status": "acquired",
                }
            )
            frame.to_csv(destination / attempt["file"], mode="x")
            print(f"{ticker}: acquired {len(frame)} rows", flush=True)
        except Exception as exc:
            attempt.update(status="unavailable", error_type=type(exc).__name__, error=str(exc))
            print(f"{ticker}: {type(exc).__name__}: {exc}", flush=True)
        manifest["attempts"].append(attempt)
        manifest_path.write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
        if attempt.get("error_type") == "YFRateLimitError" or "429" in attempt.get("error", ""):
            break
        time.sleep(1.5)
    return manifest_path


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=Path("configs"))
    parser.add_argument("--pilot", action="store_true")
    args = parser.parse_args()
    print(acquire(args.output, args.config, pilot=args.pilot))
