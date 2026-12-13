# Quickstart: Sector-to-Stock Explorer

## 2026-12-13 Stock pagination validation

Prerequisites: Python 3.12 and the existing `uv` environment. Run from the repository
root. Implement the test cases before implementation and verify that they fail against
the current all-members renderer for the intended missing-pagination reasons.

Pre-implementation red phase: the initial three AppTests failed as expected: the
page-size and next-page widgets did not exist, and a controlled catalog requested 21
verified symbols instead of limiting the initial batch to 20. The initial fixture
mistakenly placed its last row in another industry; that fixture was corrected after
the application edit, so the complete pre-implementation gate remains open. These
observations use the isolated provider, not live data.

```bash
uv run --no-sync pytest -q tests/app/test_sector_stock_explorer.py \
  tests/app/test_discovery.py tests/app/test_stock_detail.py tests/app/test_stock_lookup.py \
  tests/unit/ui/test_progressive_tape.py
uv run --no-sync ruff check src packages services tests
uv run --no-sync pyright
uv run --no-sync pytest -m "not live" -q
```

Use controlled reviewed catalogs and a recording provider, with at least 121 distinct
members and a mixture of verified listings and unresolved placeholders. Test the
[pagination contract](contracts/progressive-discovery.md#stock-list-pagination-planned)
and [state model](data-model.md#2026-12-13-stock-pagination-view-model):

1. Default to 20; verify counts, first/last page and range summaries, boundaries, and
   complete nonduplicated membership across pages. Check 0, 1, 20, 21, 50, 100 and 121
   members, including an incomplete last page. `All` displays every member with no cap.
2. At 121 members, page 3 of 20 begins at the 41st member; switch to 50 and verify page 1
   contains that same member. Exercise transitions to/from `100` and `All`, and verify
   ordinary reruns and page changes do not reset the size. Change industry/date, shrink a
   membership, and verify reset or clamping and full-membership identity revalidation.
3. Select a verified stock and an unresolved placeholder from later pages; confirm the
   correct stable instrument opens, its existing evidence/placeholder state remains
   accurate, and return preserves the valid page, size, date and thumbnail period. Check
   that changing parents clears invalid descendant selection.
4. Record actual list chart-history and verified-window request symbols: they must be
   eligible members of the visible page only, with no placeholder request. Visit another
   page, revisit a warmed page, refresh, and test a controlled provider failure/retry;
   verify cache reuse and explicit errors. Treat existing benchmark, detail and other
   non-chart evidence calls separately rather than counting them as list chart requests.
   Do not claim that pagination alone fixes the separate feature 021 scoring discrepancy.
5. Confirm Find a stock retains its existing query, identity/listing selection and detail
   behavior. Confirm sector and industry lists do not gain pagination controls.

In a real browser, record actual results and gaps at 1440px and 390px, including page
size, previous/next and detail-return flows, keyboard and touch interaction, page/range
text, chart readability, and local table scrolling. Verify no clipped controls or
page-level horizontal overflow. Check long labels, dark/light themes, empty results and
a failed chart load. The planned checks are not evidence that pagination is implemented.

### Execution evidence

- The controlled catalog was checked with 0, 1, 20, 21, 50, 100 and 121 members.
  AppTests verified full ordered coverage, all page sizes, first-visible anchoring,
  date reset, actual membership shrink/clamping, later-page verified and placeholder
  detail, and revalidation after the selected member was removed.
- Recorded list requests covered the visible eligible symbols only. Tests checked
  placeholder exclusion, loading rows, warmed-page return, overlap, visible-page
  refresh, and an explicit batch failure followed by a successful retry. These
  observations do not cover benchmark, selected-detail or non-chart evidence calls.
- The focused app/component suite passed 236 tests before the last additional targeted
  cases; those additional cases also passed separately.
- Final offline CI: 1,591 tests passed, one live test deselected, 12 dependency
  deprecation warnings; Ruff and Pyright passed and all three wheels built. An earlier
  full run overlapped edits to Python tests and produced Streamlit source-inspection
  errors; rerunning after edits stopped passed.
- A loopback-only browser fixture showed 1–20 of 121 at 1440px, page 2 and a verified
  stock detail/return, and 40 chart visualizations. At 390px it showed page 2, then
  page 3 in dark mode; changing 20 to 50 retained the first previously visible member.
  Enter activated Next, and a separate touch-emulated phone session tapped Next.
  Document width matched viewport width at both widths in the observed states.
  The empty-industry state was displayed; the 390px industry tape scrolled locally
  from 0 to 174px with no page-wide overflow.
- Browser acceptance remains incomplete: long labels, a browser-observed failed chart
  load and retry, comprehensive light/dark viewport combinations, and the full chart
  and stock-table interaction matrix were not verified. An attempt to stage the
  controlled browser failure timed out before confirming the hold. Do not mark the
  browser matrix or the earlier T059 layout gate complete.

## 2026-12-13 Discovery layout validation

Follow the [navigation contract](contracts/progressive-discovery.md)
and [view model](data-model.md#2026-12-13-discovery-navigation-view-model).

Prerequisites: Python 3.12 and the existing `uv` environment. Run from the repository root.
Automated tests use controlled catalog/provider fixtures and do not require live data:

```bash
uv run --no-sync pytest -q tests/app/test_sector_stock_explorer.py \
  tests/app/test_market_selection.py tests/app/test_discovery.py tests/app/test_stock_detail.py \
  tests/app/test_progressive_tabs.py
uv run --no-sync ruff check src packages services tests
uv run --no-sync pyright
```

Before implementation, add or revise focused tests and confirm they fail against the old
layout. After implementation they must pass, including assertions for slash-separated
selected levels, ancestor callbacks and state, no list headings, correct control visibility,
source-after-list order, empty and error states, and no extra provider calls on normal reruns.

Run the app with `uv run --no-sync streamlit run streamlit_app.py` using an appropriate
reviewed catalog and permitted market data. In an actual browser, record results and any
gaps for:

1. At 1440px, sector and industry lists show breadcrumb, thumbnail period and performance
   basis in one row; the stock list shows breadcrumb and thumbnail period without a basis
   selector. No redundant list headings are shown. The entity-list source caption appears
   after the list.
2. Select sector, industry and a stock; verify each path component and slash separator,
   use every ancestor action, and confirm valid date, period, basis and loaded context are
   preserved. Stock detail retains its existing control and disclosure behavior.
3. At 390px and the 640/641px boundary, exercise long names and both themes. Confirm that
   wrapped/stacked path and controls remain readable, keyboard- and touch-operable, with no
   clipping, overlap or page-level horizontal scrolling. Tables may scroll locally.
4. Verify empty sectors/industries, unavailable observations and a controlled failed load;
   warnings and errors remain visible, and provenance is not fabricated. Viewport changes
   and unchanged reruns do not add market-data requests.

### Recorded validation

- Before the layout implementation, eight selected regression cases failed as expected
  because of the old list headings, the `US sectors` breadcrumb and source placement.
- On 2026-12-13, an offline Streamlit browser fixture was checked at 1440, 390, 640
  and 641 CSS pixels, in light and dark themes, at sector, industry, stock-list and
  stock-detail stages. Typical labels and controls fit on one row at 1440px and
  reflowed at narrow widths without page-level horizontal overflow or clipped buttons.
  Sector and industry price/volume charts were visually inspected at desktop size,
  and the sector chart at 390px. At 390px, the table displayed a swipe/Tab hint; its
  horizontal scroll position was moved from 0 to 174px programmatically while the
  document remained 390px wide.
- Mobile touch navigation covered sector to an empty industry and sector to industry
  to stock; keyboard Enter returned from stock detail and the empty list. A controlled
  provider failure displayed the live-data error. Automated tests checked source
  placement, unavailable observed dates, stale warnings and unchanged-rerun reuse of
  the production price cache with controlled provider data.
- Limitations: the long unbroken breadcrumb label was injected into the rendered DOM
  at 390px rather than loaded from a catalog; full long-label coverage across the
  matrix, an empty-sector browser scenario, physical swipe/Tab table scrolling, and
  browser-level production-cache request reuse remain unverified. The fixture provider
  itself is not cached, so its rerun call counts are not proof of production reuse.
- A controlled 100-sector Streamlit `AppTest` run used the production price cache and
  a deterministic upstream provider. For 20 alternating thumbnail-period changes,
  median was 1.339s, nearest-rank p95 was **1.780s**, maximum was 1.819s, and there
  were zero additional upstream calls after warming the cache. This measures server
  test interactions, not end-to-end browser rendering or live-network latency.
- The final focused suite passed 158 tests; Ruff and Pyright passed. The full offline
  suite passed 1,572 tests with one deselected before the final cache regression test
  was added; that additional test passed in the final focused suite.
- Follow-up responsive check: at 1440, 1024, 900, 768 and 641 CSS pixels, sector
  and industry breadcrumbs and both controls occupied one row, and stock-list
  breadcrumbs shared a row with the thumbnail control. At 640 and 390 pixels the
  controls stacked; no navigation buttons were clipped and the page did not scroll
  horizontally in these fixture checks. Breadcrumb text may wrap within its column.

The existing guide below is historical; do not run its legacy database setup for this change.

> **2026-10-31 — pre-cutover guide:** Database setup/import examples and old test outcomes
> below describe implemented legacy behavior. [Feature 010](../010-manifest-csv-catalogs/spec.md)
> targets file-only catalog/review records and one manifest-backed regional stock CSV/hierarchy
> release. Preserve these steps as operational/migration references; they do not activate the
> future file release or prove cutover. Do not modify user-owned data as part of specification alignment.

## Prerequisites

- Python 3.12 and the repository's `uv` environment.
- For deterministic tests: temporary SQLite databases, reviewed sample CSV/JSON inputs, and
  injected market/fundamental providers. No live credentials or network access are required.
- For manual checks: a reviewed US source file. Candidate inputs are in
  `~/Documents/learn/invest_screener/sector_rotation/ticker_universes/`. Its NYSE/Nasdaq files
  represent exchange-listing candidates; S&P/Russell files are overlapping index lists, not
  complete additional exchanges. Do not assume coverage or rights have been approved. Live
  refresh stays disabled until the application's provider passes review.
- The current default local database lives under `data/`, where local databases are ignored by git. No
  `STOCK_MEMBERSHIP_CATALOG` environment variable is required.

## Initialize and populate the database

Initialize the schema:

```bash
uv run python -m market_leadership.universe_admin init
```

Validate a reviewed local listing file before importing it:

```bash
uv run python -m market_leadership.universe_admin validate \
  --region US \
  --exchange NASDAQ \
  --classification <reviewed-classification-id> \
  --source-id <reviewed-source-id> \
  <path-to-reviewed-listings.csv>
```

Import only after validation reports no blocking issues:

```bash
uv run python -m market_leadership.universe_admin import \
  --region US \
  --exchange NASDAQ \
  --classification <reviewed-classification-id> \
  --source-id <reviewed-source-id> \
  --coverage <reviewed-coverage-description> \
  --approval-reference <review-id> \
  <path-to-reviewed-listings.csv>
```

Repeat for other reviewed exchange files. The input's `Ticker`, `Name`, `Sector`, and `Industry`
fields are mapped to stable stock/listing/membership records; source and exchange metadata are
provided explicitly. Invalid symbols and unresolved conflicts are reported and never silently
selected by source priority. Blank or sentinel classification values (such as `undefined`), and
incomplete sector/industry pairs, are retained as unclassified; the import summary counts them and
region coverage remains partial. An unresolved placeholder is retained without requesting live
market data. Live refresh is run only through the approved source contract; its differences cannot
overwrite locally reviewed classifications.

The local CSVs are candidate inputs, not evidence that the full US region is covered. Record
coverage and rights in the source review before treating the region as complete.

Validation uses the selected `--database` read-only to detect conflicts with existing reviewed
identities and memberships; a missing database does not prevent file validation. Import
quarantines each conflicting row without leaving orphan stocks or classification records. An
all-rejected file changes only its audit records, not the published hierarchy, coverage, or
revision. Matching reviewed rows can resolve placeholders and add classification without
downgrading previously accepted states.

Coverage descriptions combine contributing reviewed sources. A chart-only import adds its
limited scope alongside exchange coverage, rather than replacing it. The next accepted import
also reconstructs contributing sources from existing regional provenance; it does not certify
complete regional coverage.

### Existing databases and import replay

Schema version 1 remains supported; no database rebuild is required. New import-run
fingerprints persist a digest of the review/import context as well as the file hash.
Replaying the same file requires the original region, classification, source, approval,
coverage, and exchange arguments and returns the original diagnostics with zero inserted rows.

Legacy runs storing only a raw file hash cannot prove their original context and are rejected
on replay with actionable guidance. After reviewing the input and provenance again, use a new
source ID; existing records and audit history are retained. This also applies to legacy
second-exchange imports under an existing classification. Do not remove historical runs to
bypass the check.

Coverage recovery uses surviving regional listing, membership, classification, and
representation provenance. Historical scope with no surviving provenance cannot be recovered
automatically. Future combined-source history is stored under the existing metadata key
`regional_reviewed_coverage:{region_id}` without a schema migration.

## Add reviewed chart representations

Discovery only requests price history for representations recorded in the database. Import a
reviewed primary listing first, then map it to its reviewed sector or industry. For example, with
the default IDs generated from classification `GICS`:

```bash
uv run python -m market_leadership.universe_admin represent \
  --region US \
  --classification GICS \
  --entity-type sector \
  --entity-id gics-technology \
  --exchange NYSE \
  --symbol <reviewed-representation-ticker> \
  --source-id <reviewed-source-id> \
  --approval-reference <matching-review-id> \
  --effective-from 2020-01-01
```

The source and approval reference must match a reviewed local import, and the listing must be
active, verified, and primary. This command records chart representation only; it does not add
stock membership. Do not copy proxy symbols from old application constants without reviewing
their coverage and display rights.

If every sector displays "Chart representation unavailable", the listing import succeeded but
sector chart mappings have not been configured. Import a separate reviewed file containing the
ETF primary listings (without sector/industry membership), then use `represent` for each sector.
For a reviewed Select Sector ETF setup, the explicit mappings are:

| Sector | Chart symbol (NYSEARCA) |
|--------|------------------------|
| Communication Services | XLC |
| Consumer Discretionary | XLY |
| Consumer Staples | XLP |
| Energy | XLE |
| Financials | XLF |
| Health Care | XLV |
| Industrials | XLI |
| Information Technology | XLK |
| Materials | XLB |
| Real Estate | XLRE |
| Utilities | XLU |

These are ETF proxy returns, not returns aggregated from the imported member stocks. Keep the
ETF listings unclassified so they do not become industry constituents. Their import reports
`committed_partial` (exit code 2) because they intentionally have no membership; check that all
11 rows were accepted with zero conflicts before recording the representations. Set
`--effective-from` to the reviewed mapping start date. Use the same `--database` path for both
commands and set `MARKET_UNIVERSE_DATABASE_PATH` to that path when starting the app.

Sector and industry performance cells use a per-period gain/loss color scale (green for gains,
red for losses, neutral for zero) alongside the chart previews. Returns display as percentages
with two decimal places; missing returns display as "Unavailable" without a gain/loss color.
Price and volume thumbnails use an 84-pixel plot height across sector, industry, and stock tapes.
Use **Thumbnail period** beside the tape heading to select `1w`, `1m`, `3m` (default), `6m`, or
`1y`, measured back from the selected as-of date. Both thumbnails use the same calendar window;
the 50-session SMA is calculated before cropping so shorter windows retain their moving average.
The selection persists when navigating between sector, industry, and stock tapes, and does not
change the return columns or stock-detail chart. **Performance basis** sits to the right of the
heading and switches return columns between absolute and benchmark-relative outcomes.

Unavailable or incomplete member histories remain retryable. Successful members are reused
independently, and Refresh replaces only the matching symbols/date/request cache entries.
Independently usable price or volume stays visible when its sibling series is insufficient;
short price histories explicitly disclose an insufficient 50-session SMA in that chart cell.
The stock tape/detail does not request hidden industry proxies or financial-score cohorts.
Opening stock detail starts selected-company evidence under 021.

## Focused automated validation

Run the new feature tests after their implementation tasks are complete:

```bash
uv run pytest \
  tests/unit/domain/test_stock_chart.py \
  tests/unit/ui/test_progressive_tape.py \
  tests/unit/ui/test_sector_chart.py \
  tests/unit/infrastructure/test_region_database.py \
  tests/unit/infrastructure/test_universe_import.py \
  tests/integration/test_region_discovery.py \
  tests/integration/test_universe_admin.py \
  tests/integration/test_stock_evidence.py \
  tests/app/test_sector_stock_explorer.py \
  tests/app/test_stock_detail.py -q
```

Expected outcomes:

- Database and import cases prove that a rejected input leaves the last valid database unchanged,
  active members are returned exactly once, multiple listings remain attached to one security,
  and unresolved placeholders make no market-data requests.
- Retained technical domain cases cover applicable calculations and insufficient evidence;
  financial score formulas are superseded by 021.
- Tape cases prove that only the correct hierarchy stage is visible and all active members are
  accounted for; each has a row-specific price thumbnail with a 50-session average and an
  adjacent volume thumbnail using green/up, red/down, and neutral/unchanged-or-unknown bars.
- Provider tests prove that price requests are limited to the active view and that table
  rendering does not start a financial cohort load. Selected-stock company evidence follows 021.
- App cases prove row-specific chart previews, stable stock detail identity, error/insufficiency
  disclosures, and return to the prior valid selection context.

Run focused style and type checks:

```bash
uv run ruff check src/market_leadership tests
uv run pyright
```

After focused checks pass, run the full non-live regression suite:

```bash
uv run pytest -m "not live"
```

## Manual end-to-end check

Start the app:

```bash
uv run streamlit run streamlit_app.py
```

For the target design, use a validated reviewed catalog and deterministic market/company
fixtures. The database commands earlier in this pre-cutover guide remain historical.

1. Validate a reviewed catalog candidate. Confirm an invalid candidate cannot replace the last
   valid release; do not activate or modify user-owned data for this check.
2. Open Discovery with no sector selected. Confirm the US sector tape is the only tape and that
   each row has adjacent price and volume thumbnails.
3. Select a sector. Confirm it is replaced by only that sector's industry tape; verify its chart
   thumbnails match each row's own history.
4. Select an industry. Confirm the stock tape contains every active catalog member exactly once,
   including unresolved placeholders and explicit unavailable states for members without valid
   history.
5. In all three tapes, verify price thumbnails include the 50-session average when sufficient
   history exists, volume thumbnails are immediately adjacent, and volume bars are green for
   higher closes, red for lower closes, and neutral for unchanged/unknown direction. Verify the
   legend does not imply verified buyer/seller activity.
6. Confirm the five-column stock tape includes ticker/name, CAP Type and Total Score, with
   Total Score unavailable and no financial-score acquisition from table rendering.
7. Open a stock detail view. Confirm its identity, price/volume chart, 50- and 150-session
   averages or explicit insufficiency, and independently loaded company evidence under 021.
8. Return to Discovery. Confirm the region, sector, and industry selections remain. Change the sector and
   confirm no stale industry, stock, chart, or company evidence is shown.
9. Exercise missing catalog authority, stale membership, empty industry, unresolved placeholder,
   invalid import, live-source classification conflict, per-stock history failure, and partial
   company-evidence acquisition. Confirm each failure is visible and independent valid rows remain usable.
10. Confirm live membership refresh stays blocked with an explicit explanation until a source has
    passed coverage, terms, taxonomy, and display-rights review.

Live provider runs are optional and cannot replace deterministic evidence for empty, partial,
stale, invalid, or insufficient cases.

## Convergence preservation evidence (2026-10-30)

Browser verification used a fresh temporary server, a temporary reviewed-format database with
all 11 explicit ETF mappings, and an injected deterministic provider. Synthetic evidence was
prominently labeled; no user database was rebuilt and no live-data permission was inferred.

At a 1920x1080 viewport:

- The heading, period, and basis controls shared the same top coordinate, with left positions
  80, 672, and 1264 pixels respectively. The two root tabs remained Discovery and Industry
  Deep-Dive.
- All 22 separate price/volume plots measured exactly 84 pixels high. The first pair was
  adjacent at the same vertical coordinate.
- All 55 return cells retained colored two-decimal percentages. Selecting a different preview
  period left the return-cell contents unchanged.
- Each period was selected and its rendered price-path point count matched the inclusive
  synthetic calendar window:

  | Period | Points | Charts | Plot height | App exceptions |
  |--------|-------:|-------:|------------:|---------------:|
  | 1w | 6 | 22 | 84 px | 0 |
  | 1m | 23 | 22 | 84 px | 0 |
  | 3m | 67 | 22 | 84 px | 0 |
  | 6m | 132 | 22 | 84 px | 0 |
  | 1y | 262 | 22 | 84 px | 0 |

These are deterministic UI observations, not live coverage or user-study measurements. The
temporary server is stopped after verification.

Final automated quality gates passed: **455 non-live tests**, with one live test deselected,
Ruff, strict Pyright, and `git diff --check`. The root-app missing-database cases used an
explicitly absent test database path; populated user databases were left unchanged.
Twelve existing dependency deprecation warnings remain.
