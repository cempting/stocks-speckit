"""Load verified-industry range medians for the shared consolidation rule."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from itertools import groupby

import numpy as np
import pandas as pd

from market_data.catalog import CatalogSnapshot
from market_data.domain.catalog import Scope
from market_data.domain.consolidation import (
    CONSOLIDATION_WINDOW_LENGTHS,
    DETECTOR_VERSION,
    consolidation_window_start,
    industry_median_range_pct,
    window_range_pct,
)
from market_leadership.application.exchange_calendar import get_calendar

FetchHistory = Callable[..., dict[str, pd.DataFrame]]
_CACHE: dict[tuple[object, ...], dict[str, float | None]] = {}


@dataclass(frozen=True, slots=True)
class HistoricalMedianEvidence:
    medians: dict[str, float | None]
    valid_counts: dict[str, int]
    requested_count: int
    missing_symbols: tuple[str, ...]
    excluded_by_window: dict[str, tuple[tuple[str, str], ...]]
    cutoff: date
    industry_id: str
    source_id: str


def historical_window_range(
    frame: pd.DataFrame | None, *, cutoff: date, length: str, expected: set[date]
) -> tuple[float | None, str | None]:
    if frame is None or frame.empty:
        return None, "history unavailable"
    if not isinstance(frame.index, pd.DatetimeIndex):
        return None, "invalid history dates"
    start = consolidation_window_start(cutoff, length)
    observed = tuple(day for day in frame.index.date if start <= day <= cutoff)
    if expected and max(expected) not in observed:
        return None, "stale history"
    if expected and min(expected) not in observed:
        return None, "truncated history"
    if len(observed) != len(expected) or set(observed) != expected:
        return None, "missing sessions"
    if frame.attrs.get("adjusted_ohlc") is not True:
        return None, "adjusted prices unavailable"
    if not {"high", "low", "close"}.issubset(frame.columns):
        return None, "invalid price evidence"
    rows = frame.loc[
        (frame.index.date >= start) & (frame.index.date <= cutoff), ["high", "low", "close"]
    ].apply(pd.to_numeric, errors="coerce")
    if (
        not np.isfinite(rows.to_numpy(dtype=float)).all()
        or (rows <= 0).any().any()
        or (rows["high"] < rows["close"]).any()
        or (rows["low"] > rows["close"]).any()
    ):
        return None, "invalid price evidence"
    value = window_range_pct(frame, as_of=cutoff, length=length)
    if value is None:
        return None, "invalid price evidence"
    return value, None


def load_industry_range_medians(
    snapshot: CatalogSnapshot,
    *,
    scope: Scope,
    instrument_id: str,
    as_of: date,
    fetch_history: FetchHistory,
    membership_revision: str | None = None,
    force_refresh: bool = False,
) -> dict[str, float | None] | None:
    """Return one median per window for the verified industry, or None when it cannot be resolved.

    The fetch uses the existing daily-history cache. Results are reused for the same industry
    node, membership revision, cutoff, and detector version.
    """

    paths = snapshot.memberships_for_instrument(scope, instrument_id, as_of)
    if len(paths) != 1:
        return None
    industry_id = paths[0].membership.industry_id
    revision = membership_revision or snapshot.cohort_fingerprint(scope, industry_id, as_of)
    cache_key = (industry_id, revision, as_of.isoformat(), DETECTOR_VERSION)
    if not force_refresh and cache_key in _CACHE:
        return _CACHE[cache_key]
    symbols = snapshot.provider_symbols(scope, industry_id, as_of)
    if not symbols:
        return None
    start = consolidation_window_start(as_of, "1.5y")
    frames = fetch_history(symbols, start=start, end=as_of, force=force_refresh)
    medians: dict[str, float | None] = {}
    for length in CONSOLIDATION_WINDOW_LENGTHS:
        ranges: list[float] = []
        for symbol in symbols:
            frame = frames.get(symbol)
            if frame is None:
                continue
            measured = window_range_pct(frame, as_of=as_of, length=length)
            if measured is not None:
                ranges.append(measured)
        medians[length] = industry_median_range_pct(ranges)
    _CACHE[cache_key] = medians
    return medians


def clear_industry_range_cache() -> None:
    _CACHE.clear()


def historical_industry_medians(
    snapshot: CatalogSnapshot,
    *,
    scope: Scope,
    industry_id: str,
    source_id: str,
    cutoffs: tuple[date, ...],
    fetch_history: FetchHistory,
    force_refresh: bool = False,
) -> dict[date, HistoricalMedianEvidence]:
    """Calculate each historical median from the members effective at that cutoff."""
    if not industry_id.strip():
        raise ValueError("An exact industry is required")
    if not source_id.strip() or source_id != source_id.strip():
        raise ValueError("A canonical source is required")
    if len(set(cutoffs)) != len(cutoffs):
        raise ValueError("Historical cutoffs must be unique")
    cohorts = [
        (
            cutoff,
            snapshot.provider_symbols(scope, industry_id, cutoff),
            tuple(
                row
                for row in snapshot.members(scope, industry_id, cutoff)
                if row.provider_symbol_on(cutoff) is not None
            ),
        )
        for cutoff in sorted(cutoffs)
    ]
    frames_by_cutoff: dict[date, dict[str, pd.DataFrame]] = {}
    for (symbols, _), group in groupby(cohorts, key=lambda item: (item[1], item[2])):
        cohort_cutoffs = tuple(item[0] for item in group)
        if symbols:
            frames = fetch_history(
                symbols,
                start=consolidation_window_start(cohort_cutoffs[0], "1.5y"),
                end=cohort_cutoffs[-1],
                force=force_refresh,
            )
            for cutoff in cohort_cutoffs:
                frames_by_cutoff[cutoff] = frames

    results: dict[date, HistoricalMedianEvidence] = {}
    for cutoff, symbols, _ in cohorts:
        calendar = get_calendar("XNYS")
        expected = {
            length: set(
                calendar.sessions_in_range(consolidation_window_start(cutoff, length), cutoff).date
            )
            for length in CONSOLIDATION_WINDOW_LENGTHS
        }
        if not symbols:
            results[cutoff] = HistoricalMedianEvidence(
                dict.fromkeys(CONSOLIDATION_WINDOW_LENGTHS),
                dict.fromkeys(CONSOLIDATION_WINDOW_LENGTHS, 0),
                0,
                (),
                dict.fromkeys(CONSOLIDATION_WINDOW_LENGTHS, ()),
                cutoff,
                industry_id,
                source_id,
            )
            continue
        frames = frames_by_cutoff[cutoff]
        medians: dict[str, float | None] = {}
        valid_counts: dict[str, int] = {}
        excluded_by_window: dict[str, tuple[tuple[str, str], ...]] = {}
        for length in CONSOLIDATION_WINDOW_LENGTHS:
            ranges: list[float] = []
            excluded: list[tuple[str, str]] = []
            for symbol in symbols:
                frame = frames.get(symbol)
                if (
                    frame is not None
                    and not frame.empty
                    and frame.attrs.get("source_id") != source_id
                ):
                    value, reason = None, "history source mismatch"
                else:
                    value, reason = historical_window_range(
                        frame, cutoff=cutoff, length=length, expected=expected[length]
                    )
                if value is not None:
                    ranges.append(value)
                elif reason is not None:
                    excluded.append((symbol, reason))
            medians[length] = industry_median_range_pct(ranges)
            valid_counts[length] = len(ranges)
            excluded_by_window[length] = tuple(excluded)
        results[cutoff] = HistoricalMedianEvidence(
            medians,
            valid_counts,
            len(symbols),
            tuple(symbol for symbol in symbols if symbol not in frames or frames[symbol].empty),
            excluded_by_window,
            cutoff,
            industry_id,
            source_id,
        )
    return results
