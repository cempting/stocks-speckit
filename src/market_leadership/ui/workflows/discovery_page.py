"""File-catalog-backed progressive Discovery workflow."""

import json
from collections.abc import Callable, Sequence
from dataclasses import asdict
from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
from math import ceil, isfinite
from pathlib import Path
from typing import cast
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
from streamlit.delta_generator import DeltaGenerator

from market_data.catalog import CatalogSnapshot
from market_data.company_evidence import CompanyEvidenceFiles
from market_data.domain.catalog import CatalogError, Scope, StockRow
from market_data.domain.industry_representations import (
    Representation,
    UserEtfRepresentation,
    representation_performance,
)
from market_data.domain.sector_performance import (
    PERFORMANCE_PERIODS,
    PerformancePeriod,
    PerformancePeriodResult,
    calculate_performance_periods,
)
from market_data.domain.stock_chart import (
    build_stock_chart_evidence,
    stock_detail_history_lookback_days,
)
from market_data.domain.technical_assessment import AssessmentContext, technical_filter_conditions
from market_leadership.application.discover_sectors import (
    DiscoveryResult,
    discover_sectors_from_history,
    discovery_symbols,
    load_entity_representations,
    load_industry_representations,
)
from market_leadership.application.exchange_calendar import get_calendar
from market_leadership.application.industry_representations import snapshot_representation_worklist
from market_leadership.application.load_stock_history import (
    StockHistoryBatch,
    StockHistorySeries,
)
from market_leadership.application.market_sessions import (
    daily_session_interval,
    latest_completed_us_session,
)
from market_leadership.application.ports import PriceRequestContext
from market_leadership.application.score_industry import (
    PEER_OBSERVATION_BASIS,
    PEER_SCORE_RULES_REVISION,
    IndustryScoreResult,
)
from market_leadership.config import Settings, load_settings
from market_leadership.infrastructure.industry_etf_overrides import IndustryEtfOverrideStore
from market_leadership.infrastructure.stock_membership import (
    load_region_membership,
    membership_entry,
    membership_path_labels,
)
from market_leadership.ui.cache import load_catalog_snapshot, load_member_history
from market_leadership.ui.catalog_labels import industry_path_label
from market_leadership.ui.components.business_description import render_business_description
from market_leadership.ui.components.company_evidence import render_company_evidence_controls
from market_leadership.ui.components.fundamental_sorting import (
    SORT_OPTIONS,
    FundamentalBatch,
    FundamentalSortValue,
    load_sort_value,
    sort_members,
    validate_sort_value,
)
from market_leadership.ui.components.industry_etf_overrides import render_industry_etf_overrides
from market_leadership.ui.components.loading_placeholders import (
    entity_loading_rows,
    render_loading_rows,
    stock_loading_rows,
)
from market_leadership.ui.components.progressive_tape import (
    USER_SET_STATUS_PREFIX,
    StockTapeRow,
    attach_chart_series,
    build_stock_tape_frame,
    render_chart_tape,
    render_selectable_stock_tape,
)
from market_leadership.ui.components.stock_detail import render_stock_detail
from market_leadership.ui.components.stock_resources import render_stock_resources
from market_leadership.ui.components.technical_assessment import (
    render_assessment_message,
    render_technical_assessment,
)
from market_leadership.ui.navigation import clear_catalog_selections, preserve_catalog_controls
from market_leadership.ui.performance_table import PERFORMANCE_COLUMNS
from market_leadership.ui.theme import apply_theme, initialize_theme, toggle_dark_mode

DISCOVERY_CACHE_SCHEMA_VERSION = 6
_PREFIX = "market_leadership.progressive_discovery."
_DETAIL_WIDGET_PREFIX = "market_leadership.stock_detail."
_REGION_KEY = _PREFIX + "region"
_SECTOR_KEY = _PREFIX + "sector"
_INDUSTRY_KEY = _PREFIX + "industry"
_STOCK_KEY = _PREFIX + "stock"
_STOCK_PICKER_KEY = _PREFIX + "stock_picker"
_PERFORMANCE_BASIS_KEY = _PREFIX + "performance_basis"
_PERFORMANCE_BASIS_STATE_KEY = _PREFIX + "performance_basis_state"
_MEMBER_HISTORY_KEY = _PREFIX + "member_history"
_MEMBER_HISTORY_CONTEXT_KEY = _PREFIX + "member_history_context"
_MEMBER_HISTORY_LOOKBACK_KEY = _PREFIX + "member_history_lookback"
_MEMBER_HISTORY_RESULT_KEY = _PREFIX + "member_history_result"
_MEMBER_HISTORY_ERROR_KEY = _PREFIX + "member_history_error"
_EVIDENCE_FINANCIAL_CONTEXT_KEY = _PREFIX + "evidence_financial_context"
_EVIDENCE_FINANCIAL_GENERATION_KEY = _PREFIX + "evidence_financial_generation"
_EVIDENCE_FINANCIAL_PROCESSED_KEY = _PREFIX + "evidence_financial_processed"
_EVIDENCE_RESEARCH_CONTEXT_KEY = _PREFIX + "evidence_research_context"
_EVIDENCE_RESEARCH_GENERATION_KEY = _PREFIX + "evidence_research_generation"
_SCORES_KEY = _PREFIX + "scores"
_LISTING_HISTORY_KEY = _PREFIX + "verified_listing_history"
_PAGE_CONTEXT_KEY = _PREFIX + "pagination_context"
_PAGE_KEY = _PREFIX + "page"
_PAGE_SIZE_KEY = _PREFIX + "page_size"
_PAGE_SIZE_STATE_KEY = _PREFIX + "page_size_state"
_INDUSTRY_FILTER_KEY = _PREFIX + "industry_filters"
_STOCK_FILTER_KEY = _PREFIX + "stock_filters"
_INDUSTRY_FILTER_STATE_KEY = _PREFIX + "industry_filters_state"
_STOCK_FILTER_STATE_KEY = _PREFIX + "stock_filters_state"
_FILTER_TABLE_KEY = _PREFIX + "filtered_stock_table"
_FILTER_RESULT_KEY = _PREFIX + "filtered_stock_result"
_FILTER_SCAN_KEY = _PREFIX + "filtered_stock_scan"
_FILTER_SELECTED_HISTORY_KEY = _PREFIX + "filtered_selected_history"
_FUNDAMENTAL_BATCH_KEY = _PREFIX + "fundamental_batch"
_FUNDAMENTAL_SORT_KEY = _PREFIX + "fundamental_sort"
_FUNDAMENTAL_DIRECTION_KEY = _PREFIX + "fundamental_direction"
_INDUSTRY_FILTERS = ("Above 50 SMA", "Volume spike")
_STOCK_FILTERS = (*_INDUSTRY_FILTERS, "50 SMA rising", "Breakout above 20-session high")
_ROW_MA_WARMUP_DAYS = ceil(150 * 365.25 / 252)
_FUNDAMENTAL_BATCH_SIZE = 25

_DISCOVERY_HEADER_STYLE = """
<style>
@media (max-width: 640px) {
    .st-key-discovery_header > [data-testid="stLayoutWrapper"] >
    [data-testid="stHorizontalBlock"] {
        display: grid !important;
        grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) minmax(2.5rem, auto);
        gap: 0.5rem;
        align-items: end;
    }
    .st-key-discovery_header > [data-testid="stLayoutWrapper"] >
    [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
        width: 100% !important;
        min-width: 0 !important;
    }
    .st-key-discovery_header > [data-testid="stLayoutWrapper"] >
    [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(1) {
        grid-column: 1;
        grid-row: 1 / span 2;
        align-self: center;
    }
    .st-key-discovery_header > [data-testid="stLayoutWrapper"] >
    [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(2) {
        grid-column: 2 / 4;
        grid-row: 1;
    }
    .st-key-discovery_header > [data-testid="stLayoutWrapper"] >
    [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(3) {
        grid-column: 2;
        grid-row: 2;
    }
    .st-key-discovery_header > [data-testid="stLayoutWrapper"] >
    [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(4) {
        grid-column: 3;
        grid-row: 2;
    }
    .st-key-discovery_header .st-key-theme_action button {
        min-width: 2.5rem;
    }
    .st-key-discovery_header h1 {
        font-size: clamp(1.25rem, 5vw, 2.5rem);
        overflow-wrap: anywhere;
    }
}
</style>
"""

_ENTITY_PERFORMANCE_CONTROL_STYLE = """
<style>
@media (min-width: 641px) {
    .st-key-entity_performance_controls > [data-testid="stLayoutWrapper"] >
    [data-testid="stHorizontalBlock"] {
        display: grid !important;
        grid-template-columns: minmax(0, 1fr) max-content max-content;
        gap: 1rem;
        align-items: center;
    }
    .st-key-entity_performance_controls > [data-testid="stLayoutWrapper"] >
    [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
        width: 100% !important;
        min-width: 0 !important;
    }
}
@media (max-width: 640px) {
    .st-key-entity_performance_controls > [data-testid="stLayoutWrapper"] >
    [data-testid="stHorizontalBlock"] {
        display: grid !important;
        grid-template-columns: minmax(0, 1fr);
        gap: 0.5rem;
        align-items: start;
    }
}
.st-key-entity_performance_controls [data-testid="stMarkdownContainer"] p {
    overflow-wrap: anywhere;
    white-space: normal;
}
.st-key-entity_performance_controls button {
    white-space: normal;
    height: auto;
    min-height: 2.5rem;
}
</style>
"""

_CONTAINED_STOCKS_CONTROL_STYLE = """
<style>
@media (min-width: 641px) {
    .st-key-contained_stocks_controls > [data-testid="stLayoutWrapper"] >
    [data-testid="stHorizontalBlock"] {
        display: grid !important;
        grid-template-columns: minmax(0, 1fr) max-content;
        gap: 1rem;
        align-items: center;
    }
    .st-key-contained_stocks_controls > [data-testid="stLayoutWrapper"] >
    [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
        width: 100% !important;
        min-width: 0 !important;
    }
}
@media (max-width: 640px) {
    .st-key-contained_stocks_controls > [data-testid="stLayoutWrapper"] >
    [data-testid="stHorizontalBlock"] {
        display: grid !important;
        grid-template-columns: minmax(0, 1fr);
        gap: 0.5rem;
        align-items: start;
    }
}
.st-key-contained_stocks_controls [data-testid="stMarkdownContainer"] p {
    overflow-wrap: anywhere;
    white-space: normal;
}
.st-key-contained_stocks_controls button {
    white-space: normal;
    height: auto;
    min-height: 2.5rem;
}
</style>
"""


def _clear_stock_selection() -> None:
    st.session_state.pop(_STOCK_KEY, None)
    st.session_state.pop(_STOCK_PICKER_KEY, None)
    st.session_state.pop(_MEMBER_HISTORY_KEY, None)
    st.session_state.pop(_FILTER_SELECTED_HISTORY_KEY, None)
    st.session_state.pop(_MEMBER_HISTORY_CONTEXT_KEY, None)
    st.session_state.pop(_MEMBER_HISTORY_LOOKBACK_KEY, None)
    st.session_state.pop(_MEMBER_HISTORY_RESULT_KEY, None)
    st.session_state.pop(_MEMBER_HISTORY_ERROR_KEY, None)


def _clear_industry_descendants() -> None:
    st.session_state.pop(_INDUSTRY_KEY, None)
    st.session_state.pop(_STOCK_KEY, None)
    st.session_state.pop(_STOCK_PICKER_KEY, None)
    st.session_state.pop(_PAGE_CONTEXT_KEY, None)


def _clear_member_context() -> None:
    _clear_stock_selection()


def _clear_region_descendants() -> None:
    st.session_state.pop(_SECTOR_KEY, None)
    _clear_industry_descendants()
    _clear_stock_selection()
    st.session_state.pop(_SCORES_KEY, None)


def _select_sector_from_tape(sector_id: str) -> None:
    st.session_state[_SECTOR_KEY] = sector_id
    _clear_industry_descendants()


def _select_industry_from_tape(industry_id: str) -> None:
    st.session_state[_INDUSTRY_KEY] = industry_id
    _clear_member_context()


def _render_breadcrumbs(
    *,
    region_id: str,
    sector_name: str | None,
    industry_name: str | None = None,
    stock_label: str | None = None,
) -> None:
    crumbs: list[tuple[str, str, Callable[[], None] | None]] = [
        (
            region_id,
            "sectors",
            _clear_region_descendants if sector_name is not None else None,
        )
    ]
    if sector_name is not None:
        crumbs.append(
            (
                sector_name,
                "sector",
                _clear_industry_descendants if industry_name is not None else None,
            )
        )
    if industry_name is not None:
        crumbs.append(
            (industry_name, "industry", _clear_stock_selection if stock_label is not None else None)
        )
    if stock_label is not None:
        crumbs.append((stock_label, "stock", None))
    with st.container(horizontal=True, vertical_alignment="center", key=_PREFIX + "breadcrumbs"):
        for index, (label, key, on_return) in enumerate(crumbs):
            if index:
                st.caption("/", width="content")
            if on_return is None:
                st.caption(label, width="content")
            else:
                st.button(
                    label,
                    key=_PREFIX + "breadcrumb_" + key,
                    help=f"Return to {label}",
                    on_click=on_return,
                    wrap=True,
                )


def _discovery_catalog_fingerprint(
    snapshot: CatalogSnapshot, scope: Scope, as_of: date, sector_ids: tuple[str, ...]
) -> str:
    worklist = tuple(
        item
        for item in snapshot_representation_worklist(snapshot, scope=scope, as_of=as_of)
        if item.node_type == "sector" and item.node_id in sector_ids
    )
    mappings = tuple(
        item
        for item in snapshot.representations
        if item.scope == scope and item.node_id in sector_ids and item.period.active_on(as_of)
    )
    listing_ids = {item.listing_id for item in mappings}
    listing_ids.update(
        constituent.listing_id
        for item in worklist
        if item.representation
        for constituent in item.representation.constituents
    )
    benchmarks: dict[str, object] = {}
    for purpose in ("sp500_comparison", "market_sentiment"):
        try:
            listing = snapshot.benchmark(scope.region_id, purpose, as_of)
            listing_ids.add(listing.listing_id)
            benchmarks[purpose] = asdict(listing)
        except CatalogError as error:
            benchmarks[purpose] = str(error)
    listings = {
        listing.listing_id: asdict(listing)
        for listing in (
            *snapshot.listings,
            *(row.listing for row in snapshot.stocks if row.listing is not None),
            *(item.listing for item in snapshot.inventory),
        )
        if listing.listing_id in listing_ids
    }
    payload = {
        "scope": asdict(scope),
        "as_of": as_of,
        "worklist": tuple(asdict(item) for item in worklist),
        "mappings": tuple(asdict(item) for item in mappings),
        "listings": listings,
        "benchmarks": benchmarks,
    }
    return sha256(
        json.dumps(payload, sort_keys=True, default=str, separators=(",", ":")).encode()
    ).hexdigest()


@st.cache_data(show_spinner=False)
def _calculate_discovery(
    as_of: date,
    history: dict[str, pd.DataFrame],
    cache_schema_version: int,
    catalog_fingerprint: str,
    _snapshot: CatalogSnapshot,
    scope: Scope,
    sector_ids: tuple[str, ...],
) -> DiscoveryResult:
    del cache_schema_version, catalog_fingerprint
    return discover_sectors_from_history(
        "yfinance", history, snapshot=_snapshot, scope=scope, as_of=as_of, sector_ids=sector_ids
    )


def load_discovery(
    source_cache_path: str,
    as_of: date,
    *,
    snapshot: CatalogSnapshot,
    scope: Scope,
    sector_ids: tuple[str, ...] = (),
    representation_symbols: tuple[str, ...] = (),
    force_refresh: bool,
    retry_limit: int,
    settings: Settings | None = None,
    allow_user_overrides: bool = False,
) -> tuple[DiscoveryResult, dict[str, pd.DataFrame]]:
    from market_leadership.bootstrap import build_request_provider, resolve_price_contexts

    symbols = tuple(
        sorted(
            set(
                (
                    *discovery_symbols(snapshot, scope=scope, as_of=as_of, sector_ids=sector_ids),
                    *representation_symbols,
                )
            )
        )
    )
    provider = (
        build_request_provider(
            "yfinance", source_cache_path, retry_limit=retry_limit, settings=settings
        )
        if symbols
        else None
    )
    contexts = (
        resolve_price_contexts(
            settings or load_settings(), snapshot, symbols, provider_id="yfinance", as_of=as_of,
            override_scope=scope if allow_user_overrides else None,
        )
        if symbols
        else ()
    )
    history = (
        provider.fetch_daily_history(
            symbols,
            start=as_of - timedelta(days=550),
            end=as_of,
            force=force_refresh,
            context=contexts,
        )
        if provider is not None
        else {}
    )
    calculation_symbols = discovery_symbols(
        snapshot, scope=scope, as_of=as_of, sector_ids=sector_ids
    )
    return _calculate_discovery(
        as_of,
        {symbol: history[symbol] for symbol in calculation_symbols if symbol in history},
        DISCOVERY_CACHE_SCHEMA_VERSION,
        _discovery_catalog_fingerprint(snapshot, scope, as_of, sector_ids),
        snapshot,
        scope,
        sector_ids,
    ), history


def _history_provider(settings: Settings):
    from market_leadership.bootstrap import build_request_provider

    return build_request_provider(
        "yfinance",
        settings.source_cache_path,
        retry_limit=settings.retry_limit,
        settings=settings,
    )


def _listing_history_cache() -> dict[tuple[object, ...], tuple[date, date, StockHistoryBatch]]:
    raw = st.session_state.get(_LISTING_HISTORY_KEY)
    if isinstance(raw, dict):
        return cast(dict[tuple[object, ...], tuple[date, date, StockHistoryBatch]], raw)
    cache: dict[tuple[object, ...], tuple[date, date, StockHistoryBatch]] = {}
    st.session_state[_LISTING_HISTORY_KEY] = cache
    return cache


def _combine_listing_history(
    existing: StockHistoryBatch,
    added: StockHistoryBatch,
) -> StockHistoryBatch:
    if not existing.series:
        return added
    if not added.series:
        return existing
    left = added.series[0]
    right = existing.series[0]
    frames = [
        frame
        for frame in (left.history, right.history)
        if not frame.empty
    ]
    if frames:
        history = pd.concat(frames)
        history = history[~history.index.duplicated(keep="last")].sort_index()
    else:
        history = pd.DataFrame(columns=["close", "volume"])
    observed = [
        item for item in (left.observed_on, right.observed_on) if item is not None
    ]
    series = StockHistorySeries(
        right.symbol or left.symbol,
        history,
        max(observed) if observed else None,
        "available" if "available" in {left.state, right.state} else right.state,
        reason=right.reason or left.reason,
        price_state=(
            "available"
            if "available" in {left.price_state, right.price_state}
            else right.price_state
        ),
        volume_state=(
            "available"
            if "available" in {left.volume_state, right.volume_state}
            else right.volume_state
        ),
        unverifiable_intervals=left.unverifiable_intervals + right.unverifiable_intervals,
    )
    return StockHistoryBatch(
        existing.provider_id or added.provider_id,
        existing.requested_as_of,
        (series,),
    )


def _industry_medians(
    snapshot: CatalogSnapshot,
    scope: Scope,
    *,
    instrument_id: str,
    as_of: date,
    settings: Settings,
    force_refresh: bool,
) -> dict[str, float | None] | None:
    from market_leadership.bootstrap import load_authorized_industry_medians

    try:
        return load_authorized_industry_medians(
            settings,
            snapshot,
            scope=scope,
            instrument_id=instrument_id,
            as_of=as_of,
            force_refresh=force_refresh,
        )
    except (OSError, RuntimeError, ValueError, CatalogError) as error:
        st.warning(f"Industry range data is unavailable: {error}")
        return None


def _load_verified_window(
    settings: Settings,
    *,
    snapshot: CatalogSnapshot,
    instrument_id: str,
    listing_id: str,
    symbol: str,
    as_of: date,
    start: date,
    end: date,
    force: bool = False,
) -> StockHistoryBatch:
    from market_leadership.application.load_stock_history import load_verified_listing_history
    from market_leadership.bootstrap import resolve_price_contexts

    contexts = resolve_price_contexts(
        settings, snapshot, (symbol,), provider_id="yfinance", as_of=as_of
    )
    if (
        not isinstance(contexts[0], PriceRequestContext)
        or contexts[0].listing.listing_id != listing_id
    ):
        raise ValueError("Price listing does not match the selected listing")
    key = (instrument_id, listing_id, symbol, as_of, contexts[0])
    cache = _listing_history_cache()
    cached = cache.get(key)
    raw_selected_history: object = st.session_state.pop(_FILTER_SELECTED_HISTORY_KEY, None)
    selected_history = (
        cast(tuple[object, ...], raw_selected_history)
        if isinstance(raw_selected_history, tuple) else ()
    )
    if (
        cached is None
        and not force
        and len(selected_history) == 6
        and selected_history[:4] == (instrument_id, listing_id, symbol, as_of)
        and isinstance(selected_history[4], StockHistoryBatch)
        and isinstance(selected_history[5], int)
    ):
        scanned = selected_history[4]
        if (
            scanned.provider_id == "yfinance"
            and scanned.requested_as_of == as_of
            and len(scanned.series) == 1
            and scanned.series[0].symbol == symbol
            and scanned.series[0].state == "available"
        ):
            cached = (as_of - timedelta(days=selected_history[5]), as_of, scanned)
            cache[key] = cached
    provider = _history_provider(settings)
    if force or cached is None or cached[1] < end:
        batch = load_verified_listing_history(
            provider,
            instrument_id=instrument_id,
            listing_id=listing_id,
            symbol=symbol,
            as_of=as_of,
            start=start,
            end=end,
            force=force,
            context=contexts,
        )
        cache[key] = (start, end, batch)
        return batch
    covered_start, covered_end, covered = cached
    if covered_start <= start and covered_end >= end:
        return covered
    gap_end = covered_start - timedelta(days=1)
    gap = load_verified_listing_history(
        provider,
        instrument_id=instrument_id,
        listing_id=listing_id,
        symbol=symbol,
        as_of=as_of,
        start=start,
        end=gap_end,
        force=False,
        context=contexts,
    )
    merged = _combine_listing_history(covered, gap)
    cache[key] = (start, max(end, covered_end), merged)
    return merged


def _contained_score_key(
    *,
    region_id: str,
    scope: Scope,
    membership_revision: str,
    industry_id: str,
    fingerprint: str,
    as_of: date,
) -> tuple[object, ...]:
    return (
        region_id,
        scope,
        membership_revision,
        "industry",
        industry_id,
        fingerprint,
        as_of,
        PEER_SCORE_RULES_REVISION,
        PEER_OBSERVATION_BASIS,
    )


def _load_contained_score(
    snapshot: CatalogSnapshot,
    *,
    scope: Scope,
    region_id: str,
    industry_id: str,
    membership_revision: str,
    as_of: date,
    instrument_id: str,
    listing_id: str,
    refresh: bool,
) -> tuple[IndustryScoreResult | None, str | None]:
    from market_leadership.application.score_industry import score_contained_list

    fingerprint = snapshot.cohort_fingerprint(scope, industry_id, as_of)
    key = _contained_score_key(
        region_id=region_id,
        scope=scope,
        membership_revision=membership_revision,
        industry_id=industry_id,
        fingerprint=fingerprint,
        as_of=as_of,
    )
    saved = st.session_state.get(_SCORES_KEY)
    results: dict[object, object] = {}
    if isinstance(saved, dict):
        results.update(cast(dict[object, object], saved))
    if not refresh and key in results:
        cached = results[key]
        if isinstance(cached, IndustryScoreResult):
            return cached, None
        if isinstance(cached, tuple):
            error_cache = cast(tuple[object, ...], cached)
            if (
                len(error_cache) == 2
                and error_cache[0] == "error"
                and isinstance(error_cache[1], str)
            ):
                return None, error_cache[1]
    try:
        result = score_contained_list(
            snapshot,
            scope=scope,
            instrument_id=instrument_id,
            listing_id=listing_id,
            as_of=as_of,
            industry_id=industry_id,
            refresh=refresh,
        )
    except (OSError, RuntimeError, ValueError) as error:
        results[key] = ("error", str(error))
        st.session_state[_SCORES_KEY] = results
        return None, str(error)
    results[key] = result
    st.session_state[_SCORES_KEY] = results
    return result, None


def _stock_label(member: StockRow, as_of: date) -> str:
    symbol = member.provider_symbol_on(as_of)
    return f"{symbol} · {member.name}" if symbol else f"Unresolved · {member.name}"


def _technical_filter_outcome(
    history: pd.DataFrame | None,
    *,
    entity_id: str,
    industry_id: str,
    as_of: date,
    selected: Sequence[str],
) -> bool | None:
    if history is None or history.empty or not isinstance(history.index, pd.DatetimeIndex):
        return None
    end = latest_completed_us_session(as_of)
    start = end - timedelta(days=120)
    sessions = tuple(day.date() for day in get_calendar("XNYS").sessions_in_range(start, end))
    completed = history.loc[(history.index.date >= start) & (history.index.date <= end)].copy()
    observed = max((index.date() for index in completed.index), default=None)
    context = AssessmentContext(
        entity_id=entity_id,
        industry_id=industry_id,
        source_id="yfinance",
        as_of=end,
        observed_on=observed,
        state="available",
        expected_sessions=sessions,
    )
    conditions = technical_filter_conditions(completed, context=context)
    values = tuple(conditions.get(condition) for condition in selected)
    if any(value is False for value in values):
        return False
    return None if any(value is None for value in values) else True


def _matches_technical_filters(
    history: pd.DataFrame | None,
    *,
    entity_id: str,
    industry_id: str,
    as_of: date,
    selected: Sequence[str],
) -> bool:
    return _technical_filter_outcome(
        history, entity_id=entity_id, industry_id=industry_id, as_of=as_of, selected=selected
    ) is True


def _fundamental_sort_controls(
    members: tuple[StockRow, ...],
    *,
    snapshot: CatalogSnapshot,
    settings: Settings,
    scope: Scope,
    industry_id: str,
    as_of: date,
) -> tuple[tuple[StockRow, ...], dict[str, FundamentalSortValue], bool]:
    context = (
        scope, industry_id, as_of, snapshot.catalog_revision,
        settings.catalog_manifest_path, settings.company_evidence_root,
        tuple((item.instrument_id, item.listing) for item in members),
    )
    saved = st.session_state.get(_FUNDAMENTAL_BATCH_KEY)
    current = as_of == datetime.now(UTC).date()
    batch = (
        saved
        if current and isinstance(saved, FundamentalBatch) and saved.context == context else None
    )
    if batch is None:
        st.session_state.pop(_FUNDAMENTAL_BATCH_KEY, None)
    criterion = st.selectbox("Sort stocks by", SORT_OPTIONS, key=_FUNDAMENTAL_SORT_KEY)
    direction = st.selectbox(
        "Sort direction", ("Highest first", "Lowest first"), key=_FUNDAMENTAL_DIRECTION_KEY
    )
    remaining = [
        item for item in members if batch is None or item.instrument_id not in batch.attempted
    ]
    retry = batch is not None and not remaining and bool(batch.failures)
    button_label = "Retry unavailable fundamentals" if retry else "Load next 25 fundamentals"
    clicked = st.button(
        button_label, key=_PREFIX + "load_fundamental_batch",
        disabled=not current or (batch is not None and not remaining and not retry),
        help="Requests at most 25 selected-industry companies per click, subject to source rights.",
    )
    if not current:
        st.caption("Fundamental sorting is available only for today's date.")
    elif batch is None and criterion != "Catalog order":
        st.caption("Load fundamentals to rank stocks; unloaded values remain unranked.")
    if clicked:
        try:
            assessment = CompanyEvidenceFiles(
                Path(settings.company_evidence_root)
            ).load_source_assessment("yfinance", role="financial")
            if batch is None or batch.assessment != assessment:
                batch = FundamentalBatch(context, assessment, {}, set(), {}, datetime.now(UTC))
            if retry:
                batch.attempted.difference_update(batch.failures)
                batch.failures.clear()
            remaining = [item for item in members if item.instrument_id not in batch.attempted]
            with st.spinner("Loading reviewed company fundamentals..."):
                for member in remaining[:_FUNDAMENTAL_BATCH_SIZE]:
                    batch.attempted.add(member.instrument_id)
                    try:
                        value = load_sort_value(
                            member, snapshot=snapshot, settings=settings,
                            assessment=assessment, as_of=as_of,
                        )
                    except (OSError, RuntimeError, ValueError) as error:
                        batch.failures[member.instrument_id] = str(error)
                        batch.values.pop(member.instrument_id, None)
                    else:
                        batch.values[member.instrument_id] = value
                        batch.failures.pop(member.instrument_id, None)
            batch.loaded_at = datetime.now(UTC)
            st.session_state[_FUNDAMENTAL_BATCH_KEY] = batch
        except (OSError, RuntimeError, ValueError) as error:
            st.session_state.pop(_FUNDAMENTAL_BATCH_KEY, None)
            batch = None
            st.error(f"Cannot load fundamental sorting evidence: {error}")
    if batch is not None:
        members_by_id = {item.instrument_id: item for item in members}
        for instrument_id, value in tuple(batch.values.items()):
            try:
                validate_sort_value(
                    value, members_by_id[instrument_id], snapshot=snapshot, settings=settings,
                    assessment=batch.assessment, as_of=as_of,
                )
            except (OSError, RuntimeError, ValueError) as error:
                batch.values.pop(instrument_id)
                batch.failures[instrument_id] = str(error)
        st.caption(
            f"Fundamentals checked for {len(batch.attempted)} of {len(members)} stocks; "
            f"{len(batch.failures)} unavailable. Last requested "
            f"{batch.loaded_at.strftime('%Y-%m-%d %H:%M UTC')}. "
            "Unloaded and unavailable values sort last. Scores use available company evidence; "
            "coverage varies. Market cap requires a same-day USD observation."
        )
        if batch.failures:
            with st.expander("Unavailable fundamental evidence"):
                for instrument_id, reason in batch.failures.items():
                    st.write(f"{_stock_label(members_by_id[instrument_id], as_of)}: {reason}")
        warnings = [
            (instrument_id, warning)
            for instrument_id, value in batch.values.items()
            for warning in value.warnings
        ]
        if warnings:
            with st.expander("Partial fundamental evidence"):
                for instrument_id, warning in warnings:
                    st.write(f"{_stock_label(members_by_id[instrument_id], as_of)}: {warning}")
    values = batch.values if batch is not None else {}
    return (
        sort_members(members, values, criterion=criterion, descending=direction == "Highest first"),
        values,
        batch is not None,
    )


def _render_filtered_stocks(
    members: tuple[StockRow, ...],
    *,
    snapshot: CatalogSnapshot,
    scope: Scope,
    settings: Settings,
    industry_id: str,
    as_of: date,
    preview_start: date,
    selected: list[str],
    force_refresh: bool,
    fundamental_values: dict[str, FundamentalSortValue],
    show_fundamentals: bool,
) -> None:
    lookback_days = max(120, (as_of - preview_start).days + ceil(50 * 365.25 / 252) + 14)
    context = (
        scope, industry_id, as_of, snapshot.catalog_revision,
        settings.source_cache_path, tuple(selected), preview_start,
    )
    raw_saved: object = st.session_state.get(_FILTER_RESULT_KEY)
    saved = cast(tuple[object, ...], raw_saved) if isinstance(raw_saved, tuple) else ()
    if force_refresh or len(saved) != 2 or saved[0] != context:
        st.session_state.pop(_FILTER_TABLE_KEY, None)
        st.session_state.pop(_FILTER_SCAN_KEY, None)

    raw_scan: object = st.session_state.get(_FILTER_SCAN_KEY)
    cached_scan: tuple[object, ...] | None = (
        cast(tuple[object, ...], raw_scan)
        if isinstance(raw_scan, tuple) else None
    )
    if cached_scan is not None and len(cached_scan) != 4:
        cached_scan = None
    cached_ids = cast(tuple[str, ...], cached_scan[1]) if cached_scan else ()
    cached_histories = cast(dict[str, pd.DataFrame], cached_scan[2]) if cached_scan else {}
    cached_counts = cast(tuple[int, int, int], cached_scan[3]) if cached_scan else (0, 0, 0)
    use_cached_scan = (
        not force_refresh and cached_scan is not None and cached_scan[0] == context
    )
    members_by_id = {member.instrument_id: member for member in members}
    matches = [members_by_id[item] for item in cached_ids if item in members_by_id]
    histories_by_symbol = dict(cached_histories) if use_cached_scan else {}
    members_by_symbol: dict[str, list[StockRow]] = {}
    unavailable = cached_counts[0] if use_cached_scan else 0
    scanned = cached_counts[1] if use_cached_scan else 0
    failed = cached_counts[2] if use_cached_scan else 0
    if not use_cached_scan:
        for member in members:
            symbol = member.provider_symbol_on(as_of)
            if symbol:
                members_by_symbol.setdefault(symbol, []).append(member)
            else:
                unavailable += 1
    symbols = tuple(members_by_symbol)
    progress = st.empty()
    preview = st.empty()

    def build_rows(items: Sequence[StockRow]) -> tuple[StockTapeRow, ...]:
        return tuple(
            StockTapeRow(
                instrument_id=member.instrument_id,
                ticker=member.provider_symbol_on(as_of) or "Unavailable",
                name=member.name,
                history=histories_by_symbol[member.provider_symbol_on(as_of) or ""],
                price_state="available",
                observed_on=as_of,
                score_state="unavailable",
                score_reason="Financial score is not loaded in filtered view.",
                company_market_cap=(value.market_cap if (
                    value := fundamental_values.get(member.instrument_id)
                ) else None),
                company_quality=value.quality if value else None,
                company_growth=value.growth if value else None,
                company_cash_flow=value.cash_flow if value else None,
            )
            for member in items
        )

    def render_progress_rows(batch_number: int) -> None:
        if matches:
            with preview.container():
                render_chart_tape(
                    build_stock_tape_frame(
                        build_rows(matches), preview_start=preview_start,
                        include_company_fundamentals=show_fundamentals,
                    ),
                    key=_PREFIX + f"filtered_stock_progress_{batch_number}",
                )

    def show_progress() -> None:
        progress.caption(
            f"Scanned {scanned} of {len(members)} · "
            f"Matches {len(matches)} · Unavailable {unavailable} · Failed {failed}"
        )

    show_progress()
    for offset in range(0, len(symbols), 25):
        chunk = symbols[offset : offset + 25]
        batch_number = offset // 25 + 1
        batch_count = ceil(len(symbols) / 25)
        progress.info(f"Loading stock history batch {batch_number} of {batch_count}...")
        try:
            with st.spinner(f"Loading stock history batch {batch_number} of {batch_count}..."):
                batch = load_member_history(
                    settings.source_cache_path, chunk, as_of,
                    retry_limit=settings.retry_limit, force_refresh=force_refresh,
                    snapshot=snapshot, settings=settings, lookback_days=lookback_days,
                )
            histories = {item.symbol: item.history for item in batch.series}
        except (OSError, RuntimeError, ValueError):
            failed += sum(len(members_by_symbol[symbol]) for symbol in chunk)
            scanned += sum(len(members_by_symbol[symbol]) for symbol in chunk)
            show_progress()
            render_progress_rows(batch_number)
            continue
        for symbol in chunk:
            for member in members_by_symbol[symbol]:
                outcome = _technical_filter_outcome(
                    histories.get(symbol), entity_id=member.instrument_id,
                    industry_id=industry_id, as_of=as_of, selected=selected,
                )
                scanned += 1
                if outcome is True:
                    matches.append(member)
                    histories_by_symbol[symbol] = histories[symbol]
                elif outcome is None:
                    unavailable += 1
        show_progress()
        render_progress_rows(batch_number)
    progress.info(
        f"Scan complete · Scanned {scanned} of {len(members)} · "
        f"Matches {len(matches)} · Unavailable {unavailable} · Failed {failed}"
    )
    st.caption(
        f"Scanned {scanned} of {len(members)} · Matches {len(matches)} · "
        f"Unavailable {unavailable} · Failed {failed}"
    )
    preview.empty()
    if not matches:
        st.info("No stocks match the selected filters with available current data.")
        st.session_state.pop(_FILTER_RESULT_KEY, None)
        st.session_state.pop(_FILTER_SCAN_KEY, None)
        return
    order = {member.instrument_id: index for index, member in enumerate(members)}
    matches.sort(key=lambda member: order[member.instrument_id])
    st.session_state[_FILTER_RESULT_KEY] = (context, tuple(item.instrument_id for item in matches))
    st.session_state[_FILTER_SCAN_KEY] = (
        context, tuple(item.instrument_id for item in matches), histories_by_symbol,
        (unavailable, scanned, failed),
    )
    rows = build_rows(matches)
    selected_rows = render_selectable_stock_tape(
        build_stock_tape_frame(
            rows, preview_start=preview_start, include_company_fundamentals=show_fundamentals
        ),
        key=_PREFIX + "filtered_stock_tape",
        show_volume_legend=False,
    )
    if selected_rows:
        member = matches[selected_rows[0]]
        symbol = member.provider_symbol_on(as_of)
        if member.listing is not None and symbol:
            st.session_state[_FILTER_SELECTED_HISTORY_KEY] = (
                member.instrument_id, member.listing.listing_id, symbol, as_of,
                StockHistoryBatch("yfinance", as_of, (
                    StockHistorySeries(symbol, histories_by_symbol[symbol], as_of, "available"),
                )), lookback_days,
            )
        st.session_state[_STOCK_KEY] = member.instrument_id
        st.rerun()


def _remember_filters(widget_key: str, state_key: str) -> None:
    st.session_state[state_key] = st.session_state[widget_key]


def _change_page_size() -> None:
    previous_size = st.session_state.get(_PAGE_SIZE_STATE_KEY, "20")
    page = st.session_state.get(_PAGE_KEY, 1)
    offset = 0 if previous_size == "All" else (page - 1) * int(previous_size)
    new_size = st.session_state[_PAGE_SIZE_KEY]
    st.session_state[_PAGE_KEY] = 1 if new_size == "All" else offset // int(new_size) + 1
    st.session_state[_PAGE_SIZE_STATE_KEY] = new_size


def _move_page(delta: int) -> None:
    st.session_state[_PAGE_KEY] += delta


def _stock_page(
    members: tuple[StockRow, ...], *, context: tuple[object, ...], show_controls: bool
) -> tuple[StockRow, ...]:
    if st.session_state.get(_PAGE_CONTEXT_KEY) != context:
        st.session_state[_PAGE_CONTEXT_KEY] = context
        st.session_state[_PAGE_KEY] = 1
    size = st.session_state.setdefault(_PAGE_SIZE_STATE_KEY, "20")
    st.session_state.setdefault(_PAGE_SIZE_KEY, size)
    page_count = 1 if size == "All" else max(1, ceil(len(members) / int(size)))
    page = max(1, min(st.session_state.get(_PAGE_KEY, 1), page_count))
    st.session_state[_PAGE_KEY] = page
    start = 0 if size == "All" else (page - 1) * int(size)
    end = len(members) if size == "All" else min(start + int(size), len(members))
    if show_controls:
        size_col, previous_col, next_col = st.columns([2, 1, 1], vertical_alignment="bottom")
        with size_col:
            st.selectbox(
                "Stocks per page", ("20", "50", "100", "All"), key=_PAGE_SIZE_KEY,
                on_change=_change_page_size,
            )
        with previous_col:
            st.button(
                "Previous", key=_PREFIX + "page_previous", disabled=page == 1,
                on_click=_move_page, args=(-1,), use_container_width=True,
            )
        with next_col:
            st.button(
                "Next", key=_PREFIX + "page_next", disabled=page == page_count,
                on_click=_move_page, args=(1,), use_container_width=True,
            )
        st.caption(f"Stocks {start + 1}–{end} of {len(members)} · Page {page} of {page_count}")
    return members[start:end]


def _render_member_tape(
    *,
    snapshot: CatalogSnapshot,
    scope: Scope,
    settings: Settings,
    region_id: str,
    revision: str,
    requested_as_of: date,
    industry_id: str,
    force_refresh: bool,
    preview_start: date,
    loading_host: DeltaGenerator,
) -> None:
    membership_result = load_region_membership(
        snapshot,
        scope=scope,
        industry_id=industry_id,
        as_of=requested_as_of,
    )
    members = membership_result.members

    if st.session_state.get(_STOCK_KEY) is None:
        worklist = snapshot_representation_worklist(snapshot, scope=scope, as_of=requested_as_of)
        item = next((item for item in worklist if item.node_id == industry_id), None)
        representation = item.representation if item else None
        if representation is None:
            render_assessment_message("No approved industry representation is available.")
        elif representation.invalid_reason:
            render_assessment_message(f"Industry representation: {representation.invalid_reason}")
        elif representation.kind == "basket":
            render_assessment_message(
                "This basket has no comparable representation price and volume history."
            )
        else:
            mapping = next(
                (
                    mapping
                    for mapping in snapshot.representations
                    if mapping.representation_id == representation.representation_id
                    and mapping.scope == scope
                    and mapping.node_id == industry_id
                    and mapping.period.active_on(requested_as_of)
                ),
                None,
            )
            listing = next(
                (
                    item
                    for item in snapshot.listings
                    if mapping and item.listing_id == mapping.listing_id
                ),
                None,
            )
            if listing is None or mapping is None:
                render_assessment_message("The approved industry listing is unavailable.")
            elif not members:
                render_assessment_message(
                    "Insufficient peer coverage: the industry has no members."
                )
            else:
                render_technical_assessment(
                    snapshot, scope=scope, industry_id=industry_id, listing=listing,
                    settings=settings, as_of=requested_as_of,
                    widget_prefix=_PREFIX + "industry_technical.",
                    representation_id=mapping.representation_id, refresh=force_refresh,
                )

    if membership_result.state == "empty_membership":
        st.session_state[_PAGE_CONTEXT_KEY] = (scope, industry_id, requested_as_of)
        st.session_state[_PAGE_KEY] = 1
        loading_host.empty()
        _clear_stock_selection()
        st.info("This reviewed industry has no active stock memberships for the selected date.")
        return

    stock_by_id = {member.instrument_id: member for member in members}
    selected_stock_id = st.session_state.get(_STOCK_KEY)
    if selected_stock_id is not None and selected_stock_id not in stock_by_id:
        _clear_stock_selection()
        selected_stock_id = None
    stock_filters: list[str] = []
    fundamental_values: dict[str, FundamentalSortValue] = {}
    show_fundamentals = False
    if selected_stock_id is None:
        members, fundamental_values, show_fundamentals = _fundamental_sort_controls(
            members, snapshot=snapshot, settings=settings, scope=scope,
            industry_id=industry_id, as_of=requested_as_of,
        )
        if _STOCK_FILTER_KEY not in st.session_state:
            st.session_state[_STOCK_FILTER_KEY] = st.session_state.get(
                _STOCK_FILTER_STATE_KEY, ["Above 50 SMA"]
            )
        stock_filters = st.multiselect(
            "Stock filters", _STOCK_FILTERS, key=_STOCK_FILTER_KEY,
            on_change=_remember_filters, args=(_STOCK_FILTER_KEY, _STOCK_FILTER_STATE_KEY),
            help=(
                "All selected conditions must match. Volume spike means at least 2× the "
                "preceding 20-session average within the last five sessions. "
                "SMA slope compares the current average with five sessions ago."
            ),
        )
        if stock_filters:
            loading_host.empty()
            _render_filtered_stocks(
                members, snapshot=snapshot, scope=scope, settings=settings,
                industry_id=industry_id, as_of=requested_as_of,
                preview_start=preview_start, selected=stock_filters, force_refresh=force_refresh,
                fundamental_values=fundamental_values, show_fundamentals=show_fundamentals,
            )
            return
        st.session_state.pop(_FILTER_RESULT_KEY, None)
        st.session_state.pop(_FILTER_TABLE_KEY, None)
    list_members = (
        _stock_page(
            members, context=(
                scope, industry_id, requested_as_of, tuple(stock_filters),
                tuple(item.instrument_id for item in members),
            ),
            show_controls=True,
        )
        if selected_stock_id is None else ()
    )

    with loading_host.container():
        if selected_stock_id is None:
            render_loading_rows(
                stock_loading_rows(list_members, as_of=requested_as_of),
                label="stock charts and scores",
            )
        else:
            st.info("Loading the selected stock's market data and evidence.")

    active_nodes = snapshot.active_nodes(scope, requested_as_of)
    selected_node = next(
        (node for node in active_nodes if node.node_id == industry_id),
        None,
    )
    if selected_node is None:
        raise CatalogError("inactive_node", "NodeId")
    comparison_label = industry_path_label(selected_node, active_nodes)

    provider_symbols = tuple(dict.fromkeys(
        symbol for member in list_members
        if (symbol := member.provider_symbol_on(requested_as_of))
    ))
    history_batch: StockHistoryBatch | None = None
    history_by_symbol: dict[str, object] = {}
    if provider_symbols and not stock_filters:
        try:
            history_batch = load_member_history(
                settings.source_cache_path,
                provider_symbols,
                requested_as_of,
                retry_limit=settings.retry_limit,
                force_refresh=force_refresh,
                snapshot=snapshot,
                settings=settings,
            )
            history_by_symbol = {item.symbol: item for item in history_batch.series}
        except (OSError, RuntimeError, ValueError) as error:
            st.error(f"Member price history could not be loaded: {error}")
    membership_revision = membership_result.revision or revision
    score_anchor = next(
        (
            (member.instrument_id, member.listing.listing_id)
            for member in members
            if member.listing is not None and member.provider_symbol_on(requested_as_of)
        ),
        None,
    )
    score_result: IndustryScoreResult | None = None
    score_error: str | None = None
    if selected_stock_id is None and score_anchor is not None:
        score_result, score_error = _load_contained_score(
            snapshot,
            scope=scope,
            region_id=region_id,
            industry_id=industry_id,
            membership_revision=membership_revision,
            as_of=requested_as_of,
            instrument_id=score_anchor[0],
            listing_id=score_anchor[1],
            refresh=force_refresh,
        )
    if st.session_state.get(_STOCK_KEY) is None:
        if score_result is not None and score_result.context is not None:
            context = score_result.context
            st.caption(
                f"Peer comparison {context.comparison_level.title()}: {context.comparison_name} · "
                f"{context.scope.region_id}/{context.scope.classification_id}"
                f"@{context.scope.classification_version} · "
                f"membership as of {context.membership_as_of.isoformat()} · "
                f"{len(context.eligible_instrument_ids)} eligible instruments · "
                f"rules {context.rules_revision} · {context.observation_basis}"
            )
        elif score_error:
            st.caption(score_error)

    scores_by_id = (
        {item.instrument_id: item for item in score_result.stocks}
        if score_result is not None
        else {}
    )
    row_start = preview_start - timedelta(days=_ROW_MA_WARMUP_DAYS)
    verified_by_symbol: dict[str, StockHistorySeries] = {}
    for member in list_members:
        symbol = member.provider_symbol_on(requested_as_of)
        listing = member.listing
        if not symbol or listing is None:
            continue
        try:
            batch = _load_verified_window(
                settings,
                snapshot=snapshot,
                instrument_id=member.instrument_id,
                listing_id=listing.listing_id,
                symbol=symbol,
                as_of=requested_as_of,
                start=row_start,
                end=requested_as_of,
                force=force_refresh,
            )
        except (OSError, RuntimeError, ValueError):
            continue
        if batch.series:
            verified_by_symbol[symbol] = batch.series[0]
    rows: list[StockTapeRow] = []
    symbol_by_id: dict[str, str] = {}
    for member in list_members:
        symbol = member.provider_symbol_on(requested_as_of) or ""
        if symbol:
            symbol_by_id[member.instrument_id] = symbol
        evidence = verified_by_symbol.get(symbol) or history_by_symbol.get(symbol)
        history = getattr(evidence, "history", pd.DataFrame(columns=["close", "volume"]))
        state = (
            getattr(evidence, "price_state", "unavailable")
            if symbol
            else "placeholder"
            if member.resolution_state == "placeholder"
            else "unavailable"
        )
        score = scores_by_id.get(member.instrument_id)
        if score_error:
            row_score_state = "error"
            row_score_reason = score_error
        elif member.resolution_state == "placeholder":
            row_score_state = "placeholder"
            row_score_reason = None
        elif score is not None:
            row_score_state = score.state
            row_score_reason = score.reason
        else:
            row_score_state = "unavailable"
            row_score_reason = "Peer score is unavailable for this listing."
        company_value = fundamental_values.get(member.instrument_id)
        rows.append(
            StockTapeRow(
                instrument_id=member.instrument_id,
                ticker=symbol or "Unresolved placeholder",
                name=member.name,
                history=history if isinstance(history, pd.DataFrame) else pd.DataFrame(),
                price_state=state,
                observed_on=getattr(evidence, "observed_on", None),
                price_reason=getattr(evidence, "reason", None),
                scorecard=score.scorecard if score and not score_error else None,
                score_state=row_score_state,
                score_reason=row_score_reason,
                market_cap=score.market_cap if score and not score_error else None,
                resolution_state=member.resolution_state,
                company_market_cap=company_value.market_cap if company_value else None,
                company_quality=company_value.quality if company_value else None,
                company_growth=company_value.growth if company_value else None,
                company_cash_flow=company_value.cash_flow if company_value else None,
            )
        )

    st.session_state.pop(_STOCK_PICKER_KEY, None)
    if selected_stock_id is not None:
        member = stock_by_id[selected_stock_id]
        if member.provider_symbol_on(requested_as_of) is None:
            loading_host.empty()
            st.title(f"Unresolved · {member.name}")
            st.caption(f"Instrument {member.instrument_id} · Industry {member.industry_id}")
            st.info("This stock has no verified listing; live market data was not requested.")
            if st.button("Back to Discovery", key=_PREFIX + "placeholder_back"):
                _clear_stock_selection()
                st.rerun()
            return
        entry = membership_entry(
            snapshot,
            member,
            requested_as_of,
            selected_node_id=industry_id,
        )
        if entry is None:
            loading_host.empty()
            st.error("This security has no eligible verified primary listing.")
            return
        selected_listing = member.listing
        if selected_listing is None:
            loading_host.empty()
            st.error("This security has no retained listing for the selected date.")
            return
        symbol = symbol_by_id.get(member.instrument_id, entry.symbol)
        member_history_context = (
            membership_revision,
            entry.instrument_id,
            selected_listing.listing_id,
            requested_as_of,
        )
        if st.session_state.get(_MEMBER_HISTORY_CONTEXT_KEY) != member_history_context:
            st.session_state.pop(_MEMBER_HISTORY_KEY, None)
            st.session_state.pop(_MEMBER_HISTORY_LOOKBACK_KEY, None)
            st.session_state.pop(_MEMBER_HISTORY_RESULT_KEY, None)
            st.session_state.pop(_MEMBER_HISTORY_ERROR_KEY, None)
            st.session_state.pop(_DETAIL_WIDGET_PREFIX + "chart_range", None)
            st.session_state.pop(_DETAIL_WIDGET_PREFIX + "chart_range_context", None)
            st.session_state[_MEMBER_HISTORY_CONTEXT_KEY] = member_history_context
        chart_range = st.session_state.get(_DETAIL_WIDGET_PREFIX + "chart_range", "6m")
        detail_start = requested_as_of - timedelta(
            days=stock_detail_history_lookback_days(requested_as_of, chart_range)
        )
        raw_error = st.session_state.get(_MEMBER_HISTORY_ERROR_KEY)
        error_parts = cast(tuple[object, ...], raw_error) if isinstance(raw_error, tuple) else None
        history_error: str | None = None
        if (
            error_parts is not None
            and len(error_parts) == 3
            and error_parts[0] == member_history_context
            and error_parts[1] == detail_start
            and isinstance(error_parts[2], str)
            and not force_refresh
        ):
            history_error = error_parts[2]
        selected_history: StockHistoryBatch | None = None
        if history_error is None:
            try:
                selected_history = _load_verified_window(
                    settings,
                    snapshot=snapshot,
                    instrument_id=entry.instrument_id,
                    listing_id=selected_listing.listing_id,
                    symbol=symbol,
                    as_of=requested_as_of,
                    start=detail_start,
                    end=requested_as_of,
                    force=force_refresh,
                )
                st.session_state[_MEMBER_HISTORY_RESULT_KEY] = selected_history
                st.session_state[_MEMBER_HISTORY_KEY] = member_history_context
                st.session_state.pop(_MEMBER_HISTORY_ERROR_KEY, None)
            except (OSError, RuntimeError, ValueError) as error:
                history_error = str(error)
                st.session_state[_MEMBER_HISTORY_ERROR_KEY] = (
                    member_history_context,
                    detail_start,
                    history_error,
                )
        if history_error:
            st.error(f"Selected listing history could not be loaded: {history_error}")
        history_series = (
            selected_history.series[0] if selected_history and selected_history.series else None
        )
        chart_history = (
            history_series.history
            if history_series is not None
            else pd.DataFrame(columns=["close", "volume"])
        )
        if history_series is not None:
            for start, end in history_series.unverifiable_intervals:
                st.warning(
                    f"History continuity unavailable from {start.isoformat()} through "
                    f"{end.isoformat()}."
                )
        chart = build_stock_chart_evidence(
            member.instrument_id,
            chart_history,
            as_of=requested_as_of,
            industry_median_range_pct=_industry_medians(
                snapshot,
                scope,
                instrument_id=member.instrument_id,
                as_of=requested_as_of,
                settings=settings,
                force_refresh=force_refresh,
            ),
        )
        evidence_controls = render_company_evidence_controls(
            snapshot,
            settings,
            instrument_id=entry.instrument_id,
            listing_id=selected_listing.listing_id,
            region_id=scope.region_id,
            as_of=requested_as_of,
            state_prefix=_PREFIX,
        )
        render_stock_detail(
            entry,
            chart,
            scorecard=None,
            score_state="unavailable",
            score_reason=None,
            dark_mode=bool(st.session_state.get("dark_mode", False)),
            on_return=_clear_stock_selection,
            financial_evidence=evidence_controls[0],
            research_evidence=evidence_controls[1],
            on_load_financial=evidence_controls[2],
            on_load_research=evidence_controls[3],
            comparison_context_label=comparison_label,
            direct_membership_paths=membership_path_labels(
                snapshot,
                scope,
                member.instrument_id,
                requested_as_of,
            ),
            widget_key_prefix=_DETAIL_WIDGET_PREFIX,
            technical_panel=lambda: render_technical_assessment(
                snapshot, scope=scope, industry_id=industry_id, listing=selected_listing,
                settings=settings, as_of=requested_as_of,
                widget_prefix=_DETAIL_WIDGET_PREFIX, refresh=force_refresh,
            ),
            description_panel=lambda: render_business_description(
                snapshot, settings, listing=selected_listing, region_id=scope.region_id,
                as_of=requested_as_of,
            ),
            resources_panel=lambda: render_stock_resources(selected_listing),
        )
        loading_host.empty()
        return

    stock_frame = build_stock_tape_frame(
        tuple(rows), preview_start=preview_start,
        include_company_fundamentals=show_fundamentals,
    )
    selected_rows = render_selectable_stock_tape(
        stock_frame, key=_PREFIX + "stock_tape", show_volume_legend=False
    )
    loading_host.empty()
    if selected_rows:
        st.session_state[_STOCK_KEY] = list_members[selected_rows[0]].instrument_id
        st.rerun()


def _build_entity_tape(
    *,
    entity_rows: tuple[tuple[str, str], ...],
    label: str,
    representation_by_id: dict[str, str],
    history: dict[str, pd.DataFrame],
    benchmark: pd.Series,
    requested_as_of: date,
    observed_as_of: date | None,
    performance_mode: str,
    preview_start: date | None = None,
    reviewed_by_id: dict[str, Representation] | None = None,
) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    chart_history: dict[str, pd.DataFrame] = {}
    start_session, end_session = daily_session_interval(requested_as_of)
    performance_as_of = observed_as_of or requested_as_of
    benchmark_results = (
        calculate_performance_periods(
            benchmark,
            as_of=performance_as_of,
            start_session=start_session,
            end_session=end_session,
        )
        if performance_mode != "Absolute"
        else {}
    )
    for entity_id, name in entity_rows:
        symbol = representation_by_id.get(entity_id)
        chart_key = symbol or f"unavailable-{entity_id}"
        if symbol and symbol in history:
            chart_history[symbol] = history[symbol].loc[
                pd.DatetimeIndex(history[symbol].index).date <= (observed_as_of or requested_as_of)
            ]
        representation = (reviewed_by_id or {}).get(entity_id)
        results: dict[PerformancePeriod, PerformancePeriodResult]
        if reviewed_by_id is not None:
            if representation is None:
                reason = f"No approved representation for {label} {name} [{entity_id}]"
                results = {
                    period: PerformancePeriodResult(None, reason) for period in PERFORMANCE_PERIODS
                }
            else:
                try:
                    results = representation_performance(
                        representation,
                        history,
                        as_of=requested_as_of,
                        start_session=start_session,
                        end_session=end_session,
                        performance_as_of=performance_as_of,
                    )
                except ValueError as error:
                    results = {
                        period: PerformancePeriodResult(None, str(error))
                        for period in PERFORMANCE_PERIODS
                    }
        else:
            entity_history = history.get(symbol or "")
            closes = (
                entity_history["close"]
                if entity_history is not None and "close" in entity_history
                else pd.Series(dtype="float64")
            )
            results = calculate_performance_periods(
                closes,
                as_of=performance_as_of,
                start_session=start_session,
                end_session=end_session,
            )
        metrics: dict[PerformancePeriod, float] = {}
        reasons: dict[PerformancePeriod, str] = {}
        for period, result in results.items():
            if result.value is None:
                assert result.reason is not None
                reasons[period] = f"{symbol or name}: {result.reason}"
                continue
            value = result.value
            if performance_mode != "Absolute":
                baseline = benchmark_results[period]
                if baseline.value is None:
                    assert baseline.reason is not None
                    reasons[period] = f"S&P 500 benchmark: {baseline.reason}"
                    continue
                value -= baseline.value
            if not isfinite(value * 100):
                reasons[period] = f"{symbol or name}: Invalid {period} percentage"
                continue
            metrics[period] = value
        evidence_reason = "; ".join(
            f"{period}: {reason}" for period, reason in reasons.items() if period != "1d"
        )
        covered = representation is not None if reviewed_by_id is not None else symbol is not None
        if not covered:
            status = "Not covered"
        elif representation is not None and representation.invalid_reason:
            status = f"Invalid evidence: {representation.invalid_reason}"
        elif any(period not in metrics for period in PERFORMANCE_PERIODS[1:]):
            status = "Insufficient evidence" + (f": {evidence_reason}" if evidence_reason else "")
        elif observed_as_of != end_session:
            status = "Stale"
        else:
            status = "Current"
        if isinstance(representation, UserEtfRepresentation):
            status = f"{USER_SET_STATUS_PREFIX}{status}"
        row: dict[str, object] = {
            "_chart_key": chart_key,
            label: name,
            "ETF" if label == "Industry" else "Ticker": symbol
            or ("Not covered" if label == "Industry" else "Unavailable"),
            **{
                heading: metrics[period] * 100 if period in metrics else float("nan")
                for heading, period in zip(PERFORMANCE_COLUMNS, PERFORMANCE_PERIODS, strict=True)
            },
            "Status": status,
            "1d reason": reasons.get("1d", ""),
        }
        if label == "Industry":
            row["Representation"] = (
                representation.name if representation else symbol or "Not covered"
            )
            row["Representation type"] = (
                "ETF"
                if (representation and representation.kind == "etf") or symbol
                else "Stock basket alternative"
                if representation
                else "Not covered"
            )
            if representation and representation.kind == "basket":
                row["ETF"] = "Not an ETF"
        row["Node ID"] = entity_id
        rows.append(row)
    frame = pd.DataFrame(rows)
    frame = attach_chart_series(
        frame,
        identity_column="_chart_key",
        history_by_id=chart_history,
        preview_start=preview_start,
    )
    frame.attrs["evidence_context"] = (
        f"SOURCE YFINANCE\nREQUESTED {requested_as_of.isoformat()}\n"
        f"OBSERVED {observed_as_of.isoformat() if observed_as_of else 'UNAVAILABLE'}\n"
        "ADJUSTED DAILY BARS"
    )
    return frame.drop(columns=["_chart_key"])


def render_discovery(
    *,
    configure_page: bool = True,
    settings: Settings | None = None,
    snapshot: CatalogSnapshot | None = None,
) -> None:
    if snapshot is None:
        preserve_catalog_controls()
    if configure_page:
        st.set_page_config(page_title="Discovery", page_icon="📊", layout="wide")
    initialize_theme()
    st.html(_DISCOVERY_HEADER_STYLE)
    with st.container(key="discovery_header"):
        heading_column, date_column, refresh_column, theme_column = st.columns(
            (4, 3, 3, 2), vertical_alignment="bottom"
        )
        with heading_column:
            st.title("Discovery")
        with theme_column:
            dark_mode = bool(st.session_state.setdefault("dark_mode", False))
            with st.container(key="theme_action"):
                st.button(
                    "Switch to light mode" if dark_mode else "Switch to dark mode",
                    icon=":material/light_mode:" if dark_mode else ":material/dark_mode:",
                    key="dark_mode_button",
                    type="tertiary",
                    on_click=toggle_dark_mode,
                )
    apply_theme()

    settings = settings or load_settings()
    if snapshot is None:
        catalog_loading = st.empty()
        catalog_loading.info("Loading reviewed catalog...")
        try:
            snapshot = load_catalog_snapshot(settings.catalog_manifest_path)
        except (CatalogError, OSError, ValueError) as error:
            clear_catalog_selections()
            st.error(f"Active catalog is unavailable or invalid: {error}")
            return
        finally:
            catalog_loading.empty()
    regions = tuple(region for region in snapshot.release.regions if region.status == "active")
    if not regions:
        _clear_region_descendants()
        st.info("The catalog has no active reviewed regions.")
        return

    region_ids = tuple(region.region_id for region in regions)
    default_region = "US" if "US" in region_ids else region_ids[0]
    if st.session_state.get(_REGION_KEY) not in region_ids:
        _clear_region_descendants()
        st.session_state[_REGION_KEY] = default_region
    if len(region_ids) > 1:
        selected_region_id = st.selectbox(
            "Region",
            options=region_ids,
            key=_REGION_KEY,
            format_func=lambda key: next(
                region.name for region in regions if region.region_id == key
            ),
            on_change=_clear_region_descendants,
        )
    else:
        selected_region_id = next(iter(region_ids))

    market_today = datetime.now(ZoneInfo("America/New_York")).date()
    with date_column:
        date_key = _PREFIX + "as_of"
        if date_key not in st.session_state:
            st.session_state[date_key] = market_today
        requested_as_of = (
            st.date_input("As of", value=None, max_value=market_today, key=date_key) or market_today
        )
    with refresh_column:
        force_refresh = st.button("Refresh data", use_container_width=True)
    try:
        scope = snapshot.scope_on(selected_region_id, requested_as_of)
        nodes = snapshot.active_nodes(scope, requested_as_of)
    except CatalogError as error:
        _clear_region_descendants()
        st.info(f"No reviewed classification is available for this region and date: {error}")
        return
    sectors = tuple(node for node in nodes if node.node_type == "sector")
    if not sectors:
        _clear_region_descendants()
        st.info("This region has no active sectors in its reviewed classification.")
        return
    override_store = IndustryEtfOverrideStore(settings.industry_etf_overrides_path)
    try:
        override_entries = override_store.load()
    except (OSError, ValueError) as error:
        st.error(f"Cannot load user-set industry ETFs: {error}")
        return
    valid_sector_ids = tuple(sector.sector_id for sector in sectors)
    if st.session_state.get(_SECTOR_KEY) not in (*valid_sector_ids, None):
        _clear_industry_descendants()
        st.session_state.pop(_SECTOR_KEY, None)
        st.warning("The saved sector selection is no longer available and was cleared.")
    sector_names = {sector.sector_id: sector.name for sector in sectors}
    selected_sector_id = st.session_state.get(_SECTOR_KEY)

    render_industry_etf_overrides(
        override_store,
        scope=scope,
        nodes=nodes,
        sector_id=selected_sector_id,
        as_of=latest_completed_us_session(requested_as_of),
        entries=override_entries,
    )

    industries = tuple(
        node
        for node in nodes
        if node.node_type in ("industry", "sub_industry") and node.sector_id == selected_sector_id
    )
    industry_names = {
        industry.node_id: industry_path_label(industry, nodes) for industry in industries
    }
    selected_industry_id: str | None = None
    if selected_sector_id:
        industry_ids = tuple(industry.node_id for industry in industries)
        if st.session_state.get(_INDUSTRY_KEY) not in (*industry_ids, None):
            _clear_industry_descendants()
            st.warning("The saved industry selection is no longer available and was cleared.")
        if not industry_ids:
            _render_breadcrumbs(
                region_id=selected_region_id,
                sector_name=sector_names[selected_sector_id],
            )
            st.info("The selected sector has no active industries.")
            return
        selected_industry_id = st.session_state.get(_INDUSTRY_KEY)

    stock_label = None
    if selected_industry_id is not None:
        stock_id = st.session_state.get(_STOCK_KEY)
        if isinstance(stock_id, str):
            member = next(
                (
                    member
                    for member in snapshot.members(scope, selected_industry_id, requested_as_of)
                    if member.instrument_id == stock_id
                ),
                None,
            )
            if member is not None:
                stock_label = _stock_label(member, requested_as_of)
    period_column = None
    basis_column = None
    if stock_label is None:
        is_entity_tape = selected_industry_id is None
        st.html(
            _ENTITY_PERFORMANCE_CONTROL_STYLE if is_entity_tape else _CONTAINED_STOCKS_CONTROL_STYLE
        )
        controls_key = (
            "entity_performance_controls" if is_entity_tape else "contained_stocks_controls"
        )
        with st.container(key=controls_key):
            if is_entity_tape:
                breadcrumb_column, period_column, basis_column = st.columns((2, 2, 2))
            else:
                breadcrumb_column, period_column = st.columns((2, 2))
        with breadcrumb_column:
            _render_breadcrumbs(
                region_id=selected_region_id,
                sector_name=sector_names[selected_sector_id]
                if selected_sector_id is not None else None,
                industry_name=industry_names[selected_industry_id]
                if selected_industry_id is not None else None,
            )
    else:
        _render_breadcrumbs(
            region_id=selected_region_id,
            sector_name=sector_names[selected_sector_id]
            if selected_sector_id is not None else None,
            industry_name=industry_names[selected_industry_id]
            if selected_industry_id is not None else None,
            stock_label=stock_label,
        )

    selected_entities = (
        tuple((industry.node_id, industry_names[industry.node_id]) for industry in industries)
        if selected_sector_id
        else tuple((sector.sector_id, sector.name) for sector in sectors)
    )
    representations = (
        load_entity_representations(
            snapshot,
            scope=scope,
            entity_type="sector",
            entity_ids=tuple(entity_id for entity_id, _ in selected_entities),
            as_of=requested_as_of,
        )
        if selected_sector_id is None
        else ()
    )
    reviewed_representations = (
        load_industry_representations(
            snapshot,
            scope=scope,
            entity_ids=tuple(entity_id for entity_id, _ in selected_entities),
            as_of=requested_as_of,
        )
        if selected_sector_id is not None
        else ()
    )
    visible_representations = (*representations, *reviewed_representations)
    reviewed_by_id: dict[str, Representation] = {
        item.node_id: item for item in visible_representations
    }
    if selected_sector_id is not None:
        entity_names = dict(selected_entities)
        for entry in override_entries:
            if (
                entry.scope == scope
                and entry.node_id in entity_names
                and entry.effective_from <= requested_as_of
            ):
                reviewed_by_id[entry.node_id] = UserEtfRepresentation(
                    node_id=entry.node_id,
                    name=entity_names[entry.node_id],
                    symbol=entry.symbol,
                    effective_from=entry.effective_from,
                )
    visible_representations = tuple(reviewed_by_id.values())
    representation_by_id = {
        item.node_id: item.symbol
        for item in visible_representations
        if item.symbol is not None and not item.invalid_reason
    }
    representation_symbols = (
        tuple(
            dict.fromkeys(
                (
                    *representation_by_id.values(),
                    *(
                        symbol
                        for item in visible_representations
                        if not item.invalid_reason
                        for symbol in item.symbols
                    ),
                )
            )
        )
        if selected_industry_id is None
        else ()
    )
    for purpose in ("sp500_comparison", "market_sentiment"):
        try:
            snapshot.benchmark(selected_region_id, purpose, requested_as_of)
        except CatalogError as error:
            st.warning(f"Missing catalog benchmark for {purpose}: {error}")
    loading_host = st.empty()
    with loading_host.container():
        if selected_industry_id is None:
            render_loading_rows(
                entity_loading_rows(
                    selected_entities,
                    reviewed_by_id,
                    label="Sector" if selected_sector_id is None else "Industry",
                ),
                label="ETF and representation data",
            )
        else:
            st.info("Loading market context for the selected industry.")
    discovery_loaded = False
    try:
        with st.spinner("Loading yfinance market data..."):
            discovery, history = load_discovery(
                settings.source_cache_path,
                requested_as_of,
                snapshot=snapshot,
                scope=scope,
                sector_ids=tuple(entity_id for entity_id, _ in selected_entities)
                if selected_sector_id is None
                else (),
                representation_symbols=representation_symbols,
                force_refresh=force_refresh,
                retry_limit=settings.retry_limit,
                settings=settings,
                allow_user_overrides=any(
                    isinstance(item, UserEtfRepresentation) for item in visible_representations
                ),
            )
        discovery_loaded = True
    except PermissionError as error:
        st.error(f"Market data access was denied: {error}")
        st.info(
            "Check COMPANY_EVIDENCE_ROOT and file permissions. The evidence store must contain "
            "a current, reviewed yfinance price-source assessment permitting collection, "
            "normalized retention, display, and derived use. A trusted operator can record "
            "reviewed permissions with company-evidence-admin review-source."
        )
        return
    except (OSError, RuntimeError, ValueError) as error:
        st.error("Live yfinance market data could not be loaded; no fallback data is displayed.")
        st.exception(error)
        return
    finally:
        if not discovery_loaded:
            loading_host.empty()
    observed = discovery.benchmark_as_of
    if observed != latest_completed_us_session(requested_as_of):
        st.warning(
            "The latest completed benchmark session is unavailable; "
            "results are stale or insufficient."
        )
    is_entity_tape = selected_industry_id is None
    performance_mode = "Absolute"
    if (
        is_entity_tape
        and _PERFORMANCE_BASIS_KEY not in st.session_state
        and _PERFORMANCE_BASIS_STATE_KEY in st.session_state
    ):
        st.session_state[_PERFORMANCE_BASIS_KEY] = st.session_state[
            _PERFORMANCE_BASIS_STATE_KEY
        ]
    elif not is_entity_tape and _PERFORMANCE_BASIS_KEY in st.session_state:
        st.session_state[_PERFORMANCE_BASIS_STATE_KEY] = st.session_state[
            _PERFORMANCE_BASIS_KEY
        ]
    thumbnail_periods = ("1w", "1m", "3m", "6m", "1y")
    thumbnail_period = st.session_state.get(_PREFIX + "thumbnail_period", "3m")
    if thumbnail_period not in thumbnail_periods:
        thumbnail_period = "3m"
    if period_column is not None:
        with period_column:
            thumbnail_period = st.segmented_control(
                "Thumbnail period",
                options=list(thumbnail_periods),
                default="3m",
                selection_mode="single",
                key=_PREFIX + "thumbnail_period",
            )
    if basis_column is not None:
        with basis_column:
            performance_mode = st.segmented_control(
                "Performance basis",
                options=["Absolute", "vs S&P 500"],
                default="Absolute",
                selection_mode="single",
                key=_PERFORMANCE_BASIS_KEY,
            )
            st.session_state[_PERFORMANCE_BASIS_STATE_KEY] = performance_mode or "Absolute"
    period_offsets = {
        "1w": pd.DateOffset(weeks=1),
        "1m": pd.DateOffset(months=1),
        "3m": pd.DateOffset(months=3),
        "6m": pd.DateOffset(months=6),
        "1y": pd.DateOffset(years=1),
    }
    preview_start = (
        pd.Timestamp(requested_as_of) - period_offsets[thumbnail_period or "3m"]
    ).date()
    if selected_sector_id is None:
        try:
            benchmark_history = history.get(
                discovery.comparison_symbol or "", pd.DataFrame(columns=["close"])
            )
            frame = _build_entity_tape(
                entity_rows=selected_entities,
                label="Sector",
                representation_by_id=representation_by_id,
                history=history,
                benchmark=benchmark_history.get("close", pd.Series(dtype="float64")),
                requested_as_of=requested_as_of,
                observed_as_of=observed,
                performance_mode=performance_mode or "Absolute",
                preview_start=preview_start,
                reviewed_by_id=reviewed_by_id,
            )
            render_chart_tape(
                frame, key=_PREFIX + "sector_tape", on_select=_select_sector_from_tape
            )
        finally:
            loading_host.empty()
    elif selected_industry_id is None:
        try:
            benchmark_history = history.get(
                discovery.comparison_symbol or "", pd.DataFrame(columns=["close"])
            )
            frame = _build_entity_tape(
                entity_rows=selected_entities,
                label="Industry",
                representation_by_id=representation_by_id,
                history=history,
                benchmark=benchmark_history.get("close", pd.Series(dtype="float64")),
                requested_as_of=requested_as_of,
                observed_as_of=observed,
                performance_mode=performance_mode or "Absolute",
                preview_start=preview_start,
                reviewed_by_id=reviewed_by_id,
            )
            if _INDUSTRY_FILTER_KEY not in st.session_state:
                st.session_state[_INDUSTRY_FILTER_KEY] = st.session_state.get(
                    _INDUSTRY_FILTER_STATE_KEY, ["Above 50 SMA", "Volume spike"]
                )
            industry_filters = st.multiselect(
                "Industry filters", _INDUSTRY_FILTERS, key=_INDUSTRY_FILTER_KEY,
                on_change=_remember_filters,
                args=(_INDUSTRY_FILTER_KEY, _INDUSTRY_FILTER_STATE_KEY),
                help=(
                    "All selected conditions must match. Volume spike means at least 2× the "
                    "preceding 20-session average within the last five sessions."
                ),
            )
            if industry_filters:
                matches: list[bool] = []
                for entity_id in frame["Node ID"]:
                    representation = reviewed_by_id.get(str(entity_id))
                    symbol = representation.symbol if representation else None
                    matches.append(
                        bool(
                            representation
                            and representation.kind == "etf"
                            and symbol
                            and _matches_technical_filters(
                                history.get(symbol),
                                entity_id=str(entity_id),
                                industry_id=str(entity_id),
                                as_of=requested_as_of,
                                selected=industry_filters,
                            )
                        )
                    )
                frame = frame.loc[matches].reset_index(drop=True)
                if frame.empty:
                    st.info("No industries match the selected filters with available current data.")
            render_chart_tape(
                frame, key=_PREFIX + "industry_tape", on_select=_select_industry_from_tape
            )
        finally:
            loading_host.empty()
    else:
        try:
            _render_member_tape(
                snapshot=snapshot,
                scope=scope,
                settings=settings,
                region_id=selected_region_id,
                revision=snapshot.catalog_revision,
                requested_as_of=requested_as_of,
                industry_id=selected_industry_id,
                force_refresh=force_refresh,
                preview_start=preview_start,
                loading_host=loading_host,
            )
        finally:
            loading_host.empty()

    if selected_industry_id is None:
        st.caption(
            f"SOURCE YFINANCE · REQUESTED {requested_as_of.isoformat()} · "
            f"OBSERVED {observed.isoformat() if observed else 'UNAVAILABLE'} · ADJUSTED DAILY BARS"
        )


if __name__ == "__main__":
    render_discovery()
