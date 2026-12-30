# Stocks Speckit

A Streamlit application for exploring US market leadership by sector and industry.

## Status

The current app reads the checked-in, locally published US catalog and fetches live
market observations from yfinance when requested. A separately deployable
`market-structure` service and persistent observation cache are being implemented
([Feature 013](specs/013-market-structure-service/spec.md)). They are **not ready to
run**. The app does not yet consume that service.

The bundled catalog at [`data/catalog-us-etf-clusters/`](data/catalog-us-etf-clusters/)
is a **partial US-listed research universe**, not a complete market database or an
official GICS classification. It contains 10,695 retained NYSE/NASDAQ records, 116
hierarchy nodes, 11 sector ETFs and 19 custom ETF exposure clusters, reviewed from
source records dated 2026-10-30/31. The custom clusters are not official industries
or ETF holdings. Uncovered groups remain explicit; consult the catalog's coverage
description before interpreting results.

## Prepare and run locally

### 1. Install

Requirements: Python 3.12 and [uv](https://docs.astral.sh/uv/).

From the repository root:

```bash
uv sync --all-packages
```

### 2. Prepare or update a reviewed catalog

The repository includes a reviewed default catalog, so no catalog setup is needed
for the initial run. To update or replace it, prepare a new release directory
containing a manifest and its registered CSV/JSONL artifacts. Include reviewed
US region/classification metadata, hierarchy, stock memberships/listings, ETF
listings/mappings, benchmarks, and governance/audit records. Do not invent
approvals or infer classifications from company names or provider labels.

The [catalog file contract](specs/010-manifest-csv-catalogs/contracts/catalog-files.md)
defines the CSV fields and validation rules. First validate your candidate:

```bash
uv run market-catalog validate-catalog \
  --release-manifest /absolute/path/to/your-release/manifest.json
```

After reviewing validation, publish the candidate as a new immutable release.
Read the current `release_id` from
[`CURRENT.json`](data/catalog-us-etf-clusters/CURRENT.json) and supply it as
`--expected-release` (use `none` only when creating an empty store):

```bash
uv run market-catalog activate-catalog \
  --manifest data/catalog-us-etf-clusters/CURRENT.json \
  --release-manifest /absolute/path/to/your-release/manifest.json \
  --expected-release CURRENT_RELEASE_ID
```

Activation revalidates and copies the registered inputs into an immutable release.
Do not edit files under published releases. Commit the new `CURRENT.json` and release
files together. See the
[catalog CLI guide](specs/010-manifest-csv-catalogs/quickstart.md) for lifecycle
details.

### 3. Start the app

```bash
uv run streamlit run streamlit_app.py
```

Open the local URL printed by Streamlit. The runner defaults to
`data/catalog-us-etf-clusters/CURRENT.json`. To use another entry, set
`MARKET_CATALOG_MANIFEST_PATH`, for example:

```bash
MARKET_CATALOG_MANIFEST_PATH=/absolute/path/to/CURRENT.json \
  uv run streamlit run streamlit_app.py

MARKET_CATALOG_MANIFEST_PATH=data/catalog-us-etf-clusters/CURRENT.json \
  uv run streamlit run streamlit_app.py

```

The app initially follows the browser's light or dark color-scheme preference,
which normally reflects the operating system setting. Use the theme button in
Discovery to override it for the current session.



The app has **Discovery**, **Industry Deep-Dive**, and **Yahoo Classification
Preview** tabs. Discovery loads the selected catalog scope's daily market data from
yfinance on page load and refresh;
the provider needs no API key. The first run may therefore require an internet
connection. Stop the app with Ctrl-C in the terminal.

If yfinance returns an inconsistent OHLC bar, its open, high and low are treated
as unavailable and logged; the reported close and volume remain available.
Technical calculations requiring the missing values will not use that bar.

In Discovery, select a sector and industry to browse its stocks. The stock list
shows 20 per page by default; choose 50, 100, or All, and use Previous and Next
to navigate when no stock filters are active. List charts load for the visible page,
so All may take longer. Returning from a stock's detail retains the current page
and page size.

Choose **Sort stocks by** to order the entire industry by market cap or the
company Quality, Growth or Cash flow pillars. Select **Load next 25 fundamentals**
to request evidence explicitly, up to 25 companies per click; repeat for larger
industries. Values not yet loaded or unavailable remain last in either direction.
Financial evidence is currently requested only for today's UTC date, and market
cap sorting requires a same-day USD observation. The three pillar values are each
the company-detail pillar's earned points divided by its nominal budget, scaled
to 100; they are not the table's separate peer Total Score. Their available input
coverage can differ, so compare the detail evidence and dates before drawing
conclusions. Filtered results use the same order. Reviewed issuer bindings and
yfinance financial-source permissions for collection, normalized retention,
display and derived use are required; failures are listed and can be retried.

Selected stock details and approved industry ETF details show a separate **Technical score**.
It awards 50 points for a recent breakout from an industry-relative consolidation window,
25 for recent volume at least twice its preceding average, and 25 for a rising SMA50.
Longer qualifying windows break ties; they add no points. Historical windows use all
eligible members of the selected industry and need at least five valid peers. In Find a
stock, choose an industry when multiple reviewed memberships apply. Basket representations
without comparable price and volume history and unavailable, stale or unauthorized evidence
do not produce a total. A current reviewed yfinance price-source assessment must permit
collection, normalized retention, display and derived use. The stock table's Total Score
remains unavailable. The technical score is historical screening evidence, not a prediction.

Industry filters use the displayed ETF representation; stock filters scan all
members and show matching stocks in a scrollable table without pagination.
Matches appear as batches finish, alongside counts of unavailable and failed data.
Select a row to open its chart and company evidence. Select multiple conditions to
require all of them.
Stock details include links to Yahoo Finance and, for supported unambiguous US
listings, TradingView, Finviz and Winston Daily. External sites may use different
symbols, lack coverage, or require an account; their data is not imported by these links.
US stock details also link to SEC EDGAR, House and Senate disclosures, and
Quiver's congressional-trading site for manual investigation. Quiver opens the
selected stock when its US ticker is unambiguous; the government sites require
manual searches. These links do
not load buyer or seller lists. Form 4, congressional and 13F reports have
reporting delays; 13F records describe reported holdings at quarter end, not
real-time institutional trades.
For a possible future integration, [Quiver's data-access documentation](https://api.quiverquant.com/docs/plans-and-access)
lists congressional disclosures, Form 4 insider transactions and institutional
13F holdings on different subscription tiers. Plan, display, retention and
commercial-use rights need review before any integration. yfinance documents
[insider transactions](https://ranaroussi.github.io/yfinance/reference/api/yfinance.Ticker.insider_transactions.html)
and [institutional holders](https://ranaroussi.github.io/yfinance/reference/api/yfinance.Ticker.institutional_holders.html),
but coverage, timeliness and permitted use need separate verification.

The stock detail summarizes quality, growth and cash-flow fundamentals by reporting
period. Unavailable inputs remain unavailable rather than becoming zero; year-over-year
growth needs comparable prior-year quarters. Current financial evidence requires a
reviewed issuer binding and approved yfinance financial-source permissions. Failures
are shown with a retry option; historical views use retained eligible evidence.
Consider valuation, liquidity and debt, share dilution, and input completeness in
addition to profitability, growth and cash flow; their significance varies by
industry and should not be reduced to a single score. See the [CFA Institute's
financial analysis overview](https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/financial-analysis-techniques).

The company profile can display a current yfinance business description, including
when a historical date is selected. It is labeled with its retrieval time and is
not historical evidence. The selected listing and issuer must be currently reviewed,
and the yfinance financial-source review must explicitly include the
`business-description` structured capability and permit collection, display,
normalized retention and raw retention. The company-evidence `review-source` command
accepts `--structured-capability business-description` and the corresponding
`--permission` options; record them only after reviewing the provider's actual terms.
If rights or identity cannot be verified, the description is unavailable.
By default, industries must be above the 50 SMA and have a volume spike; stocks
must be above the 50 SMA. These filters can be changed or cleared.
Above 50 SMA compares the latest completed close with its 50-session average;
50 SMA rising compares that average with five sessions earlier. Volume spike
requires at least twice the preceding 20-session average in one of the latest
five sessions. Breakout requires the latest close to exceed the preceding
20-session closing high. Missing, stale, or noncomparable data does not match;
industry baskets cannot be filtered without comparable representation data.
Enabling stock filters loads the selected chart period plus moving-average warm-up,
with a minimum of 120 days, for the selected industry's members. The provider still
limits batch sizes, so a first scan of a large industry may take time.

In Discovery, select a sector, then expand **Set an industry ETF**. Select an industry
or sub-industry in that sector, enter a Yahoo Finance ticker and effective date,
and select **Save ETF**. Select
**Remove user-set ETF** to return to the catalog mapping. User-set mappings are
stored locally in `data/industry-etf-overrides.json` (configure the path with
`INDUSTRY_ETF_OVERRIDES_PATH`) and survive app restarts. They apply only to the
same region and classification version and only from the selected date onward.
They override the catalog representation in the industry tape but do not change
the catalog or stock memberships. A `USER SET` label identifies them: neither
the ticker's ETF identity nor its suitability has been reviewed by the app. A
missing or invalid Yahoo ticker will show unavailable market data.

Price-source permission checks are currently disabled for review. Market-data requests
can proceed without a reviewed assessment, including after a review is revoked; the app
logs a warning and stores these cache entries separately from reviewed entries. This
does not grant provider rights. See the [price review instructions](specs/019-detail-score-reading/quickstart.md#recording-reviewed-price-permissions)
for the intended review process.

Sector performance and Industry momentum add `1 day` before `1 week`; all six horizons are
independently available. Daily returns use exact consecutive completed US trading sessions,
never a calendar-day offset or older available pair. The selected basis applies without
silent Absolute fallback; ranking/snapshots retain their five-period contract.
See the [display contract](specs/016-add-daily-performance/contracts/daily-performance-ui.md)
for captions/layout. The approved `1 year` caption still displays as `12 months` in the app
until [T030](specs/016-add-daily-performance/tasks.md); phone/detail acceptance is also pending.

The **Yahoo Classification Preview** tab is separate from the reviewed catalog and
does not make network requests. To populate its local-only cache, run a bounded batch
from the repository root:

```bash
uv run market-yahoo-classifications --limit 25
```

Each invocation requests at most 25 uncached symbols by default; `--limit` accepts
1–100, and `--symbols A AA` can target specific active catalog symbols. Use
`--force` with either option to refresh cached entries. Yahoo responses are saved
under `.cache/yahoo-classifications.json` by default, outside Git. Missing provider
labels remain `Unknown`; failed requests are reported and do not replace cached data.
This is a current provider-label snapshot, not an official or historical taxonomy.
The [yfinance project](https://github.com/ranaroussi/yfinance) states that its API is
intended for personal use; keep the resulting cache local and do not commit it.

For a UI-only smoke test, you may point the app at the synthetic test manifest:

```bash
MARKET_CATALOG_MANIFEST_PATH="$PWD/tests/fixtures/catalogs/reviewed-us/manifest.json" \
  uv run streamlit run streamlit_app.py
```

This fixture is incomplete and synthetic. Do not use it to request live prices or as
a production catalog.

## Local configuration and data

The app loads `.env` if present. Catalog selection defaults to
`data/catalog-us-etf-clusters/CURRENT.json`; `MARKET_CATALOG_MANIFEST_PATH`
overrides that path. Copy `.env.example` to `.env` only if you want to configure
local paths or retry behavior; the example already selects the repository catalog.
`MARKET_DATA_CACHE_PATH` sets the local market-data cache (default
`.cache/market-data`), and `MARKET_DATA_SOURCE_CACHE_PATH` can set a separate source
cache (defaults to the same location). `MARKET_DATA_RETRY_LIMIT` defaults to `2` and accepts values from `0` to `2`.
`YAHOO_CLASSIFICATION_CACHE_PATH` sets the local Yahoo metadata cache (default
`.cache/yahoo-classifications.json`). These paths are local runtime data, not catalog
authority.

The published catalog is the tracked `data/catalog-us-etf-clusters/` release. Local company
evidence defaults to `data/company-evidence/`, snapshots to `data/snapshots/`, and the legacy
SQLite database to `data/market-universe.sqlite`; these local paths are Git-ignored. Existing
environment-variable and CLI path overrides still take precedence. No files are automatically
moved from the former `.data/` location: if older data is needed, stop the app, back it up and
explicitly migrate or configure the appropriate store after verifying its contents. Removed
data cannot be restored by changing the default; a missing price review must be re-established
through the reviewed price-permission procedure.

Do not commit `.env`, credentials, private data, local stores, or caches. Follow the
catalog publication procedure for reviewed release artifacts. yfinance is
the current runtime market-data provider and needs no key. The Massive adapter is
not enabled by the current app configuration.

## Current ownership

| Component | Responsibility |
|---|---|
| `market_leadership` | Streamlit UI, application logic, live acquisition, app caches |
| `market_data` | Shared domain models, validation, schemas, catalog and issuer-evidence stores |
| `market_data_tools` | Offline catalog and evidence administration |
| `market_structure` | Planned independent HTTP service; publication and serving are not implemented |

The app, shared library, and service/tools are separate workspace distributions.
Install all of them for development with `uv sync --all-packages`. The app imports
shared contracts, not the service or maintenance tools. To use the app's optional
legacy administration delegates, install the `maintenance` extra.

## Development checks

```bash
uv run ruff check src packages services tests
uv run pyright
uv run pytest -m "not live" -q
```

The live-marked tests are excluded by that pytest command to avoid external data
requests.

## Further reading

- [Developer guide to data structures and layering](docs/data-architecture.md)
- [Feature specifications](specs/README.md)
- [Market-structure service design and current implementation status](specs/013-market-structure-service/quickstart.md)
- [Catalog file format](specs/010-manifest-csv-catalogs/contracts/catalog-files.md)
- [Catalog administration commands](specs/010-manifest-csv-catalogs/contracts/catalog-cli.md)
