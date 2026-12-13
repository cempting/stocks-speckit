# Research: Sector-to-Stock Explorer

## 2026-12-13 Stock pagination decisions

### Scope and membership order

**Decision**: Paginate Discovery's selected-industry stock tape only; retain Find a stock's
search dropdown. Slice `load_region_membership`'s existing deduplicated members, which
`CatalogSnapshot.members` returns in sorted stable instrument-ID order.

**Rationale**: The user excluded lookup after seeing that it is an identity dropdown.
Preserving the current ordering avoids changing ranking or introducing page-boundary drift.

**Alternatives considered**: Paginate lookup results, or re-sort by ticker/score. The first
changes an explicitly excluded workflow; the second changes existing ordering and identity
semantics.

### Session state and first-visible anchor

**Decision**: Use namespaced page-size, page number and scoped context state. On a size
change compute the old first item's zero-based offset and choose the page containing that
offset under the new size. `All` has one page, so its first visible offset is zero.
Reset on region/classification/industry/date changes; clamp after membership changes; retain
the chosen size and the valid page when returning from detail.

**Rationale**: This preserves the user's place without relying on unstable page-local
positions or persisting selections across users.

**Alternatives considered**: Always return to page 1 on size change, or store only a row
index across a changed cohort. The first conflicts with the user's choice and the second
can identify a different stock after membership changes.

### Page-scoped chart acquisition

**Decision**: Determine the visible member slice before stock placeholders, chart-history
batch requests, individual verified-history windows and stock-row construction. Reuse
existing symbol/context caches. Resolve detail against the complete cohort and load the
selected stock under its existing detail rules.

**Rationale**: The current `_render_member_tape` obtains all industry symbols and loops
over every member for verified windows, even before detail; merely slicing the rendered
frame would not limit chart requests. Existing cached member history is already keyed per
symbol, making overlapping pages reusable.

**Alternatives considered**: Render-only pagination, prefetch all pages, or page-local
peer scoring. These respectively fail the requested request scope, add unrequested data
traffic, or change scoring meaning. Existing non-chart cohort scoring versus 021's
retirement contract is a separate recorded discrepancy, not solved or endorsed here.

### Controls and responsive behavior

**Decision**: Provide one native page-size selector and previous/next actions with an
accurate page and range/total summary. `All` is uncapped and has one page. Empty membership
uses the existing empty message. Controls may reflow on phones without page-level scrolling.

**Rationale**: Native controls preserve accessible input and minimize dependencies; explicit
counts and disabled boundaries prevent ambiguous navigation.

**Alternatives considered**: Infinite scrolling, arbitrary caps on `All`, duplicate
desktop/mobile widgets. These complicate state, violate the requested option, or risk
inconsistent controls.

## 2026-12-13 Discovery layout decisions

### Reuse the current navigation state

**Decision**: Compose the selected region, sector, industry and stock labels with `/`
separators; keep ancestor buttons and the existing stable-ID callbacks.

**Rationale**: `_render_breadcrumbs` already derives the active path and clears only
dependent selections. The path identifies the active list without a second heading.

**Alternatives considered**: Derive state from displayed labels or replace breadcrumbs with
new dropdowns. Both create unnecessary identity or navigation risks.

### Adapt the group to available width

**Decision**: Place the path and existing controls in one horizontal group on a typical
1440px desktop; allow wrapping or stacking for long labels or a 390px phone. Keep one
instance of each existing native control and preserve the absence of basis on stock lists
and both controls on stock detail.

**Rationale**: A permanently unwrapped line cannot reliably accommodate long names and
touch-sized controls on a phone. The constitution requires accessible reflow rather than
page-level horizontal scrolling.

**Alternatives considered**: Force a single line at every width or render parallel mobile
widgets. These respectively risk clipping and introduce duplicated widget state.

### Relocate informational provenance, not failures

**Decision**: Move the existing shared source/requested/observed/adjusted-bars caption
below the applicable sector or industry list. Keep stale-data warnings, failures and
per-item evidence visible in their existing roles.

**Rationale**: The caption is informational; moving it reduces header clutter without
changing evidence, suppressing errors or creating misleading successful outcomes.

**Alternatives considered**: Remove provenance entirely, or move all warnings to the
bottom. Either would weaken the existing information and failure contract.

> **2026-10-31 alignment:** The SQLite/initialization/seed decisions below are historical
> rationale. [Feature 010](../010-manifest-csv-catalogs/spec.md) supersedes them with file-only
> manifest authority and one stock CSV per region. Source coverage, listing verification,
> conflict reporting, and no inferred membership remain applicable. Existing local inputs
> remain candidates, not approved seeds; do not replay database setup as the new architecture.

## Decisions

### 1. Extend the existing two-tab Streamlit application

**Decision**: Keep the current `Discovery` and `Industry Deep-Dive` root tabs. Implement sector,
industry, and stock tapes plus the selected-stock detail view within the Discovery journey.

**Rationale**: The current entrypoint already uses the two-tab composition, and the latest
live-discovery specification explicitly excludes a separate Fundamental Grading tab. A detail
view in the existing journey satisfies the new behavior without reintroducing a competing route
or changing the root shell.

**Alternatives considered**: Restore the older three-tab screen; add a separate routed page.
Both expand or replace the current shell without a requirement for another top-level workflow.

### 2. Preserve stable identities and dependent selection state

**Decision**: Key selections and detail handoff by stable sector, industry, and instrument IDs.
Keep them in namespaced session-local state; clear only dependent IDs invalidated by a parent
change.

**Rationale**: This follows the current membership and selection models and prevents ticker/name
changes or duplicate display names from opening the wrong stock.

**Alternatives considered**: Use display names or tickers as selection keys; reset every selection
on each change. These can misidentify entities or discard valid user context.

### 3. Separate persistent membership from live market evidence

**Decision**: Store reviewed region, classification, sector, industry, stock, listing, and
membership records in a local SQLite database. Keep yfinance as the live price-history provider;
after a valid region and industry are selected, request history only for their verified listings.
Preserve source, coverage, approval, and freshness information with records and evidence.

**Rationale**: The current app separates provider/cache logic from membership validation, but its
JSON catalog is a required runtime configuration and there is no persistent database. Python's
standard `sqlite3` provides the requested local database without a new dependency or service. The
provider supports batched history without requesting the entire region before selection.

**Alternatives considered**: Keep membership only in an environment-selected JSON file; add a
database service or ORM dependency; infer members from an industry ETF. The first preserves the
current setup failure, the second adds operational/dependency cost without a present need, and the
third does not establish verified membership.

### 4. Use reviewed local data as classification authority

**Decision**: Provide a CLI for database initialization, validation, and reviewed local-file
import. Live refresh is permitted only through the application's single selected live provider
after its US coverage, terms, and display rights are approved. Local reviewed files remain
authoritative for region, sector, industry, stock identity, and membership. Report live-source
discrepancies without overwriting those fields.

**Rationale**: This supports repeatable database setup while retaining explicit data lineage and
the project's provider-rights constraints. It also avoids silently preferring one overlapping
source when classifications disagree.

**Alternatives considered**: Hard-code list membership or source priority in application code;
allow live refresh to overwrite classifications; add a second or unreviewed runtime provider.
These approaches reintroduce hard-coded configuration, conflict with the one-provider constraint,
or can misstate coverage and classification.

### 5. Treat US as one region and preserve distinct listings

**Decision**: Combine US records into one region. Store an underlying security once by stable
instrument identity and model each exchange/ticker as a separate listing. Keep classification
systems scoped to regions; do not assume GICS.

**Rationale**: The user wants one cross-exchange US discovery view, while a security can have
multiple listings and future regions can use different taxonomies. Identity must not depend on
display name or ticker alone.

**Alternatives considered**: Make NYSE, Nasdaq, and each index a separate user-selectable region;
deduplicate by company name or ticker. These options split the requested US view or can merge
different securities.

### 6–8. Retired financial-score and cohort-loading decisions

These decisions are superseded by [021](../021-company-evidence-reset/spec.md). Discovery's
Total Score remains unavailable, table rendering does not load a financial cohort, and opening
stock detail automatically loads selected-company evidence. Retain identity, provenance and
explicit unavailable states; do not attach another issuer's evidence or invent facts. The
[historical research](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/004-sector-stock-explorer/research.md)
preserves the former decisions and rationale.

### 9. Keep chart previews tied to each row's own history

**Decision**: Render each sector, industry, and stock thumbnail from that entity's own validated
price history. Each price thumbnail includes the 50-session simple moving average when supported;
an immediately adjacent volume thumbnail colors each bar by close-to-close direction (green up,
red down, neutral unchanged or unknown). Reuse already-loaded sector and industry history;
request member histories only for the active industry. The detail chart retains its price/volume
view and 50-/150-session averages.

**Rationale**: This uses existing chart logic and makes unavailable histories explicit without
cross-entity substitution. The current dataframe chart-column API sets one color per column, so
it cannot represent direction-dependent colors within one volume sparkline. Use compact
row-specific charts that support per-observation colors and verify their placement in the actual
Streamlit view. Green/red indicate price direction, not verified buyer/seller identities.

**Alternatives considered**: Use the sector chart for its industries or ETF representation charts
for their member stocks. These would misrepresent the row's entity.

### 10. Gate membership-source onboarding on review

**Decision**: Do not select or implement a live membership provider yet. Require evidence for US
coverage, classification taxonomy, identity and effective-date semantics, refresh behavior, terms,
and display/redistribution rights before enabling one source. Import reviewed local files through
the database tooling and report live-source differences without overwriting local classifications.

**Rationale**: The source assessment found no candidate confirmed to meet the full coverage,
history, and rights requirements. Yahoo/yfinance terms are not evidence of permission for this
use; Nasdaq symbol files do not supply industry classifications; SEC/SIC data has coverage and
rights questions; and index taxonomies/holdings have limited universes and unverified app-display
terms. Choosing one now would assert unsupported coverage or rights.

**Alternatives considered**: Use yfinance profile fields, SEC/SIC, Nasdaq files, or a provisional
provider-label catalog as a complete live source. None is established by the reviewed evidence as
a complete, effective-dated, app-authorized US membership feed.

**Primary references**:

- [Yahoo Terms of Service](https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html)
- [yfinance project README](https://github.com/ranaroussi/yfinance)
- [SEC EDGAR API documentation](https://www.sec.gov/edgar/sec-api-documentation)
- [SEC company ticker/exchange data](https://www.sec.gov/files/company_tickers_exchange.json)
- [Nasdaq symbol-directory definitions](https://www.nasdaqtrader.com/trader.aspx?id=symboldirdefs)
- [MSCI GICS](https://www.msci.com/indexes/index-resources/gics)
- [FTSE Russell ICB](https://www.ftserussell.com/analytics/industry-classification-benchmark-icb)

## Resolved Technical Context

- Python 3.12 and the existing Streamlit/pandas/Altair/yfinance stack are already pinned or
  constrained in `pyproject.toml`.
- The existing root application has two Streamlit tabs and uses yfinance for live Discovery.
- The sector/industry discovery workflow currently loads representation history; it does not load
  every member-stock history or render the progressive stock tape.
- At research time there was no existing SQL database or SQLAlchemy dependency. SQLite is
  available through the Python standard library. The current local-data root is `data/`, with
  local stores ignored by Git; the former `.data/` location is historical.
- The existing live membership catalog has stable instrument IDs, effective dates, source
  metadata, and explicit live-access validation. Its reviewed records can seed the database; it
  should no longer be a mandatory runtime JSON path.
- The user's local `~/Documents/learn/invest_screener/sector_rotation/ticker_universes/`
  directory contains ticker-universe CSVs with `Ticker`, `Name`, `Sector`, and `Industry`
  columns, including NYSE and Nasdaq listing candidates and overlapping S&P/Russell index
  sources. These files are outside this repository and have no exchange column; import requires
  explicit exchange/source metadata and source, coverage, and rights review. Invalid tickers and
  conflicting rows must be reported rather than silently resolved.
- A read-only audit on 2026-10-30 found 4,160 NYSE rows and 6,736 Nasdaq rows; 71 and 129 rows,
  respectively, lacked complete sector/industry classification. The two exchange files had no
  shared tickers in that snapshot. Across the exchange and S&P/Russell files, 647 shared ticker
  records had conflicting classifications. Use the exchange files as candidate listing inputs;
  do not apply index-source priority to silently combine taxonomies, and disclose unclassified
  records and coverage as partial until reviewed.
- The experimental JSON catalog builder currently resolves classification conflicts by fixed
  source priority and only counts conflicts. That behavior does not meet the accepted local-file
  authority rule; reuse its parsing conventions only, and replace priority selection with an
  explicit conflict report.
- The former peer-score and financial-cohort paths are superseded by 021; assess shared
  price and identity dependencies before retiring the legacy company path.
- The default Streamlit dataframe chart column accepts a fixed series color, not a different
  directional color per volume observation. The thumbnail renderer therefore needs compact
  row-level chart composition rather than relying on a fixed-color volume chart column.
- pytest, Streamlit AppTest, Ruff, and Pyright are configured. No new runtime dependency is
  required. SQLite is the chosen persistence technology; enabling live refresh requires the
  application's single provider to pass source coverage and rights review.
