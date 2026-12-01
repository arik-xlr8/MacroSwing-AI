"""Validate chronological research settings; no pattern or return calculation."""

from datetime import date
from pathlib import Path
from typing import Literal

import yaml
from pydantic import model_validator

from macroswing.core.contracts import Contract


class ResearchPartitions(Contract):
    version: str
    horizons: tuple[int, ...]
    shuffle: Literal[False]
    purge_sessions: int
    discovery: tuple[date, date]
    validation: tuple[date, date]
    test: tuple[date, date]
    label_policy: Literal["outcome_must_mature_within_same_partition"]
    feature_policy: Literal["trailing_only_fit_on_discovery"]

    @model_validator(mode="after")
    def chronological(self):
        if self.horizons != (1, 3, 5, 10, 20, 60, 120):
            raise ValueError("all authorized horizons are required in order")
        if self.purge_sessions < max(self.horizons):
            raise ValueError("purge must cover the longest outcome horizon")
        bounds = (*self.discovery, *self.validation, *self.test)
        if not all(a < b for a, b in zip(bounds, bounds[1:])):
            raise ValueError("partitions must be ordered and non-overlapping")
        return self


def load_partitions(path: Path) -> ResearchPartitions:
    return ResearchPartitions.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def label_fits_partition(event: date, outcome: date, bounds: tuple[date, date]) -> bool:
    return bounds[0] <= event < outcome <= bounds[1]
