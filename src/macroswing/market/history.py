"""Deterministic normalization and immutable, explicit-subset price storage."""

import hashlib
import io
import json
from datetime import date, datetime, time, timezone
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from pydantic import AwareDatetime, model_validator

from macroswing.core.contracts import Contract, Text, Ticker

SCHEMA_VERSION = "market-history-v2"
PRICE_FIELDS = ["open", "high", "low", "close", "adjusted_close", "volume"]
ALIASES = {"date": "trading_date", "adj_close": "adjusted_close", "stock_splits": "splits"}


class Provenance(Contract):
    ticker: Ticker
    provider_symbol: Text
    kind: Literal["stock", "index", "external_peer"]
    provider: Text
    source_reference: Text
    retrieved_at: AwareDatetime
    currency: Literal["TRY"]
    adjustment_method: Text
    license_reference: Text
    source_kind: Literal["genuine_live", "genuine_import", "synthetic_test"]
    mapping_reference: Text

    @model_validator(mode="after")
    def no_future_retrieval(self):
        if self.retrieved_at > datetime.now(timezone.utc):
            raise ValueError("retrieval timestamp is in the future")
        return self


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical(value) -> bytes:
    return json.dumps(value, sort_keys=True, ensure_ascii=True, indent=2, allow_nan=False).encode()


def normalize(
    frame: pd.DataFrame, meta: Provenance, holidays: set[date], start: date, end: date
) -> tuple[pd.DataFrame, dict]:
    """Reject ambiguous identity/duplicates; quarantine bad bars without filling data."""
    if start > end:
        raise ValueError("start must precede end")
    frame = frame.copy()
    frame.columns = [
        ALIASES.get(
            str(c).strip().lower().replace(" ", "_"), str(c).strip().lower().replace(" ", "_")
        )
        for c in frame.columns
    ]
    if frame.columns.duplicated().any():
        raise ValueError("duplicate column names")
    if "trading_date" not in frame or not {"open", "high", "low", "close"} <= set(frame):
        raise ValueError("trading_date and OHLC columns are required")
    if "ticker" in frame and not frame.ticker.eq(meta.ticker).all():
        raise ValueError("wrong ticker in source rows")
    if "currency" in frame and not frame.currency.eq(meta.currency).all():
        raise ValueError("wrong currency in source rows")
    # Preserve exchange-local dates (UTC conversion would shift Istanbul midnight back a day).
    dates = frame.trading_date.map(lambda x: pd.Timestamp(x).date())
    if dates.isna().any() or dates.duplicated().any():
        raise ValueError("missing or duplicate observation date")
    frame["trading_date"] = dates
    frame = frame.sort_values("trading_date").reset_index(drop=True)
    missing_columns = [c for c in PRICE_FIELDS if c not in frame]
    for col in PRICE_FIELDS + ["dividends", "splits"]:
        if col not in frame:
            frame[col] = np.nan
        frame[col] = pd.to_numeric(frame[col], errors="raise")
        if np.isinf(frame[col]).any():
            raise ValueError(f"nonfinite values: {col}")
    reason = pd.Series("", index=frame.index, dtype="str")

    def reject(mask, label):
        nonlocal reason
        reason = reason.mask(mask, reason + label + ";")

    reject(frame.trading_date.map(lambda d: d < start or d > end), "outside_window")
    reject(
        frame.trading_date.map(lambda d: d >= meta.retrieved_at.date()),
        "not_completed_at_retrieval",
    )
    reject(frame.trading_date.map(lambda d: d.weekday() > 4 or d in holidays), "closed_session")
    ohlc = frame[["open", "high", "low", "close"]]
    reject(ohlc.isna().any(axis=1), "missing_ohlc")
    reject((ohlc <= 0).any(axis=1), "nonpositive_price")
    reject(
        (frame.high + 1e-7 < ohlc.max(axis=1)) | (frame.low - 1e-7 > ohlc.min(axis=1)),
        "invalid_ohlc",
    )
    reject(frame.volume < 0, "negative_volume")
    reject(frame.adjusted_close <= 0, "nonpositive_adjusted_close")
    reject((frame.splits < 0) | (frame.dividends < 0), "invalid_action")
    if meta.kind != "index":
        reject(frame.volume.eq(0), "zero_volume_no_confirmed_trade")
    # Index zero-volume placeholders are not independently verified trade volume.
    index_zero_volume = int(frame.volume.eq(0).sum()) if meta.kind == "index" else 0
    if meta.kind == "index":
        frame.loc[frame.volume.eq(0), "volume"] = np.nan
    quarantined = [
        {"date": str(frame.loc[i, "trading_date"]), "reasons": r.strip(";").split(";")}
        for i, r in reason.items()
        if r
    ]
    out = frame.loc[reason.eq(""), ["trading_date"] + PRICE_FIELDS + ["dividends", "splits"]].copy()
    out["ticker"] = meta.ticker
    out["currency"] = meta.currency
    out["source"] = meta.provider
    out["retrieved_at"] = meta.retrieved_at.isoformat()
    # Actual publication time and historical vintage are unknown, never backdated.
    out["published_at"] = None
    out["available_at"] = meta.retrieved_at.isoformat()
    out["historical_vintage_reference"] = None
    out["adjustment_method"] = meta.adjustment_method
    out["observed_at"] = out.trading_date.map(
        lambda d: datetime.combine(d, time(23, 59, 59), ZoneInfo("Europe/Istanbul")).isoformat()
    )
    # This is a conservative end-of-date bound, not an asserted historical exchange close.
    out["observation_time_basis"] = "local_date_end_bound_not_actual_close"
    extremes = out.close.pct_change(fill_method=None).abs().gt(0.40) | (
        out.adjusted_close.pct_change(fill_method=None).abs().gt(0.40)
    )
    out["quality_status"] = np.where(extremes, "INVESTIGATE", "PASS_WITH_WARNINGS")
    warnings = [
        "historical_vintage_unverified",
        "current_universe_survivorship_bias",
        "corporate_actions_not_independently_verified",
    ]
    if missing_columns:
        warnings.append("missing_source_fields")
    if len(out) < 504:
        warnings.append("less_than_two_years_of_sessions")
    if len(out) and (end - out.trading_date.max()).days > 7:
        warnings.append("stale_relative_to_study_end")
    if len(out) and (out.trading_date.min() - start).days > 7:
        warnings.append("starts_after_requested_window")
    if extremes.any():
        warnings.append("extreme_close_change_requires_review")
    if quarantined:
        warnings.append("quarantined_source_rows")
    status = (
        "UNAVAILABLE" if out.empty else ("INVESTIGATE" if extremes.any() else "PASS_WITH_WARNINGS")
    )
    quality = {
        "status": status,
        "raw_rows": len(frame),
        "observations": len(out),
        "first_date": str(out.trading_date.min()) if len(out) else None,
        "last_date": str(out.trading_date.max()) if len(out) else None,
        "missing_columns": missing_columns,
        "missing_values": {c: int(out[c].isna().sum()) for c in PRICE_FIELDS},
        "index_zero_volume_marked_unknown": index_zero_volume,
        "quarantined_rows": quarantined,
        "warnings": warnings,
        "extreme_move_dates": [str(d) for d in out.loc[extremes, "trading_date"]],
        "dividend_events": int(out.dividends.fillna(0).ne(0).sum()),
        "split_events": int(out.splits.fillna(0).ne(0).sum()),
        "point_in_time_eligible_before_retrieval": False,
    }
    out["trading_date"] = out.trading_date.map(str)
    return out.reset_index(drop=True), quality


def ingest(
    source: Path,
    meta: Provenance,
    root: Path,
    holidays: set[date],
    start: date,
    end: date,
    *,
    allow_synthetic: bool = False,
) -> dict:
    if meta.source_kind == "synthetic_test" and not allow_synthetic:
        raise ValueError("synthetic fixtures are prohibited in research storage")
    raw = source.read_bytes()
    if source.suffix.lower() == ".parquet":
        frame = pd.read_parquet(io.BytesIO(raw))
    elif source.suffix.lower() == ".csv":
        frame = pd.read_csv(io.BytesIO(raw))
    else:
        raise ValueError("only CSV and Parquet are accepted")
    normalized, quality = normalize(frame, meta, holidays, start, end)
    identity = {
        "schema": SCHEMA_VERSION,
        "provenance": meta.model_dump(mode="json"),
        "raw_sha256": digest(raw),
        "start": str(start),
        "end": str(end),
        "closed_dates": sorted(map(str, holidays)),
    }
    csv_bytes = normalized.to_csv(index=False, lineterminator="\n").encode()
    parquet_buffer = io.BytesIO()
    normalized.to_parquet(parquet_buffer, index=False)
    files = {
        "source" + source.suffix.lower(): raw,
        "history.csv": csv_bytes,
        "history.parquet": parquet_buffer.getvalue(),
    }
    identity.update(
        quality=quality, files={name: digest(content) for name, content in files.items()}
    )
    version = digest(canonical(identity))
    folder = root / meta.ticker / version
    manifest = {**identity, "version": version}
    if folder.exists():
        existing = verify_snapshot(folder)
        if existing != manifest:
            raise ValueError("immutable version differs; use a new schema version")
        return existing
    folder.mkdir(parents=True)
    for name, content in files.items():
        with (folder / name).open("xb") as stream:
            stream.write(content)
    with (folder / "manifest.json").open("xb") as stream:
        stream.write(canonical(manifest))
    return manifest


def verify_snapshot(folder: Path) -> dict:
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    identity = {
        k: manifest[k]
        for k in (
            "schema",
            "provenance",
            "raw_sha256",
            "start",
            "end",
            "closed_dates",
            "quality",
            "files",
        )
    }
    if digest(canonical(identity)) != manifest["version"] or folder.name != manifest["version"]:
        raise ValueError("snapshot identity checksum mismatch")
    for name, expected in manifest["files"].items():
        if Path(name).name != name or digest((folder / name).read_bytes()) != expected:
            raise ValueError("snapshot file checksum mismatch")
    return manifest


def get_stock_history(
    ticker: str,
    start: str,
    end: str,
    *,
    snapshot: Path,
    decision_at: datetime | None = None,
    allow_investigate: bool = False,
) -> dict:
    """Future MCP-compatible service: OHLCV + metadata, explicit pinned snapshot."""
    if start > end:
        raise ValueError("invalid date range")
    start, end = str(date.fromisoformat(start)), str(date.fromisoformat(end))
    meta = verify_snapshot(snapshot)
    if meta["provenance"]["ticker"] != ticker:
        raise ValueError("snapshot ticker mismatch")
    if meta["quality"]["status"] == "UNAVAILABLE":
        raise ValueError("no valid bars")
    if meta["quality"]["status"] == "INVESTIGATE" and not allow_investigate:
        raise ValueError("price discontinuity requires review")
    if decision_at is not None:
        if decision_at.tzinfo is None:
            raise ValueError("decision timestamp must have timezone")
        if decision_at < datetime.fromisoformat(meta["provenance"]["retrieved_at"]):
            raise ValueError("historical vintage is unverified; snapshot unavailable at decision")
        if date.fromisoformat(end) >= decision_at.date():
            raise ValueError("requested prices are not completed before decision")
    frame = pd.read_parquet(snapshot / "history.parquet")
    frame = frame[frame.trading_date.between(start, end)]
    return {"data": frame, "metadata": meta}


def get_index_history(index: str, start: str, end: str, *, snapshot: Path, **kwargs) -> dict:
    result = get_stock_history(index, start, end, snapshot=snapshot, **kwargs)
    if result["metadata"]["provenance"]["kind"] != "index":
        raise ValueError("not an index snapshot")
    return result


def align_to_sessions(history: pd.DataFrame, sessions: list[str]) -> pd.DataFrame:
    """Expose gaps on an explicit calendar; never forward-fill absent market observations."""
    parsed = [date.fromisoformat(d) for d in sessions]
    if parsed != sorted(set(parsed)):
        raise ValueError("sessions must be unique and chronological")
    if history.trading_date.duplicated().any():
        raise ValueError("duplicate history dates")
    aligned = history.set_index("trading_date").reindex(sessions)
    aligned["missing_observation"] = ~aligned.index.isin(history.trading_date)
    return aligned.rename_axis("trading_date").reset_index()
