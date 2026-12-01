"""Authorized transcript import and optional, local-only Whisper transcription."""

import hashlib
import json
from pathlib import Path
from typing import Literal

import pandas as pd
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator


class Segment(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    start_seconds: float = Field(ge=0)
    end_seconds: float = Field(gt=0)
    text: str = Field(min_length=1)
    topics: list[str] = Field(default_factory=list)
    claims: list[dict] = Field(default_factory=list)
    stance: str = "UNCLASSIFIED"
    uncertainty: str = "UNASSESSED"

    @model_validator(mode="after")
    def bounds(self):
        if self.end_seconds <= self.start_seconds:
            raise ValueError("invalid segment bounds")
        if any(c.get("verification_status") != "UNVERIFIED" for c in self.claims):
            raise ValueError("imported speech claims require independent tool verification")
        return self


class Transcript(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_id: str
    source_url: str = Field(pattern=r"^https://")
    speaker_or_channel: str = Field(min_length=1)
    published_at: AwareDatetime
    available_at: AwareDatetime
    retrieved_at: AwareDatetime
    method: Literal["IMPORTED_TRANSCRIPT", "LOCAL_WHISPER"]
    media_sha256: str | None = None
    model_sha256: str | None = None
    media_offset_seconds: float = Field(default=0, ge=0)
    segments: list[Segment]

    @model_validator(mode="after")
    def chronology(self):
        if not self.published_at <= self.available_at <= self.retrieved_at:
            raise ValueError("invalid speech chronology")
        previous = 0
        for segment in self.segments:
            if segment.start_seconds < previous:
                raise ValueError("overlapping or unsorted segments")
            previous = segment.end_seconds
        if self.method == "LOCAL_WHISPER" and not (self.media_sha256 and self.model_sha256):
            raise ValueError("local STT requires media and model hashes")
        return self


def approved(source_id, registry):
    entry = registry.get(source_id, {})
    if not (
        entry.get("instructor_approved") is True
        and entry.get("usage_authorized") is True
        and entry.get("approval_reference")
        and entry.get("source_url")
    ):
        raise ValueError("BLOCKED: instructor approval and lawful media authorization required")
    return entry


def import_transcript(path: Path, registry):
    raw = json.loads(path.read_text(encoding="utf-8"))
    if raw.get("method") != "IMPORTED_TRANSCRIPT":
        raise ValueError("transcript import cannot claim actual STT")
    transcript = Transcript.model_validate(raw)
    entry = approved(transcript.source_id, registry)
    if transcript.source_url != entry["source_url"]:
        raise ValueError("approved source URL mismatch")
    return transcript.model_dump(mode="json")


def transcribe_finance_video_segment(media: Path, model: Path, metadata: dict, registry):
    entry = approved(metadata["source_id"], registry)
    if metadata["source_url"] != entry["source_url"]:
        raise ValueError("approved source URL mismatch")
    if not media.is_file() or not model.is_file():
        raise ValueError("authorized pre-trimmed local media and local .pt model required")
    # Optional installation only; no implicit network/model downloads.
    import whisper

    engine = whisper.load_model(str(model.resolve()), device="cpu")
    result = engine.transcribe(str(media.resolve()), fp16=False, temperature=0)
    raw = {
        **metadata,
        "method": "LOCAL_WHISPER",
        "media_sha256": hashlib.sha256(media.read_bytes()).hexdigest(),
        "model_sha256": hashlib.sha256(model.read_bytes()).hexdigest(),
        "segments": [
            {"start_seconds": s["start"], "end_seconds": s["end"], "text": s["text"].strip()}
            for s in result["segments"]
            if s["text"].strip()
        ],
    }
    return Transcript.model_validate(raw).model_dump(mode="json")


def get_speech_features(source_id, *, transcripts, registry, decision_at):
    entry = approved(source_id, registry)
    cutoff = pd.Timestamp(decision_at)
    if cutoff.tzinfo is None:
        raise ValueError("aware decision required")
    found = [Transcript.model_validate(r) for r in transcripts if r["source_id"] == source_id]
    if any(r.source_url != entry["source_url"] for r in found):
        raise ValueError("approved source URL mismatch")
    return [r.model_dump(mode="json") for r in found if r.available_at <= cutoff]
