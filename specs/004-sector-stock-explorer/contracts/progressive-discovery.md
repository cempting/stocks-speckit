# Progressive Discovery UI Contract

**2026-11-02 consolidation**: [Feature 004](../spec.md) owns this contract and incorporates
former feature 003's live interface/momentum scope. Catalog source authority follows
[feature 010](../../010-manifest-csv-catalogs/spec.md); implementation/cutover is pending.
Preserve accepted chart/control behavior. Feature 006 supplies the stock columns,
and feature 008 governs labeled baskets. See the [authority map](../../README.md).

[Feature 012](../../012-stock-industry-memberships/spec.md) separately defines reviewed adoption
of a custom overlapping membership scheme, deeper single-parent hierarchy, descendant rollups,
deduplicated rollups, retained unassigned-stock lookup, and issuer/listing continuity.
Those versioned changes override only the affected membership assumptions below; they do not
change the five-column stock table, explicit load behavior, or ETF approvals.
Lookup placement follows [015](../../015-dedicated-stock-lookup/spec.md); identity/listing
safeguards remain 012's. On 013 adoption every root workflow uses one validated service context.

## Stock-list pagination (planned)

This amendment applies only to Discovery's industry stock list. Existing references in
this contract to *every* industry member mean membership across the complete set of pages,
not necessarily simultaneously visible rows. Sector/industry tapes, Find a stock, and
detail-view controls do not acquire pagination.

- Provide one session-local page-size control with `20`, `50`, `100`, `All`, initially
  `20`; `All` has no hidden maximum. Show the current page and inclusive range versus
  total, with clearly labeled previous/next actions disabled at the appropriate boundaries.
  Empty membership keeps the existing empty message and does not display a bogus range.
- Preserve the current stable instrument-ID ordering and full deduplicated membership.
  Every stock, including an unresolved placeholder, appears on exactly one numeric page.
  Changing the page size keeps the previous first visible member within the new page;
  switching to `All` shows the entire cohort. The
  [view model](../data-model.md#2026-12-13-stock-pagination-view-model) defines the offset
  and clamping rules.
- A new region/classification/industry/date starts at page 1 while retaining the selected
  size. Ordinary reruns, stock-detail entry and return keep the valid current page. If
  membership changes, clamp the page and revalidate stock selection against the **full**
  effective membership. Activating any visible row opens that same stable instrument,
  even on later pages, after a size change, or after a return from detail.
- Load stock list placeholders, member chart batches, verified listing history and row
  charts only for visible members. Placeholders without verified symbols never trigger
  market-data requests. Existing per-symbol cached history is reused across pages; a
  failed member load remains explicit and retryable. Benchmark/entity requests and
  selected-stock detail loading remain governed by their existing contracts.
- Pagination does not alter peer/cohort semantics or permit a page to be presented as a
  complete peer cohort. The existing code's cohort-scoring discrepancy with 021 is
  documented in the [plan](../plan.md#2026-12-13-discovery-stock-pagination-plan).
- Controls have readable labels, usable focus and touch targets, and work at desktop and
  390px phone widths without clipping or page-level horizontal overflow. Existing
  table-local scrolling and stock evidence remain usable.

## Root and stages

[016's UI contract](../../016-add-daily-performance/contracts/daily-performance-ui.md) defines
the current nine-field/six-return entity interface, daily endpoints, display captions,
responsive header/rows and complete non-hover evidence access.
Its [tasks](../../016-add-daily-performance/tasks.md) track pending caption/phone acceptance;
thumbnail options, stock columns, ranking, hidden metadata and loading remain protected.

- Retain `Discovery`, `Industry Deep-Dive`, `Yahoo Classification Preview` and `Find a stock`.
  015 supersedes the original two-tab limit and owns lookup placement; Discovery must
  not render the lookup search, identity/listing selection or lookup-detail workflow.
- Discovery shows exactly one progressive tape at a time:
  - selected region with no sector selection: that region's sector performance;
  - valid sector selection: that region/classification's industry momentum;
  - valid industry selection: every effective reviewed regional CSV member's stock tape, each security once;
  - selected stock: its detailed view, with a return action to the same valid discovery context.
- The initial region is US. When more than one region is populated, the user can select the region;
  all sectors, industries, stock memberships, and chart representations are scoped to it.
- Show the region's reviewed coverage scope, as-of date, and completeness state. Partial or
  unverified input must not be presented as complete regional coverage.
- Do not add a separate Fundamental Grading root tab or a route solely for stock details.
- A selected parent controls the visible child set. Clear invalid descendants before rendering
  their widgets, and explain when a selection was cleared.
- Discovery shows selected breadcrumbs in the order `Region / Sector / Industry / Stock`.
  The current level is plain text; each ancestor is clickable and returns to its tape, clearing
  only descendant selections. Keep the selected region, as-of date, thumbnail period, and
  performance basis. Returning from stock detail to its industry preserves valid loaded chart data.
  Breadcrumb labels use the active snapshot's effective names, including unresolved stock identity.
  Navigation remains available for empty industry membership and sectors without industries.
- Sector, industry/sub-industry, stock/listing, membership, benchmark, and representation records
  come from one validated manifest-backed file release. Stock rows reference industries; the
  hierarchy supplies sector and optional sub-industry parents. Missing/invalid/altered required
  source evidence has actionable validation/activation/migration guidance, not an initialized
  database, embedded listing roster, stale result, or success-shaped empty tape.

## Row identity and contents

### Entity presentation

- The user-approved 2026-11-06 amendment in [015](../../015-dedicated-stock-lookup/spec.md)
  renders native entity buttons with ticker above full wrapping name, using ticker
  font size at least twice the name's. Missing/unavailable/basket-only sector or
  industry ETF evidence shows `No ticker`, never a node ID. Preserve stable keys,
  callbacks, native keyboard activation, tooltips and navigation; all other
  chart/control/table invariants below remain unchanged.
- On wide screens, show the selected breadcrumb path followed by the applicable controls in
  one row; omit the separate list headings. Sector and industry lists show both controls,
  stock lists show the thumbnail control only, and stock-detail control visibility is unchanged.
  At narrow widths the path and controls may wrap or stack without clipping, overlap, loss of
  operability, or page-level horizontal scrolling. The source caption for sector and industry
  lists appears after the list; keep warnings and failures visible where they occur.
- Period options/default: `1w`, `1m`, `3m`, `6m`, `1y` / `3m`. Basis options/default:
  `Absolute`, `vs S&P 500` / `Absolute`. Choices survive hierarchy navigation; empty choices
  use defaults. Relative performance subtracts the matching-period return of the manifest's
  reviewed S&P 500 benchmark listing; missing benchmark evidence is not silently substituted.
- Column order is two charts, Sector/Industry, then the six captions in
  [016](../../016-add-daily-performance/contracts/daily-performance-ui.md#fields-and-captions).
  Both entity tapes have nine fields. Sector `Ticker` and industry `ETF` remain internal
  backing evidence displayed by their buttons; stock Ticker remains visible in the unchanged
  five-column table. Status, Representation and Representation type remain internal evidence
  available in button context and touch/keyboard details rather than separate columns.
  Sector names are clickable to open that sector's industry momentum list; industry/sub-industry
  names are clickable to open their stock list, even without ETF coverage or members.
  Buttons use stable catalog node IDs, not display names or ETF symbols, and preserve date,
  thumbnail period, and performance basis. Sector Status follows the same evidence-access rule.
- Both plots stay 84 pixels high. Their nominal width is 135, stretched to the containing
  cell. Price/SMA and volume remain separate adjacent charts.
- Both previews use the inclusive calendar window anchored at the selected as-of date,
  cropped after SMA/direction calculation. Period changes do not change return columns,
  latest stock price, stock-detail history, or membership. Empty windows stay unavailable.
- Preserve per-period/per-sign gain/loss intensity, readable light/dark palettes, neutral
  zero, and uncolored `Unavailable` for missing returns. Valid values remain right-aligned
  two-decimal percentages; chart rendering must not remove these colors.
- Preserve spec FR-032's explicit reviewed sector ETF mapping basis, using the active file
  release's approved listings rather than fixed historical tickers. They are chart proxies,
  not member-stock aggregates, and create no industry memberships. Missing/inactive mappings
  remain unavailable rather than borrowing another entity's chart.
- This accepted presentation requires explicit user approval and coordinated spec, plan,
  task, contract, and regression-evidence updates before intentional changes.

- The first column in each discovery tape contains that row's price chart with its 50-session
  moving average when 50 completed observations exist. The adjacent column contains the same
  row's volume chart for the same sessions.
- Volume bars are green when the close rose from the previous completed close, red when it fell,
  and neutral when unchanged or direction is unavailable. Label the colors as price-direction
  indications; they do not identify verified buyer/seller activity.
- Price and volume remain separate charts: adjacent at wide widths, stacked in narrow entity
  tapes under 016. Stock chart presentation remains unchanged. Missing
  price, volume, or moving-average evidence is identified in the corresponding chart cell.
- The stock tape contains exactly Price chart + 50 MA, Volume chart, Ticker, CAP Type,
  and Total Score under feature 006's 2026-11-01 amendment. The Ticker button includes the company
  name; no separate Name column appears. CAP Type uses existing valid capitalization evidence.
- Total Score is `Unavailable` for every row under [021](../../021-company-evidence-reset/spec.md);
  do not calculate or display a financial aggregate or substitute a technical score.
- Activating a stock row opens that same stable instrument identity. A changed ticker or display
  name must not redirect selection to a different security.
- Keep all active members in the row set. Do not silently drop stocks without history or
  company evidence; explain their data state.
- An unresolved placeholder may be present without a verified listing. Identify it as a
  placeholder and do not request market data for it.

## Data loading and provenance

- Selecting or rendering a table does not trigger a company-evidence cohort load. Opening
  a selected stock detail automatically starts its company evidence under 021.
- Stock price history is loaded only for verified listings in the active region/industry. Reuse
  that data for row thumbnails and the selected-stock detail chart.
- The sector, industry, and stock chart evidence must never be substituted across identities.
- Reviewed local files are authoritative for region, sector, industry, stock identity, and
  membership. Report live-source differences without overwriting local classifications.
- Show source, requested/observed session, membership date, and freshness where relevant. Errors,
  unsupported historical requests, and incomplete coverage are explicit and cannot appear as a
  successful empty result.

## Stock detail

- Identify the selected stock by its stable instrument ID and associated listings, not ticker
  alone.
- The chart includes that stock's price and volume and overlays 50- and 150-session simple moving
  averages when supported by its history.
- Mark each unavailable series as insufficient/unavailable; continue to show independent
  available series.
- Present company context and cash-flow risk evidence according to 021, without financial scores.
- Returning to Discovery retains valid sector and industry selections and loaded data.

## Acceptance evidence

- Baseline: five exact calendar windows, both thumbnail branches at 84-pixel height,
  retained SMA warmup/direction, empty-window states, ordered labels, per-sign heatmap
  colors/formatting, persistent controls, and returns unchanged by preview selection.
- Browser checks verify breadcrumb/control alignment, responsive wrapping, and actual chart
  geometry, including the 1440px and 390px viewports.
  Track missing permanent coverage explicitly; manual checks are not automated tests.

- AppTest: initial state, each stage transition, parent invalidation, no stale rows, row-to-detail
  identity, region scoping, and return-context preservation.
- Catalog/release tests: multiple listings for one instrument, exact effective
  region/industry/sub-industry membership, placeholders, invalid-reference rejection, coherent
  publication, and live differences that preserve reviewed local classifications.
  Verify operation without the legacy catalog database and no fixed ticker/fallback authority.
  Legacy database/import tests remain migration/regression history, not file-only acceptance evidence.
- Domain tests: preserve applicable technical screening and catalog membership behavior; the
  former financial peer-score acceptance is superseded by 021.
- Integration tests: requested symbol set, cache reuse, explicit load behavior, partial provider
  failures, and provenance.
- Chart tests: row-specific series, exact 50/150-session calculations, direction/color mapping,
  and neutral/missing-volume cases; browser inspection verifies adjacent thumbnail placement in
  all three tapes and detail chart rendering.
