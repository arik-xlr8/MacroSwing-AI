"""Official-source normalization and explicitly retrospective macro regimes."""

import io
import json
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from bs4 import BeautifulSoup

from macroswing.data_sources.context import source_bytes
from macroswing.evidence.context import Observation


def date_end(value, zone="Europe/Istanbul"):
    return (
        (pd.Timestamp(value).normalize() + pd.Timedelta(hours=23, minutes=59, seconds=59))
        .tz_localize(zone)
        .isoformat()
    )


def normalize_cached(root: Path, end="2026-11-23") -> pd.DataFrame:
    sources = json.loads((root / "sources.json").read_text())
    records = []

    def add(name, series, period, value, unit, frequency, assumed, basis, effective=None):
        if str(period)[:10] > end:
            return
        src = sources[name]
        obs = Observation(
            series_id=series,
            observation_period=str(period)[:10],
            value=value,
            unit=unit,
            frequency=frequency,
            source_url=src["url"],
            source_snapshot=src["sha256"],
            retrieved_at=src["retrieved_at"],
            effective_date=effective,
            assumed_available_at=assumed,
            availability_basis=basis,
            vintage="CURRENT_SNAPSHOT",
            quality_flags=["publication_unverified", "historical_vintage_unverified"],
        )
        records.append(obs.model_dump(mode="json"))

    raw = source_bytes(root, sources["ecb_fx.zip"])
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        table = pd.read_csv(archive.open(archive.namelist()[0]))
    table.columns = table.columns.str.strip()
    for row in table.to_dict("records"):
        day = str(row["Date"])
        if day < "2014-01-01" or day > end:
            continue
        for series, value, unit in [
            ("EURTRY", row["TRY"], "TRY/EUR"),
            ("USDTRY", row["TRY"] / row["USD"], "TRY/USD"),
        ]:
            if pd.notna(value) and value > 0:
                add(
                    "ecb_fx.zip",
                    series,
                    day,
                    value,
                    unit,
                    "business_daily",
                    date_end(day, "Europe/Berlin"),
                    "ECB_reference_date_end_assumption;USDTRY=TRY_per_EUR/USD_per_EUR",
                )
    soup = BeautifulSoup(source_bytes(root, sources["tcmb_cpi.html"]), "html.parser")
    for tr in soup.find("table").find_all("tr"):
        cells = [c.get_text(strip=True) for c in tr.find_all("td")]
        if len(cells) != 3 or not re.fullmatch(r"\d{2}-\d{4}", cells[0]):
            continue
        period = pd.to_datetime(cells[0], format="%m-%Y")
        period += pd.offsets.MonthEnd(0)
        if period.year < 2014:
            continue
        assumed = date_end(period + pd.offsets.MonthEnd(1))
        for series, text in zip(["TR_CPI_YOY", "TR_CPI_MOM"], cells[1:], strict=True):
            add(
                "tcmb_cpi.html",
                series,
                period.date(),
                float(text.replace(",", ".")),
                "percent",
                "monthly",
                assumed,
                "exploratory_next_month_end_lag_NOT_verified_release;TUIK_republished_by_TCMB",
            )
    soup = BeautifulSoup(source_bytes(root, sources["tcmb_policy.html"]), "html.parser")
    for tr in soup.find("table").find_all("tr"):
        cells = [c.get_text(strip=True) for c in tr.find_all("td")]
        if len(cells) == 3 and re.fullmatch(r"\d{2}\.\d{2}\.\d{4}", cells[0]):
            day = str(pd.to_datetime(cells[0], format="%d.%m.%Y").date())
            add(
                "tcmb_policy.html",
                "TCMB_POLICY",
                day,
                float(cells[2].replace(",", ".")),
                "percent_per_annum",
                "effective_change",
                date_end(day),
                "effective_date_end_assumption_NOT_announcement;one_week_repo_only",
                day,
            )
    for side in ("lower", "upper"):
        name = f"fred_fed_{side}.csv"
        table = pd.read_csv(io.BytesIO(source_bytes(root, sources[name])))
        for day, value in table.itertuples(index=False, name=None):
            value = pd.to_numeric(value, errors="coerce")
            if pd.notna(value):
                add(
                    name,
                    f"FED_{side.upper()}",
                    day,
                    value,
                    "percent_per_annum",
                    "daily",
                    date_end(day, "America/New_York"),
                    "daily_effective_level_end_assumption_NOT_announcement;Federal_Reserve_via_FRED",
                    day,
                )
    return (
        pd.DataFrame(records)
        .sort_values(["series_id", "observation_period"])
        .reset_index(drop=True)
    )


@dataclass(frozen=True)
class RegimeConfig:
    fx_sessions: int = 20
    fx_threshold: float = 0.02
    rate_days: int = 90
    high_inflation: float = 20.0
    inflation_trend_threshold: float = 0.1

    def __post_init__(self):
        if self.fx_sessions < 1 or self.rate_days < 1 or self.fx_threshold < 0:
            raise ValueError("invalid regime settings")


def classify_change(values, threshold, up, down):
    return np.select(
        [values.isna(), values > threshold, values < -threshold],
        ["UNKNOWN", up, down],
        default="STABLE",
    )


def regime_history(
    observations: pd.DataFrame, sessions, *, exploratory=False, config=RegimeConfig()
) -> pd.DataFrame:
    index = pd.DatetimeIndex(sessions).as_unit("ns")
    if observations.duplicated(["series_id", "observation_period"]).any():
        raise ValueError(
            "resolve revision vintages with asof_observations before regime computation"
        )
    if not index.is_monotonic_increasing or index.has_duplicates:
        raise ValueError("unique ordered sessions required")
    grid = pd.DataFrame(
        {
            "date": index,
            "cutoff": pd.to_datetime([date_end(d) for d in index], utc=True).as_unit("ns"),
        }
    )
    output = grid[["date"]].copy()
    for series in [
        "USDTRY",
        "EURTRY",
        "TCMB_POLICY",
        "FED_LOWER",
        "FED_UPPER",
        "TR_CPI_YOY",
        "TR_CPI_MOM",
    ]:
        rows = observations[observations.series_id.eq(series)].copy()
        rows["join_at"] = pd.to_datetime(rows.available_at, utc=True)
        if exploratory:
            rows["join_at"] = rows.join_at.fillna(
                pd.to_datetime(rows.assumed_available_at, utc=True)
            )
        else:
            rows = rows[rows.vintage.eq("VERIFIED_RELEASE") & rows.vintage_reference.notna()]
        rows["join_at"] = rows.join_at.astype("datetime64[ns, UTC]")
        # A known announcement of a future rate does not make that rate effective today.
        effective = pd.to_datetime(rows.effective_date, utc=True).astype("datetime64[ns, UTC]")
        rows["join_at"] = rows.join_at.mask(
            rows.join_at.notna() & effective.notna() & rows.join_at.lt(effective), effective
        )
        rows = rows.dropna(subset=["join_at"]).sort_values(["join_at", "observation_period"])
        # A revision of an older observation must never displace a newer observed period.
        rows = rows[rows.observation_period.eq(rows.observation_period.cummax())]
        if rows.empty:
            output[series] = np.nan
            output[f"{series}_source_snapshot"] = None
            output[f"{series}_join_at"] = None
            continue
        tolerance = (
            7
            if series in ("USDTRY", "EURTRY", "FED_LOWER", "FED_UPPER")
            else (62 if "CPI" in series else 1461)
        )
        matched = pd.merge_asof(
            grid,
            rows[["join_at", "value", "source_snapshot"]],
            left_on="cutoff",
            right_on="join_at",
            direction="backward",
            tolerance=pd.Timedelta(days=tolerance),
        )
        output[series] = matched.value
        output[f"{series}_source_snapshot"] = matched.source_snapshot
        output[f"{series}_join_at"] = matched.join_at.astype("str")
    for series in ("USDTRY", "EURTRY"):
        output[f"{series}_change"] = output[series].pct_change(config.fx_sessions, fill_method=None)
        output[f"{series}_regime"] = classify_change(
            output[f"{series}_change"], config.fx_threshold, "TRY_DEPRECIATION", "TRY_APPRECIATION"
        )
    for series, label in [("TCMB_POLICY", "domestic_policy"), ("FED_UPPER", "global_policy")]:
        lag = pd.merge_asof(
            pd.DataFrame({"date": index - pd.Timedelta(days=config.rate_days)}),
            output[["date", series]],
            on="date",
            direction="backward",
        )[series]
        output[f"{series}_change_pp"] = output[series] - lag
        output[label] = classify_change(output[f"{series}_change_pp"], 0, "TIGHTENING", "EASING")
    # Compare successive released monthly annual inflation readings, not daily differences.
    cpi = observations[observations.series_id.eq("TR_CPI_YOY")].sort_values("observation_period")
    trend_map = dict(zip(cpi.observation_period, cpi.value.diff(), strict=True))
    joins = pd.to_datetime(
        cpi.assumed_available_at if exploratory else cpi.available_at, utc=True
    ).astype("datetime64[ns, UTC]")
    trend = pd.DataFrame({"join_at": joins, "trend": cpi.observation_period.map(trend_map)})
    if not exploratory:
        trend = trend[cpi.vintage.eq("VERIFIED_RELEASE") & cpi.vintage_reference.notna()]
    trend = trend.dropna(subset="join_at").sort_values("join_at")
    output["inflation_change_pp"] = (
        pd.merge_asof(
            grid,
            trend,
            left_on="cutoff",
            right_on="join_at",
            direction="backward",
            tolerance=pd.Timedelta(days=62),
        ).trend
        if len(trend)
        else np.nan
    )
    output["inflation_trend"] = classify_change(
        output.inflation_change_pp, config.inflation_trend_threshold, "RISING", "FALLING"
    )
    output["inflation_level"] = np.where(
        output.TR_CPI_YOY.isna(),
        "UNKNOWN",
        np.where(output.TR_CPI_YOY >= config.high_inflation, "HIGH", "BELOW_THRESHOLD"),
    )
    output["research_mode"] = "EXPLORATORY_RETROSPECTIVE" if exploratory else "STRICT"
    output["historically_actionable"] = False  # market vintage remains unverified in this phase
    return output


def get_macro_context(
    date_range, *, observations, sessions, exploratory=False, config=RegimeConfig()
):
    result = regime_history(observations, sessions, exploratory=exploratory, config=config)
    return result[result.date.between(*pd.to_datetime(date_range))].reset_index(drop=True)
