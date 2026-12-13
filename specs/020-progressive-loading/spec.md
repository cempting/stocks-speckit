# Feature Specification: Progressive Loading and Bounded Batches

> **021 reset precedence:** Company-score and superseded company-evidence portions of this
> feature follow [021](../021-company-evidence-reset/spec.md). Preserve independent progressive
> loading behavior, price-source controls, bounded request concurrency and unchanged-session
> terminal-failure reuse; the reset is not yet implemented.

**Feature Branch**: `019-detail-score-reading` (existing working branch)

**Created**: 2026-11-23

**Status**: Draft

**Input**: "We have a lazy loading app, I want each element in table sector, industry, stocks, stock details element be displayed with a placeholder as long as the app take to load and render the elements information. Ususally I want all data being fetched in batches so that rate limits are not violated."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See what is loading (Priority: P1)

As an investor browsing sector, industry, and stock tables, I want a placeholder for each
pending element so that I can see what is still loading without mistaking blank space for
missing information.

**Why this priority**: These tables are the entry points to discovery.

**Independent Test**: Delay selected table data, open each affected table, and observe pending
and completed elements separately.

**Acceptance Scenarios**:

1. **Given** a sector, industry, or stock table is requested, **When** its elements are
   awaiting data or rendering, **Then** each pending element has a visible loading placeholder.
2. **Given** one element is ready while another is pending, **When** the ready element is
   rendered, **Then** it replaces its own placeholder without waiting for the other element.
3. **Given** a table element fails or is unavailable, **When** its outcome is known, **Then**
   it is identified as failed or unavailable rather than shown as loading indefinitely.

### User Story 2 - Follow stock detail progress (Priority: P1)

As an investor opening a stock from Discovery or Find a stock, I want the chart and each
independently loaded detail section to show its own placeholder until ready, so that one slow
section does not conceal other available information.

**Why this priority**: Stock detail combines independently available information and is also an
explicitly requested surface.

**Independent Test**: Open the same stock through both entry points with delayed and failed
detail data and observe each affected section's state.

**Acceptance Scenarios**:

1. **Given** a selected stock's detail is loading, **When** a chart or detail section is
   pending, **Then** its placeholder remains visible until that section is ready to render.
2. **Given** a detail section fails, **When** another section succeeds, **Then** the successful
   section remains visible and the failed section explains its state.
3. **Given** optional evidence has not been requested, **When** the detail is displayed,
   **Then** it is not misrepresented as actively loading.

### User Story 3 - Load responsibly (Priority: P2)

As an investor, I want the application to fetch the data needed for my current view in bounded
batches, so that the application avoids unnecessary provider traffic and respects rate limits.

**Why this priority**: Progressive display must not cause unbounded requests or undermine the
selected market-data provider.

**Independent Test**: Record requests during delayed, partially failed, repeated, and
rate-limited loads; verify batching, limits, retries, and independent results.

**Acceptance Scenarios**:

1. **Given** multiple items need compatible remote data, **When** they are fetched, **Then**
   requests are grouped into bounded batches where the provider supports it.
2. **Given** a rate limit or transient failure occurs, **When** the application handles it,
   **Then** retries are bounded, any applicable provider wait instruction is respected, and
   failed items are reported without discarding successful items.
3. **Given** a user changes selection or repeats an unchanged view, **When** data is loaded,
   **Then** obsolete results do not appear in the new view and valid reusable data is not
   needlessly fetched again.

### Edge Cases

- An empty table, a genuinely absent value, and a not-yet-requested section are distinct from
  an active loading placeholder.
- A partial batch may contain successful, unavailable, and failed items; each keeps its own
  outcome. A rate-limited provider may not supply a retry time.
- A user changes market, sector, industry, stock, range, or refresh context during a load.
- Cached results, refreshes, reruns, and long provider delays must not create stale or
  permanently pending indicators.
- A catalog may not yet reveal row identities; show a table-level loading placeholder until
  identities are known, then represent each known pending element.
- Desktop and phone users need readable loading, error, and completed states; tables may scroll
  within their own container.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Show a loading placeholder for each known pending row and each independently
  loading data-bearing element in sector, industry, and stock tables, including mini-charts
  and metrics where their readiness differs. Show a table-level placeholder before identities
  are known.
- **FR-002**: Show an individual placeholder for each independently loading stock-detail
  element, including chart and the 021 company-evidence categories, for both Discovery and
  Find a stock. Do not show a financial-score loading state.
- **FR-003**: Render ready elements independently and replace only their corresponding
  placeholders; preserve labels, ordering, selection, and existing displayed values.
- **FR-004**: Replace a finished placeholder with the actual value, an explicit unavailable or
  empty state, or an actionable failure state; never present pending data as zero or successful.
- **FR-005**: Preserve valid completed results during a partial failure or refresh and identify
  stale data and refresh failures according to existing feature contracts; never label a failed
  refresh as successful.
- **FR-006**: Restrict acquisition to the active view and requested detail evidence. Use bounded
  batches for compatible data where supported; otherwise use bounded individual requests.
- **FR-007**: Apply an explicit, documented, testable request policy for batch size,
  concurrency, pacing, timeouts, retry limits, and rate-limit responses, consistent with the
  selected provider's documented constraints. Where no numeric limit is published, use a
  conservative documented policy and do not claim a guarantee against provider throttling.
- **FR-008**: Retain successful items from partially failed batches and identify unsuccessful
  items independently. Do not retry indefinitely or silently change providers.
- **FR-009**: Reuse valid exact-request cached data on unchanged reruns, preserve session-local
  selections, and prevent obsolete in-flight results from replacing the current context.
- **FR-010**: Make loading, failure, empty, and unavailable states distinguishable without
  relying on color alone and usable at desktop and phone widths.
- **FR-011**: Preserve applicable explicit price-loading controls and technical screening
  rules. Company evidence loads automatically and financial scores are retired under 021.

### Key Entities

- **View context**: Active market, sector, industry, stock, evidence request, and relevant
  date/range or refresh generation defining which results may be displayed.
- **Display element**: A known table row, independently loaded table value or chart, or detail
  section, with a context, identity, and pending, ready, unavailable, empty, or failed outcome.
- **Acquisition batch**: A bounded group of compatible requests with per-item outcomes and a
  rate-limit and retry policy.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In delayed-load tests for all three table levels and both detail entry points,
  100% of known pending elements have a placeholder before their data becomes available.
- **SC-002**: In a mixed ready/pending/failed fixture, 100% of ready elements become visible
  without waiting for unrelated delayed elements, and 100% of terminal failures cease showing
  a loading state.
- **SC-003**: In instrumented multi-item tests, 100% of requests stay within the documented
  batch, concurrency, pacing and retry policy; no unchanged fresh rerun causes an additional
  remote request for the same exact data.
- **SC-004**: For a mid-load change of each relevant selection, zero old-context results are
  displayed as current data.
- **SC-005**: At 1440px and 390px, reviewers can navigate the affected flows, distinguish all
  loading outcomes, and access values and controls without clipped or overlapping content.

## Assumptions

- Existing selected-provider, freshness, explicit refresh, price-source permissions and selection
  contracts continue to apply; company evidence follows 021 without a company-source rights
  gate. No new provider, feature tab, or scoring formula is introduced.
- A placeholder is required only while a specific element has actually been requested or is
  being rendered; optional evidence not requested retains its existing call to action.
- Batching reduces request pressure but cannot guarantee a third-party provider will never
  throttle, particularly when its numeric limits are unpublished or shared with other clients.
- This feature covers Discovery sector/industry/stock tables and stock detail from Discovery
  and Find a stock; unrelated administrative workflows are outside scope.
