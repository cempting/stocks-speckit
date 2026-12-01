"""Load verified-industry range medians for the shared consolidation rule."""

from collections.abc import Callable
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
