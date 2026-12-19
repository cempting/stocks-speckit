from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

from market_data.catalog import CatalogReader, CatalogSnapshot
from market_data.company_evidence import (
    CompanyEvidenceFiles,
    CompanyEvidenceStoreError,
)
from market_data.domain.catalog import Scope
from market_data.domain.company_evidence import (
    CompanyAssociation,
    CompanyEvidenceSnapshot,
    EvidenceMode,
)
from market_data.domain.fundamentals import (
    FundamentalBundle,
    FundamentalRequest,
    FundamentalScorecard,
    build_scorecard,
)
from market_leadership.application.discover_sectors import (
    DiscoveryResult,
    discover_sectors_from_snapshot,
)
from market_leadership.application.load_stock_history import (
    StockHistoryBatch,
    StockHistorySeries,
    load_stock_history,
    prepare_listing_history_window,
)
from market_leadership.application.load_stock_history import (
    load_selected_listing_history as acquire_selected_listing_history,
)
from market_leadership.application.ports import (
    DataPointRequest,
    MarketDataContext,
    PriceRequestContext,
    SnapshotReference,
)
from market_leadership.application.request_market_data import (
    RequestedMarketData,
    RequestMarketData,
)
from market_leadership.config import Settings, load_settings
from market_leadership.infrastructure.parquet_repository import ParquetSnapshotRepository
from market_leadership.infrastructure.snapshot_errors import IntegrityError, SchemaMismatch
from market_leadership.infrastructure.yfinance_fundamentals import (
    TickerFactory,
    read_fundamentals,
    ticker_factory,
)

STOCK_HISTORY_CACHE_SCHEMA_VERSION = 3


@st.cache_resource(show_spinner=False)
def _catalog_reader() -> CatalogReader:
    return CatalogReader()


def load_catalog_snapshot(entry_path: str | Path) -> CatalogSnapshot:
    # The reader verifies active file signatures, including ctime, before every reuse.
    return _catalog_reader().read(Path(entry_path))


@st.cache_data(show_spinner=False)
def _cached_snapshot_tables(
    _snapshot_root: str,
    snapshot_id: str,
    manifest_checksum: str,
) -> dict[str, pd.DataFrame]:
    repository = ParquetSnapshotRepository(_snapshot_root)
    reference = repository.reference(snapshot_id)
    if reference.manifest_checksum != manifest_checksum:
        raise IntegrityError(
            snapshot_id,
            "manifest",
            "manifest checksum changed while loading snapshot",
        )
    return repository.load(snapshot_id)


def load_snapshot_tables(
    snapshot_root: str | Path,
    snapshot_id: str,
    manifest_checksum: str,
) -> dict[str, pd.DataFrame]:
    return _cached_snapshot_tables(str(snapshot_root), snapshot_id, manifest_checksum)


def load_published_discovery(
    repository: ParquetSnapshotRepository,
    snapshot_root: str | Path,
    *,
    snapshot: CatalogSnapshot,
    scope: Scope,
) -> tuple[SnapshotReference, DiscoveryResult]:
    reference = repository.load_latest()
    if reference.ruleset_version != "daily-history-1" or reference.source_id is None:
        raise SchemaMismatch(
            reference.snapshot_id,
            "manifest",
            "latest snapshot must be a single-source daily-history input snapshot",
        )
    tables = load_snapshot_tables(snapshot_root, reference.snapshot_id, reference.manifest_checksum)
    return reference, discover_sectors_from_snapshot(
        tables,
        source_id=reference.source_id,
        as_of=reference.as_of,
        snapshot=snapshot,
        scope=scope,
    )


def clear_snapshot_cache() -> None:
    _cached_snapshot_tables.clear()


def refresh_market_data(
    request_use_case: RequestMarketData,
    request: DataPointRequest,
) -> RequestedMarketData:
    return request_use_case.execute(request, force=True)


@st.cache_data(ttl=3600, max_entries=256, show_spinner=False)
def _cached_fundamentals(
    request: FundamentalRequest,
    _factory: TickerFactory,
    _now: datetime,
) -> FundamentalBundle:
    return read_fundamentals(request, _factory, now=_now)


def load_fundamental_bundle(
    request: FundamentalRequest,
    *,
    _factory: TickerFactory = ticker_factory,
    now: datetime | None = None,
) -> FundamentalBundle:
    current = now or datetime.now(UTC)
    evidence = _cached_fundamentals(request, _factory, current)
    if (current - evidence.fetched_at).total_seconds() >= 3600:
        _cached_fundamentals.clear(request, _factory, current)
        evidence = _cached_fundamentals(request, _factory, current)
    return evidence


def refresh_fundamental_bundle(
    request: FundamentalRequest,
    *,
    _factory: TickerFactory = ticker_factory,
    now: datetime | None = None,
) -> FundamentalBundle:
    current = now or datetime.now(UTC)
    _cached_fundamentals.clear(request, _factory, current)
    return load_fundamental_bundle(request, _factory=_factory, now=current)


@st.cache_data(ttl=3600, max_entries=256, show_spinner=False)
def _cached_company_financial_bundle(
    request: FundamentalRequest,
    binding_fingerprint: str,
    assessment_fingerprint: str,
    source_ids: tuple[str, ...],
    as_of: date,
    mode: EvidenceMode,
    normalization_revision: str,
    schema_revision: str,
    _factory: TickerFactory,
    _now: datetime,
) -> FundamentalBundle:
    return read_fundamentals(request, _factory, now=_now)


def load_company_financial_bundle(
    request: FundamentalRequest,
    *,
    binding_fingerprint: str,
    assessment_fingerprint: str,
    source_ids: tuple[str, ...],
    as_of: date,
    mode: EvidenceMode,
    normalization_revision: str,
    schema_revision: str,
    refresh: bool = False,
    _factory: TickerFactory = ticker_factory,
    now: datetime | None = None,
) -> FundamentalBundle:
    current = now or datetime.now(UTC)
    key = (
        request,
        binding_fingerprint,
        assessment_fingerprint,
        source_ids,
        as_of,
        mode,
        normalization_revision,
        schema_revision,
        _factory,
        current,
    )
    if refresh:
        _cached_company_financial_bundle.clear(*key)
    evidence = _cached_company_financial_bundle(*key)
    if (current - evidence.fetched_at).total_seconds() >= 3600:
        _cached_company_financial_bundle.clear(*key)
        evidence = _cached_company_financial_bundle(*key)
    return evidence


@st.cache_data(ttl=86400, max_entries=512, show_spinner=False)
def _cached_company_snapshot(
    evidence_root: str,
    relative_path: str,
    content_sha256: str,
) -> CompanyEvidenceSnapshot:
    snapshot = CompanyEvidenceFiles(Path(evidence_root)).load_snapshot(relative_path)
    if snapshot.content_sha256 != content_sha256:
        raise CompanyEvidenceStoreError("Cached research reference does not match its snapshot")
    return snapshot


def load_cached_company_snapshot(
    evidence_root: str | Path,
    relative_path: str,
    content_sha256: str,
) -> CompanyEvidenceSnapshot:
    return _cached_company_snapshot(
        str(evidence_root), relative_path, content_sha256
    )


def clear_company_evidence_caches() -> None:
    _cached_company_financial_bundle.clear()
    _cached_company_snapshot.clear()


def _request_member_history(
    source_cache_path: str,
    symbols: tuple[str, ...],
    as_of: date,
    retry_limit: int,
    *,
    force_refresh: bool,
    context: tuple[MarketDataContext, ...],
    settings: Settings,
    lookback_days: int,
) -> StockHistoryBatch:
    from market_leadership.bootstrap import build_request_provider

    provider = build_request_provider(
        "yfinance",
        source_cache_path,
        retry_limit=retry_limit,
        settings=settings,
    )
    return load_stock_history(
        provider, symbols, as_of=as_of, force=force_refresh, context=context,
        lookback_days=lookback_days,
    )


class _HistoryCacheMiss(Exception):
    pass


@st.cache_data(ttl=3600, max_entries=4096, show_spinner=False)
def _cached_member_series(
    source_cache_path: str,
    symbol: str,
    as_of: date,
    retry_limit: int,
    cache_schema_version: int,
    context: MarketDataContext,
    lookback_days: int,
    _seed: tuple[str, StockHistorySeries] | None = None,
) -> tuple[str, StockHistorySeries]:
    del cache_schema_version, context, lookback_days
    # A missing entry raises instead of caching unavailable or incomplete evidence.
    if _seed is None:
        raise _HistoryCacheMiss
    return _seed


def load_member_history(
    source_cache_path: str,
    symbols: tuple[str, ...],
    as_of: date,
    *,
    retry_limit: int,
    force_refresh: bool = False,
    snapshot: CatalogSnapshot | None = None,
    settings: Settings | None = None,
    lookback_days: int = 550,
) -> StockHistoryBatch:
    if not symbols or len(set(symbols)) != len(symbols):
        raise ValueError("Stock history requires a nonempty, duplicate-free member set")
    if snapshot is None:
        raise ValueError("Current reviewed catalog context is required for member history")
    from market_leadership.bootstrap import resolve_price_contexts
    settings = settings or load_settings()
    contexts = resolve_price_contexts(
        settings, snapshot, symbols, provider_id="yfinance", as_of=as_of
    )
    context_by_symbol = dict(zip(symbols, contexts, strict=True))
    cached: dict[str, StockHistorySeries] = {}
    provider_id = "yfinance"
    for symbol in symbols:
        if force_refresh:
            _cached_member_series.clear(
                source_cache_path,
                symbol,
                as_of,
                retry_limit,
                STOCK_HISTORY_CACHE_SCHEMA_VERSION,
                context_by_symbol[symbol],
                lookback_days,
            )
            continue
        try:
            provider_id, cached[symbol] = _cached_member_series(
                source_cache_path,
                symbol,
                as_of,
                retry_limit,
                STOCK_HISTORY_CACHE_SCHEMA_VERSION,
                context_by_symbol[symbol],
                lookback_days,
            )
        except _HistoryCacheMiss:
            continue
    missing = tuple(symbol for symbol in symbols if symbol not in cached)
    if missing:
        batch = _request_member_history(
            source_cache_path,
            missing,
            as_of,
            retry_limit,
            force_refresh=force_refresh,
            context=tuple(context_by_symbol[symbol] for symbol in missing),
            settings=settings,
            lookback_days=lookback_days,
        )
        provider_id = batch.provider_id
        for item in batch.series:
            cached[item.symbol] = item
            if item.state == "available":
                _cached_member_series(
                    source_cache_path,
                    item.symbol,
                    as_of,
                    retry_limit,
                    STOCK_HISTORY_CACHE_SCHEMA_VERSION,
                    context_by_symbol[item.symbol],
                    lookback_days,
                    _seed=(provider_id, item),
                )
    return StockHistoryBatch(provider_id, as_of, tuple(cached[symbol] for symbol in symbols))


@st.cache_data(ttl=3600, max_entries=2048, show_spinner=False)
def _cached_selected_listing_history(
    source_cache_path: str,
    provider_id: str,
    association: CompanyAssociation,
    catalog_revision: str,
    as_of: date,
    lookback_days: int,
    require_primary: bool,
    retry_limit: int,
    eligible_start: date,
    eligible_end: date,
    cache_schema_version: int,
    context: MarketDataContext,
    _catalog: CatalogSnapshot,
    _seed: StockHistoryBatch | None = None,
) -> StockHistoryBatch:
    del (
        source_cache_path,
        provider_id,
        association,
        catalog_revision,
        as_of,
        lookback_days,
        require_primary,
        retry_limit,
        eligible_start,
        eligible_end,
        _catalog,
        cache_schema_version,
        context,
    )
    if _seed is None:
        raise _HistoryCacheMiss
    return _seed


def load_selected_listing_history(
    source_cache_path: str,
    catalog: CatalogSnapshot,
    association: CompanyAssociation,
    as_of: date,
    *,
    retry_limit: int,
    lookback_days: int = 550,
    require_primary: bool = True,
    force_refresh: bool = False,
    settings: Settings | None = None,
) -> StockHistoryBatch:
    from market_leadership.bootstrap import resolve_price_contexts

    settings = settings or load_settings()
    window, reason = prepare_listing_history_window(
        catalog,
        association,
        as_of=as_of,
        lookback_days=lookback_days,
        require_primary=require_primary,
    )
    if window is None:
        return StockHistoryBatch(
            association.provider_id,
            as_of,
            (
                StockHistorySeries(
                    association.provider_symbol,
                    pd.DataFrame(columns=["close", "volume"], dtype="float64"),
                    None,
                    "unavailable",
                    reason,
                    unverifiable_intervals=(
                        (as_of - timedelta(days=lookback_days), as_of),
                    ),
                ),
            ),
        )
    contexts = resolve_price_contexts(
        settings, catalog, (association.provider_symbol,),
        provider_id=association.provider_id, as_of=as_of,
    )
    if (
        not isinstance(contexts[0], PriceRequestContext)
        or contexts[0].listing.listing_id != association.listing_id
    ):
        raise ValueError("Price listing does not match the reviewed issuer association")
    key = (
        source_cache_path,
        association.provider_id,
        association,
        catalog.catalog_revision,
        as_of,
        lookback_days,
        require_primary,
        retry_limit,
        window.eligible_start,
        window.eligible_end,
        STOCK_HISTORY_CACHE_SCHEMA_VERSION,
        contexts[0],
    )
    if force_refresh:
        _cached_selected_listing_history.clear(*key)
    else:
        try:
            return _cached_selected_listing_history(*key, _catalog=catalog)
        except _HistoryCacheMiss:
            pass
    from market_leadership.bootstrap import build_request_provider

    provider = build_request_provider(
        association.provider_id,
        source_cache_path,
        retry_limit=retry_limit,
        settings=settings,
    )
    result = acquire_selected_listing_history(
        provider,
        catalog,
        association,
        as_of=as_of,
        lookback_days=lookback_days,
        require_primary=require_primary,
        force=force_refresh,
        context=contexts,
    )
    series = result.series[0]
    if series.state == "available":
        _cached_selected_listing_history(*key, _catalog=catalog, _seed=result)
    return result


@st.cache_data(max_entries=256, show_spinner=False)
def cached_scorecard(bundle: FundamentalBundle, history_window: int = 8) -> FundamentalScorecard:
    return build_scorecard(bundle, history_window)
