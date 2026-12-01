"""Chronological event studies, dependence-aware diagnostics and frozen selection."""

from hashlib import sha256

import numpy as np
import pandas as pd

from macroswing.patterns.rules import ResearchConfig


def adjust_pvalues(values: list[float], method: str = "BY") -> np.ndarray:
    """BH or conservative Benjamini-Yekutieli correction; unavailable tests count as p=1."""
    p = np.asarray(values, dtype=float)
    if method not in {"BH", "BY"} or np.any(~np.isfinite(p)) or np.any((p < 0) | (p > 1)):
        raise ValueError("valid p-values and BH/BY method required")
    n = len(p)
    if not n:
        return p
    order = np.argsort(p, kind="stable")
    factor = np.sum(1 / np.arange(1, n + 1)) if method == "BY" else 1.0
    adjusted = np.minimum.accumulate((p[order] * n * factor / np.arange(1, n + 1))[::-1])[::-1]
    out = np.empty(n)
    out[order] = np.minimum(1.0, adjusted)
    return out


def partition_mask(
    index: pd.DatetimeIndex,
    outcome_date: pd.Series,
    bounds: list,
    horizon: int,
    purge: int,
    stage: str,
) -> pd.Series:
    start, end = map(pd.Timestamp, bounds)
    inside = (index >= start) & (index <= end)
    positions = np.flatnonzero(inside)
    allowed = pd.Series(inside, index=index) & outcome_date.between(start, end)
    if positions.size and stage != "test":
        # Fixed maximum-horizon embargo at each training partition's trailing boundary.
        allowed &= np.arange(len(index)) <= positions[-1] - max(purge, horizon)
    return allowed


def _distribution(values: np.ndarray) -> dict:
    if not len(values):
        return {
            "mean": None,
            "median": None,
            "std": None,
            "q05": None,
            "q25": None,
            "q75": None,
            "q95": None,
            "minimum": None,
            "maximum": None,
        }
    return {
        "mean": float(np.mean(values)),
        "median": float(np.median(values)),
        "std": float(np.std(values, ddof=1)) if len(values) > 1 else None,
        **{f"q{q:02}": float(np.percentile(values, q)) for q in (5, 25, 75, 95)},
        "minimum": float(np.min(values)),
        "maximum": float(np.max(values)),
    }


def summarize(
    outcomes: pd.DataFrame,
    selected: pd.Series,
    eligible: pd.Series,
    regimes: pd.Series,
    direction: int,
    horizon: int,
    config: ResearchConfig,
    key: str,
    *,
    success_relative: bool = False,
) -> dict:
    eligible = eligible & outcomes.relative_return.notna() & outcomes.forward_return.notna()
    selected = selected & eligible
    raw = outcomes.forward_return.to_numpy(float)
    relative = outcomes.relative_return.to_numpy(float)
    e, s = eligible.to_numpy(bool), selected.to_numpy(bool)
    values, rel = raw[s], relative[s]
    n = len(values)
    signed = (rel if success_relative else values) * direction
    success = int(np.sum(signed > 0))
    block_length = max(horizon + 1, config.minimum_block_sessions)
    # Blocks preserve adjacency/overlap. Resample complete chronological blocks, not events.
    first_last = np.flatnonzero(e)
    arrays = np.column_stack(
        (
            np.where(s, relative * direction, 0),
            s.astype(float),
            np.where(e, relative * direction, 0),
            e.astype(float),
        )
    )
    if len(first_last):
        arrays = arrays[first_last[0] : first_last[-1] + 1]
    else:
        arrays = arrays[:0]
    blocks = (
        np.array(
            [
                a.sum(axis=0)
                for a in np.array_split(arrays, np.arange(block_length, len(arrays), block_length))
            ]
        )
        if len(arrays)
        else np.empty((0, 4))
    )
    event_blocks = int(np.sum(blocks[:, 1] > 0))
    sufficient = n >= config.minimum_events and event_blocks >= config.minimum_blocks
    effect = float(direction * (np.mean(rel) - np.mean(relative[e]))) if n else None
    ci, pvalue = None, None
    if sufficient:
        seed = (config.seed + int(sha256(key.encode()).hexdigest()[:8], 16)) % (2**32)
        rng = np.random.default_rng(seed)
        weights = rng.multinomial(
            len(blocks), np.full(len(blocks), 1 / len(blocks)), config.bootstrap_repetitions
        )
        totals = weights @ blocks
        valid = (totals[:, 1] > 0) & (totals[:, 3] > 0)
        boot = totals[valid, 0] / totals[valid, 1] - totals[valid, 2] / totals[valid, 3]
        ci = list(map(float, np.quantile(boot, [0.025, 0.975])))
        pvalue = float((1 + np.sum(np.abs(boot - effect) >= abs(effect))) / (len(boot) + 1))
    positions = np.flatnonzero(s)
    nonoverlap, last = 0, -horizon - 1
    for position in positions:
        if position > last + horizon:
            nonoverlap += 1
            last = position

    def groups(labels):
        result = {}
        for label in sorted(set(labels[s])):
            mask = s & (labels == label)
            result[str(label)] = {
                "events": int(mask.sum()),
                "mean_return": float(np.mean(raw[mask])),
                "mean_relative_return": float(np.mean(relative[mask])),
            }
        return result

    return {
        "eligible_events": n,
        "unconditional_observations": int(e.sum()),
        "successes": success,
        "failures": n - success,
        "hit_rate": success / n if n else None,
        "false_positive_proxy": (n - success) / n if n else None,
        "false_positive_definition": "failed_signal_fraction; statistical FPR not identifiable",
        "success_basis": "direction_times_peer_relative_gt_zero"
        if success_relative
        else "direction_times_stock_return_gt_zero",
        "returns": _distribution(values),
        "relative_returns": _distribution(rel),
        "directional_strength": _distribution(signed),
        "unconditional_returns": _distribution(raw[e]),
        "unconditional_relative_returns": _distribution(relative[e]),
        "directional_relative_effect": effect,
        "effect_ci95": ci,
        "block_bootstrap_p_diagnostic": pvalue,
        "block_length": block_length,
        "event_blocks": event_blocks,
        "total_blocks": len(blocks),
        "nonoverlapping_events": nonoverlap,
        "sample_sufficient": sufficient,
        "warnings": ([] if sufficient else ["INSUFFICIENT_EVENTS_OR_TEMPORAL_BLOCKS"])
        + [
            "exploratory_recent_adjusted_snapshot",
            "current_universe_survivorship_bias",
            "block_bootstrap_approximation_not_stationarity_proof",
            "no_costs_or_execution_model",
        ],
        "by_regime": groups(regimes.to_numpy(str)),
        "by_year": groups(outcomes.index.year.to_numpy()),
    }


def corrected_stage(records: list[dict], stage: str) -> None:
    p = [
        r[stage]["block_bootstrap_p_diagnostic"]
        if r[stage]["block_bootstrap_p_diagnostic"] is not None
        else 1.0
        for r in records
    ]
    for method in ("BH", "BY"):
        for record, q in zip(records, adjust_pvalues(p, method), strict=True):
            record[stage][f"q_{method}"] = float(q)


def freeze_selection(records: list[dict], alpha: float) -> dict:
    """Reads discovery/validation only. Test data cannot affect eligibility or ranking."""

    def supported(s):
        return (
            s["sample_sufficient"] and s["directional_relative_effect"] > 0 and s["q_BY"] <= alpha
        )

    selection = {}
    for r in records:
        d, v = r["discovery"], r["validation"]
        if not d["sample_sufficient"] or not v["sample_sufficient"]:
            status = "INSUFFICIENT_SAMPLE"
        elif supported(d) and supported(v):
            status = "VALIDATION_SUPPORTED"
        elif d["directional_relative_effect"] > 0 and v["directional_relative_effect"] <= 0:
            status = "UNSTABLE_PATTERN"
        elif supported(d):
            status = "DISCOVERY_CANDIDATE"
        else:
            status = "REJECTED_PATTERN"
        selection[r["registry_id"]] = {
            "frozen_status": status,
            "selected_for_oos": status == "VALIDATION_SUPPORTED",
            "validation_effect": v["directional_relative_effect"],
            "validation_q_BY": v["q_BY"],
        }
    ordered = sorted(
        selection,
        key=lambda k: (
            not selection[k]["selected_for_oos"],
            selection[k]["validation_q_BY"],
            -(selection[k]["validation_effect"] or 0),
            k,
        ),
    )
    for rank, key in enumerate(ordered, 1):
        selection[key]["frozen_display_rank"] = rank
    return selection
