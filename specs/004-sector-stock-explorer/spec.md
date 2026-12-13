# Feature Specification: Live Discovery and Sector-to-Stock Explorer

**Feature Branch**: `004-sector-stock-explorer`

**Created**: 2026-10-30

**Status**: Consolidated requirements; implemented presentation baseline recorded 2026-10-30,
not a claim that catalog cutover or feature 012 migration is complete

**Updated**: 2026-11-02 (absorbs feature 003; reconciles later presentation and catalog authority)

**Consolidates**: [003: Industry momentum and live interface](../003-industry-momentum-table/spec.md).
Its original requirement IDs and success criteria are mapped there; this document is the sole
active specification for that merged scope.

**Input**: User description: "Show progressive sector, industry, and stock tapes with chart
thumbnails and a detailed stock view; add a 50-simple moveing average to price thumbnails and an
adjacent, separate volume-chart column with directional green and red bars."

Original feature description: "1. when no sector is selected, the app show the sector tape
2. if a sector is selected the app shows the industries tape, the sector tape is no longer shown
3. if an indiustry is selected the app shows the stocks tape of all contained stocks in the industrs
4. the sector performce shall contain a thumbnails of the aector chart at the first column
5. the industry momentum shall contain a thumbnails of the industry chart at the first column
6. the contained stocks view shows a thumbnail chart, ticker, name, price, score
7. the user may click on a stock and the will jump into a detailed stock view page
8. the detailed stock view page contains chart (price, volume, 50MA, 150MA) scoreboard , further things to come"

## Catalog Revision Authority

The [feature 010 specification](../010-manifest-csv-catalogs/spec.md) replaces the database
decision below: one manifest registers file-only catalog/review sources, one stock CSV per
region references exact industries, and the reviewed hierarchy supplies sector and optional
sub-industry relationships. Sector, industry, sub-industry, and benchmark listings are reviewed
file records, not fixed instrument lists. Earlier SQL schemas/commands describe pre-cutover
implementation and migration inputs, not the future runtime authority.

Preserve the accepted chart/control baseline. [Feature 006](../006-stock-table-columns/spec.md)
owns the five-column stock comparison and Total Score; [feature 008](../008-industry-representation-tools/spec.md)
owns exact ETF/basket evidence. [Feature 001](../001-market-leadership-screener/spec.md) owns
technical criteria. [021](../021-company-evidence-reset/spec.md) supersedes company scoring,
the financial matrix and company-specific source-rights gates, without adding root tabs.

[Feature 012](../012-stock-industry-memberships/spec.md) separately defines the versioned custom
multi-industry revision, nested descendant rollups, contextual peers, listing/issuer continuity,
and identity/listing safeguards for lookup of retained unassigned stocks. Feature
[015](../015-dedicated-stock-lookup/spec.md) owns the dedicated lookup and detail/history
workflow. Feature 012 supersedes earlier single-assignment and fixed-depth assumptions only
through its reviewed migration; it does not make old GICS approvals applicable to a custom
scheme automatically. This consolidation does not activate that migration.

Discovery selects one sector and one industry progressively. Entity tapes have six returns,
with `1 day` before `1 week`; [016](../016-add-daily-performance/spec.md) owns daily evidence,
display captions, responsive layout and non-hover details. Its task ledger distinguishes
implemented behavior from pending caption/phone acceptance. Thumbnail options and ranking
defaults are unchanged; removed multi-sector/period/direction controls are not restored.
Sector and industry evidence appear at their respective stages, not simultaneously.
Missing coverage stays explicit; no complete hierarchy or suitable ETF is inferred.

Existing plans, tasks, research, checklists, data models, and contracts retain their original
implementation evidence. Before further execution, reconcile them with this specification and
the [authority map](../README.md); consolidation does not reopen tasks or verify implementation.

## Clarifications

### Session 2026-12-13: Stock-list pagination

- Paginate only the Discovery industry stock list. The separate Find a stock identity
  dropdown, sector and industry tapes, and stock-detail controls are outside this change.
- Offer `20`, `50`, `100`, and `All` stocks per page, defaulting to `20`. `All` means the
  complete eligible list, without a hidden cap.
- Load member-stock chart history only for the visible page. Preserve existing benchmark,
  entity, selected-detail and non-chart evidence behavior; pagination does not redefine
  financial scoring or company-evidence requirements.
- When changing page size, keep the first previously visible stock on the new page. Keep
  the chosen size during the session, reset the page when the active industry context
  changes, and return to the same valid page after closing stock detail.

### Pagination acceptance requirements

- **FR-P01**: Display each deduplicated effective industry member exactly once across all
  pages in the existing stable instrument-ID order. Earlier requirements that the tape
  contains *all* available members mean all members are reachable across pages, not that
  they must be rendered simultaneously.
- **FR-P02**: Provide labeled, keyboard- and touch-operable page-size and previous/next
  controls, an accurate page and item-range/total indication, and disabled boundary actions.
  For an empty list show the existing empty state without a misleading page or range; for
  `All`, show all members on a single page.
- **FR-P03**: Preserve the first visible item's position within the newly selected page
  after a size change. Clamp invalid page indices after membership changes; never duplicate,
  skip, or select a different instrument because a page-local row index changed.
- **FR-P04**: Request and render stock chart/loading rows for the current page only. No
  unverified placeholder may cause a price request. On page navigation reuse valid
  per-symbol cached history, preserve retry/failure disclosures, and never fabricate data.
  Stock detail loads the selected stock under the existing detail contract, independently
  of page-local indices.
- **FR-P05**: Preserve the selected date, thumbnail period, breadcrumb navigation, detail
  identity, and valid page and page-size state through ordinary reruns and a detail return.
  New region, classification, industry, or requested date resets the page to the first;
  retaining the chosen size is session-local. A changed catalog/membership clamps the page
  and revalidates the selected identity against the full eligible membership.
- **FR-P06**: Keep pagination operable without clipping or page-level horizontal scrolling
  at 1440px and 390px. The stock tape's existing local scrolling and evidence access remain
  intact. Pagination widgets are not rendered on sector/industry lists or stock detail.

These are planned requirements, not evidence of implementation. They amend FR-003 and the
all-members-visible wording in User Story 1 only as necessary to permit pagination; the
full membership, stable identity, placeholder, and reviewed-coverage requirements remain.

### Session 2026-12-13

- The Discovery path is shown as `region / sector / industry / stock`, containing only
  selected levels. The path identifies the active list without a separate list heading.
- On list views, put the existing thumbnail-period and, where already offered,
  performance-basis controls alongside the path. Do not introduce a basis control for the
  stock list. Stock-detail control visibility and other detail behavior remain unchanged.
- Move the existing shared source disclosure to the bottom of the applicable list, without
  hiding warnings, errors, per-row evidence, or changing the information disclosed.
- The single-line layout applies when space permits; on phones the path and controls may
  wrap or stack without clipping, overlapping, or requiring page-level horizontal scrolling.
  This approved amendment supersedes the earlier heading/control placement in FR-025 and
  feature 016 FR-012/SC-008, but not their control, data, or interaction semantics.

### Session 2026-10-30

The database and alternate-taxonomy decisions below are historical inputs superseded by 010
and, for the explicitly versioned membership revision, 012.

- Q: What should the spec define as the fix when an industry is selected but no stock membership catalog is configured? → A: Maintain a database and tooling to create and populate region, sector, industry, and stock records; start with the US region while allowing future regions with classifications that do not use GICS, and make membership filterable by sector and industry.
- Q: How should the data-management tooling populate and refresh the initial US region? → A: Support both reviewed local-file imports and refreshes from one approved live source, and assess the existing local sector-rotation resources as a candidate for initial data.
- Q: How should the existing US ticker lists be represented when seeding the database? → A: Treat US as one region, combine its stock records across exchanges, and retain each exchange as a listing of the stock rather than a separate universe.
- Q: How should the app choose among separate named US universes before sector and industry filtering? → A: Scope discovery by region instead of named index universes; the initial US region includes stocks listed across its exchanges.
- Q: What should the data-management tooling do when local files and the approved live source disagree about a stock's region, sector, or industry? → A: Treat reviewed local files as authoritative for those classifications and report live-source differences without overwriting them.

### Accepted presentation baseline (2026-10-30)

The current Sector performance implementation is the accepted baseline, not a redesign proposal.
Future implementation, task generation, and refactoring MUST preserve FR-025-FR-032 unless the
user explicitly approves a change and the affected specification, plan, contract, tasks, and
regression evidence are updated together. Ordinary changes in market values, freshness status,
reviewed mappings, and source coverage remain expected. This reconciliation updates the existing
feature artifacts only; it does not request application changes or a new feature.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Explore Market Leadership by Hierarchy (Priority: P1)

As an investor, I want the discovery view to show sectors first, then industries for my selected
sector, then the sector's stocks for my selected industry within a region, so I can move from
broad performance to individual opportunities without unrelated levels competing for attention.

**Why this priority**: The ordered views are the core discovery journey and define what users see
at each point in their exploration.

**Independent Test**: Provide a region with sectors, industries, and member stocks; verify the
visible tape and its rows at each selection state, including that changing a parent removes stale
child selections.

**Acceptance Scenarios**:

1. **Given** no sector is selected, **When** the user opens discovery, **Then** the sector
   performance tape is visible and the industry and stock tapes are not.
2. **Given** a sector is selected, **When** discovery updates, **Then** its industry momentum tape
   replaces the sector tape, contains only industries belonging to that sector, and the stock tape
   is not visible until an industry is selected.
3. **Given** an industry is selected, **When** discovery updates, **Then** the contained-stocks
   tape replaces the industry tape and includes all available stocks belonging to that industry.
4. **Given** a selected sector or industry changes, **When** the dependent view updates, **Then**
   selections that do not belong to the new parent are cleared and no stale rows remain visible.
5. **Given** the US region contains stock records associated with industries, **When** the user
   selects an industry, **Then** the stock tape includes every stock associated with that
   industry in the region and excludes stocks from other industries or regions.
6. **Given** more than one region is available, **When** the user selects a region, **Then** all
   sector, industry, and stock results are limited to that region.
7. **Given** reviewed local files contain multiple exchange listings for one security, **When**
   those files are validated and activated, **Then** the regional stock CSV retains one
   instrument identity with its distinct
   listings and industry filtering returns that stock only once.
8. **Given** an imported member has no verified tradable listing, **When** the user selects its
   industry, **Then** the stock remains identifiable as an unresolved placeholder and no live
   market-data request is made for it.
9. **Given** a live refresh disagrees with locally reviewed classification or membership,
   **When** the refresh completes, **Then** it reports the difference without overwriting the
   local values.
10. **Given** the manifest or required US catalog sources are missing, invalid, or unreviewed,
    **When** the user opens Discovery, **Then** the app explains source validation, activation,
    or migration setup rather than reporting a valid empty industry, initializing SQLite,
    or asking for a separate `STOCK_MEMBERSHIP_CATALOG`.
11. **Given** two local source files disagree about the same stock's classification or
    membership, **When** the import is validated, **Then** the discrepancy is reported and the
    importer does not silently select one source's value.
12. **Given** the selected region's reviewed source data is partial or unverified, **When**
    Discovery is displayed, **Then** its coverage status is visible and the app does not claim the
    results include all stocks in that region.
13. **Given** a reviewed regional stock row references an industry and optional sub-industry,
    **When** sector/industry filtering runs, **Then** exact reviewed parent references and effective
    dates determine inclusion without name-based joins or repeated sector authority on stock rows.
14. **Given** a release change spans membership, hierarchy, and representations, **When**
    activation fails, **Then** no partial release is visible and the prior activated release is
    unchanged; edits invalidating active source identity are explicitly reported.

### User Story 2 - Compare Sector, Industry, and Stock Evidence (Priority: P1)

As an investor, I want compact charts beside the performance data at each discovery level, so I
can visually assess trend context while comparing sectors, industries, and their stocks.

**Why this priority**: A chart preview makes the performance tapes useful for visual screening
without requiring a separate chart visit for every row.

**Independent Test**: Display controlled sector, industry, and stock price and volume histories
and verify each tape's price thumbnail and adjacent volume thumbnail match the same entity, show
the 50-session average when enough history exists, and use the required directional bar colors.

**Acceptance Scenarios**:

1. **Given** sector performance rows, **When** the sector tape is displayed, **Then** its first
   column contains a price-chart thumbnail for each corresponding sector, including its
   50-session average when sufficient history exists, and the next column contains that sector's
   volume-chart thumbnail.
2. **Given** industry momentum rows, **When** the industry tape is displayed, **Then** its first
   column contains a price-chart thumbnail for each corresponding industry, including its
   50-session average when sufficient history exists, and the next column contains that
   industry's volume-chart thumbnail.
3. **Given** an industry with available member stocks, **When** the contained-stocks tape is
   displayed, **Then** each row shows a price-chart thumbnail, an adjacent volume-chart
   thumbnail, Ticker including company name, CAP Type, and Total Score under feature 006.
   The price thumbnail includes its 50-session average when sufficient history exists.
4. **Given** a row with volume and price-direction observations, **When** its volume thumbnail is
   displayed, **Then** volume bars for up sessions are green and bars for down sessions are red.
   A bar is neutral when the price is unchanged or its direction cannot be determined, and the
   chart identifies these colors as directional indications.
5. **Given** a row whose chart, price, volume, or moving-average evidence is unavailable or
   insufficient, **When** its tape is displayed, **Then** the affected evidence is identified
   and is not presented as valid data.

6. **Given** any Discovery list on a wide viewport, **When** its navigation row renders, **Then**
   the selected slash-separated path and applicable thumbnail/basis controls share one line,
   without a separate sector, industry, or contained-stocks heading.
7. **Given** any tape, **When** the user chooses `1w`, `1m`, `3m`, `6m`, or `1y`, **Then**
   both thumbnails use that calendar window ending at the selected as-of date, retain their
   supported 50-session average and prior-close direction context, and do not change return
   columns, latest stock price, membership, or the stock-detail chart. Default is `3m`.
8. **Given** chosen period and basis controls, **When** navigating between hierarchy tapes,
   **Then** both choices persist; clearing either uses `3m` or `Absolute`, respectively.
9. **Given** positive, negative, zero, and missing returns in light or dark mode, **When**
   sector/industry rows render, **Then** gains are green, losses red, zero neutral, and missing
   values show "Unavailable" without gain/loss coloring. Valid values show two decimals and
   a percent sign; intensity scales independently for each period and sign.
10. **Given** the reviewed US sector mappings, **When** sector performance renders, **Then**
    charts/returns use the explicitly mapped ETF labeled "Ticker", not a member-stock
    aggregate. Absent or inactive mappings remain explicitly unavailable.

### User Story 3 - Inspect an Individual Stock (Priority: P2)

As an investor, I want to open a detailed view for a stock from its tape, so I can inspect its
price and volume history, moving averages, and company evidence together.

**Why this priority**: Individual inspection completes the discovery journey after a stock has
been identified in its industry.

**Independent Test**: Select a stock from a controlled stock tape and verify the resulting detail
view identifies that stock and presents its price/volume chart, 50-session and 150-session
simple moving averages, and company evidence under 021.

**Acceptance Scenarios**:

1. **Given** a stock appears in the contained-stocks tape, **When** the user activates that stock,
   **Then** the detailed stock view opens for the same ticker and name.
2. **Given** the detailed stock view has adequate observations, **When** it is displayed,
   **Then** its chart presents price, volume, 50-session simple moving average, and 150-session
   simple moving average.
3. **Given** a stock detail opens, **When** company evidence is available, **Then** it is shown
   under 021 without financial scorecards.
4. **Given** required chart or company evidence is missing or insufficient, **When** the detail view
   is displayed, **Then** the affected evidence is marked unavailable or insufficient rather than
   estimated.
5. **Given** the user returns from a stock detail view, **When** the discovery view is restored,
   **Then** the prior sector, industry, and tape context is preserved when still valid.

### Edge Cases

- A selected sector with no eligible industries shows an empty-state explanation and retains the
  sector selection.
- A selected industry with no available member stocks shows an empty-state explanation and does
  not retain an invalid stock selection.
- A stock with insufficient history for either moving average still shows available price and
  volume evidence and identifies the unavailable average.
- A sector, industry, or stock with insufficient price history for the 50-session average still
  shows its available price thumbnail and identifies the average as unavailable.
- A row without usable volume observations shows an unavailable-volume indication in the volume
  column rather than an empty or misleading chart.
- A volume bar is neutral when the price is unchanged or a prior closing price is unavailable;
  green and red bars indicate price direction between consecutive observations, not verified
  buyer and seller identities.
- Missing chart history, price, or score evidence is not replaced with a chart or value from a
  different entity.
- A stock's ticker or name is not unique or changes over time; the detail view remains associated
  with the selected stock identity rather than a different row.
- A stock record without a verified tradable listing remains identifiable as an unresolved
  placeholder and does not trigger a market-data request.
- Local source files or live-source records with incomplete or invalid membership data are not
  treated as a complete, successful market-universe update.
- A live source that disagrees with a reviewed local classification is reported and does not
  silently overwrite the local region, sector, industry, or membership.
- Local source files that disagree about one stock's classification or membership are reported
  for review rather than silently resolved by source priority.
- A missing/invalid manifest or an unpopulated reviewed US file release shows an actionable setup explanation and is not
  presented as a valid empty market.
- A region whose sources are partial or unverified shows its coverage scope and status instead of
  implying that its industry results contain every stock in that region.

- A selected thumbnail window has no observations: show unavailable chart cells rather than
  borrowing older observations outside the window or changing valid return values.
- A short window still uses earlier observations to calculate its SMA and first visible
  volume bar's direction; cropping does not restart either calculation.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Within the selected region, when no sector is selected, the discovery view MUST show
  the sector performance tape and MUST NOT show the industry or stock tape.
- **FR-002**: When a sector is selected, the discovery view MUST replace the sector performance
  tape with an industry momentum tape containing only industries in that sector.
- **FR-003**: When an industry is selected, the discovery view MUST replace the industry momentum
  tape with a contained-stocks tape containing all available stocks in that industry.
- **FR-004**: A user MUST be able to select a supported region, sector, and industry from their
  respective controls or tapes. Changing a parent selection MUST clear any dependent selection
  that is no longer valid. Sector names in the sector performance tape MUST be clickable to
  open their industry momentum tape; industry/sub-industry names MUST be clickable to open
  their contained-stock tape, including uncovered or empty cohorts. Use stable catalog node IDs,
  not names or ETF symbols. Preserve date, thumbnail period, and performance basis.
  The industry momentum tape MUST omit separate ETF, Status, Representation, and Representation type
  columns; ETF identity remains in the Industry button. Status, representation,
  and ETF/basket type evidence remain in name-button
  tooltips; unavailable chart and return evidence remains explicit.
- **FR-005**: The first column of every sector performance row MUST contain a price-chart
  thumbnail for that sector, including its 50-session simple moving average when sufficient price
  history exists.
- **FR-006**: The first column of every industry momentum row MUST contain a price-chart
  thumbnail for that industry, including its 50-session simple moving average when sufficient
  price history exists.
- **FR-007**: Each contained-stock row MUST show a price-chart thumbnail including its 50-session
  simple moving average when sufficient price history exists and MUST follow the five-column
  contract in feature 006: price chart, volume chart, Ticker (including company name), CAP Type,
  Total Score. Separate name, price, component-score, Observed, and Chart Status columns
  are superseded; chart-cell disclosures and unresolved identities remain.
- **FR-008**: Activating a stock row MUST open a detailed view for that same stock.
- **FR-009**: The detailed stock view MUST provide a chart containing price, volume, 50-session
  simple moving average, and 150-session simple moving average, when each measure has sufficient
  observations.
- **FR-010**: Stock detail company evidence and financial-score retirement follow
  [021](../021-company-evidence-reset/spec.md). Total Score remains unavailable under 006/021.
- **FR-011**: The detail view MUST distinguish unavailable or insufficient data from valid
  observations and MUST NOT substitute evidence from another security.
- **FR-012**: Returning to discovery from a stock detail view MUST preserve the prior valid
  selection context.
- **FR-013**: Empty sector, industry, and stock results MUST be communicated without showing
  stale rows or fabricated chart and score values.
- **FR-014**: Region, classification, sector, industry, stock, stock-listing,
  stock-to-industry membership, and sector/industry chart-representation records MUST be
  maintained in manifest-registered files and MUST be validated/published through data-management
  tooling, without a runtime catalog database or hard-coded ETF/stock/benchmark listings.
  Stock membership MUST use one CSV per region with exact industry references, linked through
  the reviewed hierarchy to sectors and optional sub-industries.
- **FR-015**: The initial populated region MUST be the US, combining stock records across its
  exchange listings rather than treating each exchange or index list as a separate region. The
  initial classification scope is reviewed US GICS. Regional boundaries MUST remain explicit;
  this alignment does not implement new international taxonomies or expand market coverage.
- **FR-016**: Industry filtering MUST use the selected region and industry identity to return
  every eligible associated instrument in that region exactly once, without unrelated stocks.
  Under the adopted feature 012 version, inclusion MUST include all effective descendants and
  deduplicate instruments, not share classes or issuers, across overlapping memberships/listings.
- **FR-017**: Every discovery table MUST include a separate volume-chart thumbnail column
  immediately next to the price-chart thumbnail column. Each volume thumbnail MUST represent the
  same entity as its row; unavailable volume evidence MUST be identified.
- **FR-018**: Volume-chart bars MUST be green when the corresponding observation's price closes
  above the prior observation's close, red when it closes below, and neutral when unchanged or
  when direction cannot be determined. Each volume chart MUST identify these colors as
  price-direction indications, not verified identification of individual buys or sells.
- **FR-019**: When a row lacks sufficient price history for its 50-session simple moving average,
  the price thumbnail MUST identify the average as unavailable or insufficient without hiding
  available price evidence.
- **FR-020**: Data-management tooling MUST support importing reviewed local data files as the
  authority for region, sector, industry, stock identity, and membership, and refreshing records
  from the application's single live-data provider after its US coverage, terms, and display
  rights have been reviewed. Live-source differences MUST be reported and MUST NOT silently
  overwrite locally reviewed classifications or membership. Existing local sector-rotation
  resources MUST be assessed as a candidate source for the initial import.
- **FR-021**: File-based catalog records MUST support explicit unresolved stock placeholders with region and industry
  membership but no verified listing. A placeholder MUST be identified as unresolved, remain
  distinguishable from a live-data failure, and MUST NOT trigger market-data requests until a
  verified listing is associated with it.
- **FR-022**: When the manifest or required catalog files are missing, invalid, changed from their
  registered identity, or lack reviewed US data, the app MUST show actionable validation,
  activation, or migration guidance. It MUST NOT present a valid empty market, silently use stale
  catalog data, initialize a catalog database, or require separate membership JSON configuration.
- **FR-023**: Data-management tooling MUST report conflicts between local source files and MUST
  NOT resolve conflicting region, sector, industry, or membership values by implicit source
  priority.
- **FR-024**: Discovery MUST show each region's reviewed coverage scope, as-of date, and
  completeness state (`complete`, `partial`, or `unverified`) and MUST NOT describe partial or
  unverified results as all stocks in that region.

- **FR-025**: On a wide viewport, the selected `region / sector / industry / stock` breadcrumb
  path and applicable existing controls MUST share one row, in that order. Show only selected
  path levels; ancestor levels remain operable. Do not render separate "Sector performance",
  "Industry momentum", or "Contained stocks" list headings. On narrow screens the row MAY wrap
  or stack without clipping, overlapping, inaccessible controls, or page-level horizontal
  scrolling. Retain the existing control availability, including no performance-basis control
  on the stock list and no thumbnail/basis controls on stock detail.
- **FR-025a**: The shared source, requested date, observed date, and adjusted-bars disclosure
  for sector and industry lists MUST remain visible at the bottom of the applicable list.
  Preserve their values and availability; do not move or suppress actionable errors, stale-data
  warnings, per-row evidence, or the stock-detail disclosures governed by feature 017.
- **FR-026**: Thumbnail period MUST offer exactly `1w`, `1m`, `3m`, `6m`, `1y` in that order,
  defaulting to `3m`. Both thumbnails MUST include available observations from the inclusive
  calendar-window start through the selected as-of date, excluding future observations.
- **FR-027**: Cropping MUST follow SMA and prior-close direction calculation on the full
  available completed history. Period changes MUST NOT change performance returns, latest
  stock price, stock-detail history, or membership.
- **FR-028**: Performance basis MUST offer "Absolute" and "vs S&P 500", defaulting to
  "Absolute". The latter MUST subtract the benchmark's matching-period return from the
  entity's return, not calculate a return ratio. Both choices MUST persist across hierarchy
  navigation; cleared selections MUST use their default behavior.
- **FR-029**: Sector tape columns MUST remain ordered: "Price + 50-session SMA", "Volume by
  price direction", "Sector", "1 day", "1 week", "1 month", "3 months", "6 months",
  "1 year". Sector status belongs in the sector-name tooltip, not a separate column.
  Industry rows replace "Sector" with "Industry"; both entity buttons identify their mapped fund.
  Status, representation, and representation type remain evidence accessible through name-button
  context and non-hover details under [016](../016-add-daily-performance/spec.md).
  Sector Ticker and industry ETF remain internal evidence, not separate
  visible columns, under [015 FR-014](../015-dedicated-stock-lookup/spec.md).
- **FR-030**: Both thumbnail plot heights MUST remain 84 pixels across all tapes and period
  choices. Price and supported SMA overlay MUST remain in the first chart; directional volume
  MUST remain in the separate adjacent chart with its existing explanatory legend.
- **FR-031**: All six sector/industry return columns MUST preserve readable light/dark
  gain/loss palettes: green gains, red losses, neutral zero, independently scaled by period
  and sign. Valid returns MUST be right-aligned two-decimal percentages. Missing returns
  MUST say "Unavailable" without gain/loss coloring. Chart rendering MUST retain cell colors.
- **FR-032**: The accepted US sector chart basis MUST use exact effective reviewed ETF mappings
  from the activated manifest-backed sector CSV sources. No fixed ticker roster is required by
  application code or this presentation baseline; approved catalog changes require no code edit.
  ETF listing rows with blank classification references MUST NOT be treated as approved mappings.
  Mappings MUST NOT create ETF industry memberships, be silently inferred from names, or
  replace an unavailable industry chart with its parent sector chart.

The approved 2026-11-06 amendment in [015 FR-011-FR-013](../015-dedicated-stock-lookup/spec.md)
changes only entity-button labels: ticker (or `No ticker`) above the full wrapping name,
at least twice the name's font size. Native selection/navigation and all other
FR-026-FR-032 presentation invariants remain unchanged; FR-025 is amended as above.

- **FR-033**: The root interface MUST retain Discovery and Industry Deep-Dive. Feature
  [015](../015-dedicated-stock-lookup/spec.md) adds a separate Find a stock tab and supersedes
  this requirement's exact two-tab limit for that tab.
  Fundamental Grading, provider selection, synthetic-fixture, published-snapshot, acceptance,
  and weekly-leadership modes MUST NOT be selectable at runtime. Synthetic evidence MAY remain
  isolated in automated tests.
- **FR-034**: Discovery MUST request live prices from yfinance only, identify that source and
  requested/observed dates, and report actionable failures or incomplete evidence. No alternate
  provider, snapshot, fixture, or silent stale-success fallback is permitted. The root live-data
  controls follow the retained [live UI contract](../003-industry-momentum-table/contracts/live-discovery-ui.md).
- **FR-035**: Industry momentum MUST use consistently adjusted completed-session closes:
  `100 * (ending close / starting close - 1)`. Recent ranking defaults to the five-session
  one-week interval; the one-day calculation uses one completed-session interval. Positive
  returns mean gaining, negative declining, and zero neutral. Invalid or missing endpoints
  MUST NOT produce fabricated returns or directions. The six visible periods follow FR-029;
  exact requested-date daily endpoints and independent availability follow [016](../016-add-daily-performance/spec.md).
- **FR-036**: Ranks, where presented, MUST use the displayed eligible sector/industry scope,
  default to descending return, give equal returns equal ranks, and order ties by industry name
  then stable identifier. Insufficient rows MUST have no rank. Sorting and any applicable
  direction filtering MUST NOT mutate observations. Earlier multi-sector and period/direction
  selectors are superseded by the single-path controls; this requirement adds no new selector.
- **FR-037**: Every active reviewed node in the selected hierarchy scope MUST remain discoverable,
  including empty and uncovered industries. Momentum MUST use only that node's exact effective
  approved ETF or explicitly approved labeled basket under 008. Missing representation or
  history MUST NOT inherit a parent, sector, broad-market, index, or automatically chosen stock.
- **FR-038**: Table/chart context, existing cells, and tooltips MUST expose industry identity,
  parent sector, representation/type, period, observation/source, requested date, freshness,
  and sufficiency without adding removed metadata columns. The display MUST distinguish
  historical evidence from forecasts and stale dates from current observations.
- **FR-039**: Industry analysis MUST apply the same price, 50-/150-session SMA, trend, and
  official-session volume criteria and interpretations as sector analysis. Each entity MUST use
  its own completed observations; unsupported criteria remain explicitly insufficient.
  Basket chart limitations follow 008; analytic parity MUST NOT fabricate traded-fund charts.
- **FR-040**: Discovery and Industry Deep-Dive MUST consume one integrity-checked active catalog
  release with reviewed scoped identities and effective dates. Missing, invalid, stale, altered,
  or unapproved required membership evidence MUST block affected member display and clear only
  invalid dependent selections, without database, separate JSON, or embedded-list fallback.
  Unchanged valid raw market/company evidence MUST remain reusable; affected membership and
  technical-screening context must be reconciled under 006, 012 and 021 without cohort loading.

### Consolidated acceptance scenarios

1. **Given** a normal root rerun, **When** either tab is opened, **Then** exactly the two permitted
   tabs and live controls appear, both tabs use the same validated release, and no provider or
   fixture mode is exposed.
2. **Given** known positive, negative, zero, tied, and insufficient industry histories, **When**
   momentum is calculated, **Then** adjusted returns, directions, scoped ranks, deterministic
   tie order, and explicit missing evidence match FR-035-FR-038.
3. **Given** a live failure, altered catalog source, or stale/unapproved membership, **When**
   the active view loads, **Then** the affected failure is actionable, no fallback evidence is
   substituted, and only invalid dependent selections are cleared.
4. **Given** sector and industry histories with different prices/volumes, **When** their analysis
   is inspected, **Then** each uses its own evidence with identical analytic criteria and no
   unsupported prediction or fabricated basket chart.

### Key Entities *(include if feature involves data)*

- **Sector**: A market grouping with an identity, performance observations, and chart history.
- **Industry**: A classified group belonging to a sector, with momentum observations and its own
  chart history.
- **Stock**: A uniquely identified security with a name, zero or more verified exchange listings,
  industry membership, price, chart history, and applicable company evidence; an unresolved stock
  may have no listing.
- **Region**: A geographic stock universe such as the US, Europe, or Asia; the initial populated
  region is the US and carries reviewed coverage scope, as-of date, and completeness state.
- **Classification System**: The market-specific scheme used to identify and relate sectors and
  industries; it is not assumed to be GICS.
- **Stock Listing**: A stock's listing on an exchange, with its own ticker and exchange identity;
  one stock may have listings on more than one exchange.
- **Entity Representation**: A reviewed market instrument associated with a sector or industry
  for its price and volume chart evidence.
- **Stock Membership**: An effective reviewed row in the regional stock CSV associating an
  instrument/listing with an exact industry and optional sub-industry within one region and
  classification version; the hierarchy supplies the industry-to-sector relationship.
- **Selection Context**: The currently selected sector, industry, and stock that determine which
  region, tape, or detail view is displayed.
- **Company Evidence**: Selected-stock cash-flow and business context governed by 021.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In all controlled hierarchy cases, 100% of states show only the tape appropriate to
  the current sector and industry selections, with no rows from an invalidated parent context.
- **SC-002**: In controlled data, 100% of sector, industry, and stock rows show their own price
  thumbnail followed immediately by a separate volume-chart thumbnail; stock rows follow
  feature 006's exact five-column identity, capitalization, and Total Score contract.
- **SC-003**: At least 90% of first-time test users can move from the sector tape to a selected
  stock's detail view and identify its industry within 60 seconds.
- **SC-004**: For every stock with sufficient history, the detail view identifies price, volume,
  and both requested moving averages; 100% of unavailable measures in controlled cases are
  explicitly identified as unavailable or insufficient.
- **SC-005**: At least 90% of test users can return from stock detail to the same valid discovery
  context without repeating their sector and industry selections.
- **SC-006**: In controlled regional market data, 100% of stocks associated with the selected
  industry in the selected region are returned exactly once, and no stock from another industry
  or region is returned.
- **SC-007**: In controlled chart data, 100% of price thumbnails with sufficient history show
  the 50-session simple moving average, and all volume bars use green for up sessions, red for
  down sessions, and a neutral color when unchanged or direction cannot be determined.
- **SC-008**: In controlled source-conflict cases, 100% of differences from the live source are
  reported and no locally reviewed region, sector, industry, or membership value is overwritten;
  conflicting local values are reported and not silently selected by source priority.
- **SC-009**: In controlled placeholder cases, all unresolved stock records are identified as
  placeholders and none triggers a live market-data request.
- **SC-010**: In controlled missing-data-source and unpopulated-region cases, 100% of states show
  manifest/source validation or migration guidance and none is presented as a valid empty market.
- **SC-011**: In controlled partial or unverified coverage cases, 100% of region views identify
  the coverage state and none claims complete regional stock coverage.

- **SC-012**: All five thumbnail choices produce the exact selected calendar window for
  available price/volume observations in controlled cases, while 100% of return values and
  latest stock prices remain unchanged.
- **SC-013**: In both light and dark controlled cases, all six return columns preserve the
  gain/loss/zero/missing conventions and two-decimal percentage formatting.
- **SC-014**: On a wide viewport, all three header elements retain left-to-right order, the
  sector tape retains all nine labeled columns plus tooltip status, and both plots remain 84 pixels high for
  every period choice.
- **SC-015**: All 11 sector mappings in a controlled complete reviewed US release resolve to
  that release's approved listings, not a fixed runtime ticker roster, without
  changing memberships; both control choices survive valid hierarchy transitions in
  controlled navigation cases.
- **SC-016**: With the legacy catalog database unavailable, controlled region/industry/sub-industry
  filters return 100% of effective reviewed members exactly once. Invalid references prevent
  activation, and an interrupted cross-file publication exposes zero mixed-release results.

- **SC-017**: At least 90% of first-time test users identify the strongest gaining and weakest
  declining eligible industry within 60 seconds in a selected scope.
- **SC-018**: Controlled cases match 100% of one-day/one-week adjusted returns, direction labels,
  scoped ranks, ties, parent-sector filtering, and insufficiency outcomes.
- **SC-019**: At least 90% of test users can change the supported scope/controls and explain the
  resulting comparison scope within two minutes; obsolete multi-sector selectors are not required.
- **SC-020**: Every applicable industry chart criterion matches sector analytic semantics in
  controlled data; 100% of unsupported criteria remain explicitly insufficient.
- **SC-021**: With cached evidence for 100 industries, 95% of table sorting, filtering, selection,
  and chart-opening interactions present their updated result within two seconds.
- **SC-022**: At least 90% of test users correctly describe gaining/declining as historical
  performance, not a prediction, after inspecting an industry chart.
- **SC-023**: Controlled release changes with the database unavailable match 100% of effective
  hierarchy/member sets, affect only relevant requests/results without code edits, and use zero
  invalid/unapproved fallback representations.
- **SC-024**: Controlled root and live-failure cases expose Discovery and Industry Deep-Dive,
  plus separately specified root tabs, with zero runtime fixture/provider modes and zero
  alternate-provider, fixture, snapshot, or stale-success fallbacks.

## Assumptions

- The hierarchy is a single-selection path: at most one sector and one industry define the next
  tape at a time.
- Selecting an industry replaces the industry tape with its stocks; the user can return to the
  industry tape through the existing navigation or by clearing the industry selection.
- A price-chart thumbnail is a compact preview of that row's own historical price chart and
  includes the 50-session simple moving average when sufficient history exists. Its adjacent
  volume-chart thumbnail uses the same entity's available volume observations.
- Green and red volume bars use consecutive closing-price direction as a visual proxy for buying
  and selling pressure; they do not represent verified trade-side or order-flow data.
- Financial stock scorecards are superseded by 021; the retained Total Score column is unavailable.
- The stock detail chart uses completed price and volume observations and the project's existing
  data freshness and insufficiency disclosures.
- This feature adds progressive views and stock detail to the existing market discovery
  experience; alerts, recommendations, trading, and additional detail-page sections are out of
  scope until separately specified.
- The existing market/industry classification, stock membership, and chart-analysis
  requirements remain the authority for their respective data and calculations. Sector,
  industry, and stock membership data is maintained in manifest-registered files through
  data-management tooling; the application does not rely on a catalog database or hard-coded
  membership configuration. Existing local
  sector-rotation resources are a candidate initial import source and must be assessed for
  coverage and suitability. US exchange listings are combined into one region, with distinct
  exchange listings retained for each stock. Live membership refresh is enabled only through the
  application's single selected provider after its coverage, terms, and display rights are
  reviewed.
