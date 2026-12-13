# Data architecture for developers

This guide describes the current implementation, with daily stock-price history as
the main example. It separates existing behavior from planned work; it is not a
proposal to replace the data layer.

## The short version

The app combines two different kinds of data:

- **Reviewed reference data** describes the market universe: instruments, listings,
  classifications, memberships and related evidence. It comes from a local catalog
  and evidence store; it is not created by a price download.
- **Market observations** are prices, volume and other provider data. The current
  runtime provider is yfinance. Observations are requested, validated and cached
  separately from the reviewed catalog.

The resulting data is used by application workflows, domain calculations and the
Streamlit UI. A price symbol on its own is not enough to establish the identity or
permitted use of a listing.

## Layers and ownership

| Layer | Main location | Responsibility |
| --- | --- | --- |
| UI | [`src/market_leadership/ui/`](../src/market_leadership/ui/) | Renders workflows and maintains Streamlit caches. |
| Application | [`src/market_leadership/application/`](../src/market_leadership/application/) | Coordinates requests, listing eligibility, session dates and use cases. |
| Domain and shared contracts | [`packages/market-data/src/market_data/`](../packages/market-data/src/market_data/) | Defines catalog and evidence models, schemas and calculations such as consolidation. |
| Infrastructure | [`src/market_leadership/infrastructure/`](../src/market_leadership/infrastructure/) | Implements providers, validation, persistent caches and snapshot storage. |
| Composition | [`bootstrap.py`](../src/market_leadership/bootstrap.py) and [`config.py`](../src/market_leadership/config.py) | Builds the configured objects and loads runtime settings. |
| Maintenance and planned service | [`services/market-structure/`](../services/market-structure/) | Contains offline maintenance tools and the foundation for a separate service. |

These are responsibility boundaries, not perfectly isolated Python packages: some
application modules currently import infrastructure components directly. The root
application, shared `market-data` package and `market-structure` service/tools are
separate workspace distributions.

## Daily history: a typical request

The following is a simplified path for stock history. Other workflows can call the
request service directly or use published snapshots.

```text
Streamlit workflow
  -> UI history loader and optional Streamlit cache
  -> resolve reviewed listing and price-source context
  -> application history loader
  -> RequestedDailyHistoryProvider / RequestMarketData
       -> choose provider and resolve the completed US session
       -> validate current listing, catalog revision and source permissions
       -> persistent source cache
            -> cache hit: return previously stored canonical history
            -> cache miss: yfinance download -> canonical validation -> cache
  -> StockHistoryBatch / StockHistorySeries
  -> domain calculations and UI
```

In more detail:

1. The UI loads a `CatalogSnapshot` using
   [`ui/cache.py`](../src/market_leadership/ui/cache.py). For member history it
   resolves a `PriceRequestContext` per symbol. The selected-listing path also checks
   the issuer association and the eligible history window.
2. [`load_stock_history.py`](../src/market_leadership/application/load_stock_history.py)
   calls the provider and converts responses into history-series results. A selected
   listing may have an explicitly reported interval for which continuity cannot be
   verified.
3. [`request_market_data.py`](../src/market_leadership/application/request_market_data.py)
   accepts daily-history requests, selects a provider and adjusts the US end date to
   the latest completed exchange session. Its price authority checks current catalog
   identity and reviewed source permissions.
4. [`market_data_cache.py`](../src/market_leadership/infrastructure/market_data_cache.py)
   validates authority, looks for a fresh matching entry and calls the upstream
   provider on a miss. It rechecks authority around cache reuse and acquisition.
5. [`yfinance_provider.py`](../src/market_leadership/infrastructure/yfinance_provider.py)
   downloads adjusted daily data and hands it to
   [`provider_validation.py`](../src/market_leadership/infrastructure/provider_validation.py)
   for canonicalization. The adapter converts the inclusive requested end date to
   yfinance's exclusive end date. It normalizes symbols, uses batches of at most
   five, serializes downloads in this process and passes a 10-second timeout. Eligible
   automatic retries use bounded delays and respect observable `Retry-After` headers.

The request service has provider-selection abstractions, but
[`load_settings()`](../src/market_leadership/config.py) currently configures only
`yfinance`. The Massive adapter exists but is not enabled by current app settings.

## Important data structures

### Reference and identity data

- **`CatalogSnapshot`**: the reviewed market catalog used to resolve listings,
  classifications and memberships. See
  [`market_data/catalog.py`](../packages/market-data/src/market_data/catalog.py).
- **`CompanyAssociation`**: a reviewed connection between a listing and an issuer.
  Selected issuer-bound history uses it to constrain the verified date window.
- **`PriceRequestContext`**: a listing, catalog mapping revision, source assessment
  and intended uses. Its validation checks current identity and permissions. It is
  defined in [`ports.py`](../src/market_leadership/application/ports.py).

### Price requests and responses

- **`DataPointRequest`** describes the requested data point, market, symbols,
  frequency, date range, currency and return basis.
- **`RequestedMarketData`** contains a `dict[str, pd.DataFrame]` keyed by symbol,
  the selected provider, alternatives and the selection reason.
- **`StockHistoryBatch`** contains the provider ID, requested as-of date and a tuple
  of **`StockHistorySeries`** objects. Each series includes the symbol, DataFrame,
  last observed date, state, reason, price/volume states and any unverifiable
  intervals. An unavailable or insufficient series is not the same as a successful
  complete series.
- **`HistoryOutcome`** is an adapter-level per-symbol result returned by
  `YFinanceProvider.fetch_daily_history_outcomes()`. It separates available history
  from ambiguous empty responses and explicit errors. The existing app request and
  cache paths still use the DataFrame-returning provider interface; this outcome API
  is not yet wired into those paths, so it does not yet provide end-to-end partial
  batch recovery.

The first two types are defined in
[`ports.py`](../src/market_leadership/application/ports.py) and
[`request_market_data.py`](../src/market_leadership/application/request_market_data.py);
the history result types are in
[`load_stock_history.py`](../src/market_leadership/application/load_stock_history.py).

### A canonical daily-history frame

For a nonempty canonical response, each symbol's DataFrame has a sorted, normalized,
timezone-naive `DatetimeIndex` named `date`. The required columns are `close` and
`volume`; `open`, `high`, `low` and `split_ratio` are included when available.
Canonicalization rejects duplicate dates, invalid close/volume values and inconsistent
complete OHLC bars. It also clips rows to the requested inclusive date range.

Some metadata travels separately from the columns in `DataFrame.attrs`, including
`source_id`, `available_on`, `adjusted_ohlc`, `volume_comparable` and, on cached or
acquired data where applicable, `retrieved_at`. History processing can also add
`history_truncated`. These values are not all guaranteed to be present on every
frame, particularly empty or incomplete responses. Preserve and validate them when
transforming frames; do not infer adjusted OHLC or comparable volume from column
names alone.

For example, the consolidation detector in
[`consolidation.py`](../packages/market-data/src/market_data/domain/consolidation.py)
requires adjusted OHLC evidence, a datetime index and an industry median before it
can evaluate a window. Missing evidence is reported as insufficient rather than
invented.

## Storage and caches

| Store | Contents and role | Lifetime / configuration |
| --- | --- | --- |
| Published catalog | Reviewed reference data, selected through a manifest. | Default: `data/catalog-us-etf-clusters/CURRENT.json`; override with `MARKET_CATALOG_MANIFEST_PATH`. Published releases are immutable. |
| Company evidence store | Reviewed associations, source assessments and stored evidence. | Default `data/company-evidence`, configurable with `COMPANY_EVIDENCE_ROOT`; local data is Git-ignored. |
| Source price cache | Persisted daily-history records and metadata, partitioned by provider and request fingerprint. | Default `.cache/market-data`; `MARKET_DATA_SOURCE_CACHE_PATH` can override it. Freshness is one hour. |
| Streamlit caches | In-process cached results for catalog readers, history, fundamentals and snapshot tables. | Cache behavior varies by function; member and selected-listing history use a one-hour TTL. |
| Snapshot repository | Explicitly published, immutable Parquet tables and manifests used by snapshot workflows. | Default `data/snapshots`, configurable with `MARKET_LEADERSHIP_SNAPSHOT_DIR`. |

The `data/` directory holds both the tracked, reviewed catalog and ignored local stores; do
not commit evidence, snapshots, databases, credentials or validation releases. The former
`.data/` root is not automatically scanned or migrated. Explicit overrides can still point
elsewhere; back up and deliberately migrate any older stores rather than assuming they were
copied or that deleted assessments can be recovered.

The persistent price cache key includes the normalized request and listing/permission
context. It only publishes a fetched batch when every requested history is nonempty
and reaches the requested end session. A forced refresh bypasses the ordinary cache
lookup; it does not bypass current identity checks. Price-source permission checks are
currently disabled for review, including for cached and forced requests. See the
[app setup notes](../README.md) for the resulting limitations. Streamlit history caches
only seed available results, not unavailable or incomplete results.

Snapshots are distinct from the source cache. The daily input snapshot builder in
[`build_snapshot.py`](../src/market_leadership/application/build_snapshot.py)
requires complete coverage through the required session and records source and
retrieval information. [`parquet_repository.py`](../src/market_leadership/infrastructure/parquet_repository.py)
stores and validates snapshot manifests and tables.

## Other data paths

- **Fundamentals and company evidence** have separate requests, models, provider
  adapters and caches. Start with
  [`load_company_evidence.py`](../src/market_leadership/application/load_company_evidence.py)
  and [`yfinance_fundamentals.py`](../src/market_leadership/infrastructure/yfinance_fundamentals.py).
- **Yahoo classification preview** uses its own local cache and is not the reviewed
  catalog. See [`yahoo_classifications.py`](../src/market_leadership/infrastructure/yahoo_classifications.py).
- **Market-structure service:** its separate publication/HTTP service and planned
  observation-cache cutover are not ready to run; the current app does not consume
  the service. See its [implementation status](../specs/013-market-structure-service/quickstart.md).

## Where to start when changing behavior

| Change | Start here |
| --- | --- |
| Provider download or response shape | [`yfinance_provider.py`](../src/market_leadership/infrastructure/yfinance_provider.py) and [`provider_validation.py`](../src/market_leadership/infrastructure/provider_validation.py) |
| Identity or price-use authorization | [`request_market_data.py`](../src/market_leadership/application/request_market_data.py) and [`ports.py`](../src/market_leadership/application/ports.py) |
| Persistent cache or freshness | [`market_data_cache.py`](../src/market_leadership/infrastructure/market_data_cache.py) |
| UI history caching | [`ui/cache.py`](../src/market_leadership/ui/cache.py) |
| Listing history, availability or continuity | [`load_stock_history.py`](../src/market_leadership/application/load_stock_history.py) |
| Price calculations | [`market_data/domain/`](../packages/market-data/src/market_data/domain/) |

Useful focused checks, run from the repository root:

```bash
uv run pyright
uv run pytest tests/unit/test_load_stock_history.py \
  tests/unit/infrastructure/test_market_data_cache.py \
  tests/unit/infrastructure/test_market_data_providers.py \
  tests/contract/test_market_data_provider.py -q
```

Select the tests relevant to the change; the [README](../README.md) lists the
broader development checks. Preserve the existing permission, identity, date and
missing-data behavior when simplifying a layer unless a behavior change is explicitly
intended and tested.
