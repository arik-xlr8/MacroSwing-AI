"""Temporal context contracts. Observation, release, retrieval and vintage stay distinct."""

from datetime import datetime
from pathlib import Path
from typing import Literal

import pandas as pd
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from macroswing.market.history import canonical, digest


class Observation(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    series_id: str = Field(min_length=1)
    observation_period: str
    value: float
    unit: str
    frequency: str
    source_url: str = Field(pattern=r"^https://")
    source_snapshot: str = Field(min_length=64, max_length=64)
    retrieved_at: AwareDatetime
    published_at: AwareDatetime | None = None
    available_at: AwareDatetime | None = None
    effective_date: str | None = None
    assumed_available_at: AwareDatetime | None = None
    availability_basis: str
    vintage: Literal["CURRENT_SNAPSHOT", "VERIFIED_RELEASE", "UNKNOWN"]
    vintage_reference: str | None = None
    quality_flags: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def times(self):
        if self.available_at and not self.published_at:
            raise ValueError("actual availability requires a publication bound")
        if self.available_at and self.available_at < self.published_at:
            raise ValueError("availability precedes publication")
        for stamp in (self.published_at, self.available_at):
            if stamp and stamp > self.retrieved_at:
                raise ValueError("information timestamp exceeds retrieval")
        if self.vintage == "VERIFIED_RELEASE" and not self.vintage_reference:
            raise ValueError("verified vintage requires evidence")
        return self

    @property
    def strict_eligible(self):
        return bool(self.available_at and self.vintage == "VERIFIED_RELEASE")


def import_observations(path: Path) -> pd.DataFrame:
    if path.suffix == ".csv":
        frame = pd.read_csv(path).astype(object).where(lambda x: x.notna(), None)
    elif path.suffix == ".parquet":
        frame = pd.read_parquet(path).astype(object).where(lambda x: x.notna(), None)
    else:
        raise ValueError("CSV or Parquet required")
    records = []
    for row in frame.to_dict("records"):
        if isinstance(row.get("quality_flags"), str):
            import json

            row["quality_flags"] = json.loads(row["quality_flags"])
        obs = Observation.model_validate(row)
        records.append(obs.model_dump(mode="json"))
    result = pd.DataFrame(records)
    if result.duplicated(["series_id", "observation_period", "retrieved_at"]).any():
        raise ValueError("duplicate observation vintage")
    return result


def asof_observations(
    frame: pd.DataFrame, decision_at: str | datetime, *, exploratory: bool = False
) -> pd.DataFrame:
    decision = pd.Timestamp(decision_at)
    if decision.tzinfo is None:
        raise ValueError("aware decision time required")
    rows = []
    for record in frame.to_dict("records"):
        obs = Observation.model_validate(record)
        stamp = obs.available_at
        if not exploratory and not obs.strict_eligible:
            continue
        if exploratory and stamp is None:
            stamp = obs.assumed_available_at
        if stamp is not None and stamp <= decision:
            rows.append({**obs.model_dump(mode="json"), "join_at": stamp.isoformat()})
    if not rows:
        return pd.DataFrame(columns=[*frame.columns, "join_at"])
    result = pd.DataFrame(rows)
    result["_time"] = pd.to_datetime(result.join_at, utc=True)
    # Revision selection occurs only after availability filtering.
    return (
        result.sort_values("_time")
        .drop_duplicates(["series_id", "observation_period"], keep="last")
        .drop(columns="_time")
    )


def verify_numeric_claim(claimed_value, *, tool_output: dict, field: str, tolerance=1e-9):
    """Bind a scalar claim to a concrete deterministic output; no LLM arithmetic accepted."""
    import math

    actual = tool_output.get(field)
    values = (actual, claimed_value, tolerance)
    if (
        any(not isinstance(v, (int, float)) or not math.isfinite(v) for v in values)
        or tolerance < 0
    ):
        return {"verification_status": "UNVERIFIED", "reason": "missing_or_nonfinite_tool_value"}
    return {
        "verification_status": "VERIFIED"
        if abs(claimed_value - actual) <= tolerance
        else "REJECTED",
        "field": field,
        "actual": actual,
        "claimed": claimed_value,
        "tool_output_hash": digest(canonical(tool_output)),
    }


def evidence_bundle(
    observed: list[dict],
    requested_ids: list[str],
    decision_at: str,
    inherited_blocks: list[str] | None = None,
) -> dict:
    cutoff = pd.Timestamp(decision_at)
    if cutoff.tzinfo is None:
        raise ValueError("aware decision time required")
    blocks = list(inherited_blocks or [])
    identifiers = [r["id"] for r in observed]
    if len(identifiers) != len(set(identifiers)):
        raise ValueError("duplicate evidence ids")
    committed = []
    for identifier in requested_ids:
        matches = [r for r in observed if r["id"] == identifier]
        if not matches:
            blocks.append(f"missing_evidence:{identifier}")
            continue
        r = matches[0]
        available = pd.Timestamp(r["available_at"]) if r.get("available_at") else None
        eligible = (
            r.get("verified") is True
            and r.get("strict_eligible") is True
            and r.get("tool_output_hash")
            and r.get("source_snapshot")
            and available is not None
            and available.tzinfo is not None
            and available <= cutoff
            and r.get("kind") == "fact"
        )
        if not eligible:
            blocks.append(f"uncommittable:{identifier}")
        else:
            committed.append(r)
    return {
        "observed_context": observed,
        "committed_evidence": [] if blocks else committed,
        "blocks": sorted(set(blocks)),
        "gate": "HARD_BLOCK" if blocks else "PASS_WITH_WARNINGS",
        "human_review": "PENDING",
        "full_harness_implemented": False,
    }
