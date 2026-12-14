"""Load verified-industry range medians for the shared consolidation rule."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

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

FetchHistory = Callable[..., dict[str, pd.DataFrame]]
_CACHE: dict[tuple[object, ...], dict[str, float | None]] = {}


@dataclass(frozen=True, slots=True)
class HistoricalMedianEvidence:
    medians: dict[str, float | None]
    valid_counts: dict[str, int]
    requested_count: int
    missing_symbols: tuple[str, ...]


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
    cutoffs: tuple[date, ...],
    fetch_history: FetchHistory,
    force_refresh: bool = False,
) -> dict[date, HistoricalMedianEvidence]:
    """Calculate each historical median from the members effective at that cutoff."""
    if not industry_id.strip():
        raise ValueError("An exact industry is required")
    if len(set(cutoffs)) != len(cutoffs):
        raise ValueError("Historical cutoffs must be unique")
    results: dict[date, HistoricalMedianEvidence] = {}
    for cutoff in sorted(cutoffs):
        symbols = snapshot.provider_symbols(scope, industry_id, cutoff)
        if not symbols:
            results[cutoff] = HistoricalMedianEvidence(
                dict.fromkeys(CONSOLIDATION_WINDOW_LENGTHS),
                dict.fromkeys(CONSOLIDATION_WINDOW_LENGTHS, 0),
                0,
                (),
            )
            continue
        frames = fetch_history(
            symbols,
            start=consolidation_window_start(cutoff, "1.5y"),
            end=cutoff,
            force=force_refresh,
        )
        medians: dict[str, float | None] = {}
        valid_counts: dict[str, int] = {}
        for length in CONSOLIDATION_WINDOW_LENGTHS:
            ranges: list[float] = []
            for symbol in symbols:
                frame = frames.get(symbol)
                if frame is not None:
                    value = window_range_pct(frame, as_of=cutoff, length=length)
                    if value is not None:
                        ranges.append(value)
            medians[length] = industry_median_range_pct(ranges)
            valid_counts[length] = len(ranges)
        results[cutoff] = HistoricalMedianEvidence(
            medians,
            valid_counts,
            len(symbols),
            tuple(symbol for symbol in symbols if symbol not in frames or frames[symbol].empty),
        )
    return results
