"""Source-backed news metadata; factual statements are distinct from opinions."""

import json
import re
from pathlib import Path
from typing import Literal

import pandas as pd
from bs4 import BeautifulSoup
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from macroswing.data_sources.context import source_bytes


class NewsEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    headline: str
    source_url: str = Field(pattern=r"^https://")
    publisher: str
    published_at: AwareDatetime
    available_at: AwareDatetime
    retrieved_at: AwareDatetime
    source_snapshot: str = Field(min_length=64, max_length=64)
    ticker: str | None = None
    sector: str | None = None
    macro_topic: str | None = None
    category: Literal[
        "earnings",
        "interest_rates",
        "inflation",
        "regulation",
        "fx_changes",
        "contract_awards",
        "commodity_shocks",
        "geopolitical_risk",
    ]
    kind: Literal["fact", "claim", "opinion"]
    verification_status: Literal["SOURCE_VERIFIED", "UNVERIFIED"]
    verification_reference: str | None = None
    stance: str | None = None
    numerical_claims: list[dict] = Field(default_factory=list)
    historical_vintage: str = "ARCHIVE_REVISION_UNVERIFIED"

    @model_validator(mode="after")
    def dates(self):
        if not self.published_at <= self.available_at <= self.retrieved_at:
            raise ValueError("invalid news chronology")
        if self.verification_status == "SOURCE_VERIFIED" and not self.verification_reference:
            raise ValueError("verification requires source evidence")
        return self


def extract_cached_news(root: Path) -> list[dict]:
    sources = json.loads((root / "sources.json").read_text())
    records = []
    for name, source in sorted(sources.items()):
        if not re.fullmatch(r"fed_\d{8}\.html", name) or source["status"] != "ACQUIRED":
            continue
        soup = BeautifulSoup(source_bytes(root, source), "html.parser")
        published = soup.select_one(".article__time")
        headline = soup.select_one(".title") or soup.find("h3")
        text = soup.get_text(" ", strip=True)
        clock = re.search(r"For release at (\d{1,2}):(\d{2}) p\.m\. (EST|EDT)", text)
        if not published or not clock:
            raise ValueError(f"unrecognized Federal Reserve publication metadata: {name}")
        hour, minute, zone = clock.groups()
        day = pd.to_datetime(published.get_text(strip=True))
        stamp = day.tz_localize("America/New_York") + pd.Timedelta(
            hours=int(hour) % 12 + 12, minutes=int(minute)
        )
        if stamp.tzname() != zone:
            raise ValueError("publication timezone mismatch")
        event = NewsEvent(
            id=source["sha256"],
            headline=headline.get_text(" ", strip=True),
            source_url=source["url"],
            publisher="Federal Reserve Board",
            published_at=stamp,
            available_at=stamp,
            retrieved_at=source["retrieved_at"],
            source_snapshot=source["sha256"],
            macro_topic="Federal funds target range",
            category="interest_rates",
            kind="fact",
            verification_status="SOURCE_VERIFIED",
            verification_reference=f"{source['sha256']}:article__time/title",
            numerical_claims=[],
        )
        records.append(event.model_dump(mode="json"))
    return records


def get_news_events(ticker_or_topic, date_range, *, records, decision_at):
    cutoff = pd.Timestamp(decision_at)
    start, end = map(pd.Timestamp, date_range)
    if any(t.tzinfo is None for t in (cutoff, start, end)) or start > end:
        raise ValueError("ordered aware timestamps required")
    result, seen = [], set()
    for raw in records:
        record = NewsEvent.model_validate(raw)
        if record.id in seen:
            raise ValueError("duplicate news identity")
        seen.add(record.id)
        matches = ticker_or_topic is None or ticker_or_topic in (record.ticker, record.macro_topic)
        if matches and start <= record.published_at <= end and record.available_at <= cutoff:
            result.append(record.model_dump(mode="json"))
    return sorted(result, key=lambda r: (r["published_at"], r["id"]))
