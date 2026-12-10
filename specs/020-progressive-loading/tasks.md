---
description: "Implementation tasks for progressive loading and bounded batches"
---

# Tasks: Progressive Loading and Bounded Batches

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md),
[data-model.md](data-model.md), [UI contract](contracts/progressive-ui.md),
[acquisition contract](contracts/acquisition.md), [quickstart.md](quickstart.md)

**Tests**: The specification requires independent, delayed, partial-failure and instrumented
tests; the constitution requires tests first and desktop/phone browser validation. Write each
test before its corresponding implementation and record that it fails for the expected reason.
Do not treat AppTest's final snapshot as proof of browser-visible intermediate states.

**Organization**: Each story is independently testable after the shared safety foundation.
`[P]` marks work that can run concurrently with other marked work in the same test/implementation
block after its prerequisites; it does not waive dependencies or allow concurrent edits to the
same file. Paths are relative to the repository root.
Issuer matching, developer review and annual/quarterly partial outcomes follow
[021](../021-company-evidence-reset/contracts/company-evidence-acquisition.md); no
historical task marker establishes completion of those newer requirements.

## Phase 1: Setup

**Purpose**: Establish deterministic evidence and a controlled, local-only validation route.

- [X] T001 Create a controlled delayed/partial/rate-limited provider and clock/sleeper fixture in `tests/fixtures/progressive_loading.py`, with independently releasable item outcomes and invocation recording; never contact a live provider.
- [X] T002 Create a browser-accessible local test harness in `tests/fixtures/progressive_loading_app.py` using T001, with documented controls for holding/releasing catalog, history and evidence, injecting failures, and recording calls; do not expose it as a production tab or require a new dependency.
- [X] T003 Record reproducible pre-change application-provider and cache invocation counts for representative sector, industry, stock and both detail flows in `specs/020-progressive-loading/quickstart.md`; identify revision and fixtures, distinguish mocked invocations from HTTP, and record unavailable baselines rather than inventing them.

## Phase 2: Foundational Safety and State

**Purpose**: Shared contracts and safe acquisition needed by all stories. Complete this phase
before enabling progressive execution; feature 019 may already implement some requirements,
which should be reused rather than duplicated.

### Tests first

- [X] T004 [P] Add failing tests in `tests/unit/ui/test_progressive_state.py` for state transitions, per-element identity, exact-context matching, refresh generations, cross-session isolation, cancellation and rejection of obsolete completions.
- [X] T005 [P] Add failing tests in `tests/unit/infrastructure/test_market_data_providers.py` for symbol batch boundaries 1/5/6, normalization, process-wide maximum one download, 10-second timeout, retry limits 0/1/2, invalid settings, delays 0.5/1 seconds, `Retry-After` at or below and above 10 seconds, and no retry after exhaustion.
- [X] T006 [P] Add failing tests in `tests/unit/infrastructure/test_market_data_cache.py` for exact batch identity, TTL, scoped refresh, atomic publication, independently successful members, ambiguous emptiness and exclusion of failures from successful cache entries.
- [X] T007 [P] Add failing integration tests in `tests/integration/test_progressive_coordinator.py` for a bounded process-local queue, immutable worker input, session-isolated outcomes, queued-work cancellation, safe late completions, worker exceptions and shutdown; assert workers never call Streamlit or mutate session state.
- [X] T008 Run T004–T007 with `uv run pytest -m "not live" -q tests/unit/ui/test_progressive_state.py tests/unit/infrastructure/test_market_data_providers.py tests/unit/infrastructure/test_market_data_cache.py tests/integration/test_progressive_coordinator.py` and record expected pre-implementation failures in `specs/020-progressive-loading/quickstart.md`.

### Shared implementation

- [X] T009 Define typed view-context and display-state values in `src/market_leadership/ui/progressive_state.py`: “Region, classification/version and reviewed snapshot determine available identities”; “Stable sector, industry, stock and listing identifiers as applicable; parent changes invalidate only dependent selections”; and “As-of date, chart range/window, performance basis, evidence mode/permissions and provider parameters that affect the outcome.”
- [X] T010 Implement session-local generation and publication fencing in `src/market_leadership/ui/progressive_state.py`: “Session-local monotonic identity distinguishing an explicit refresh or changed context from prior work”; “Only an outcome matching the current full context and generation may be published as current”; and “no cross-user or cross-listing attachment.”
- [ ] T011 Implement element identity and state transitions in `src/market_leadership/ui/progressive_state.py`: “Stable row plus cell/mini-chart identity, or selected listing plus section identity”; state is `pending`, `ready`, `unavailable`, `empty`, `failed`, or `not_requested`; “Present only when applicable and valid for the state; preserve observation and freshness metadata”; “Actionable reason and permitted retry action for terminal failure, with no secret exposure”; “a stale prior success never makes a failed refresh successful.”
- [X] T012 Implement a bounded process-local acquisition coordinator in `src/market_leadership/application/progressive_loading.py` with immutable work requests, isolated per-session result delivery, cancellation of queued obsolete work, cleanup and explicit worker failures; workers use no Streamlit calls, Streamlit cache access or session state.
- [ ] T013 Implement script-thread submission, exact-cache lookup/publication and a session-owned polling fragment in `src/market_leadership/ui/progressive_loading.py`; render pending hosts before work, fence each published outcome with T010, stop polling after terminal outcomes, and prevent shared resource state from storing user-specific selections.
- [ ] T014 Implement or reuse stable bounded history batching and explicit per-item outcomes in `src/market_leadership/infrastructure/yfinance_provider.py` and `src/market_leadership/application/request_market_data.py`: “Nonempty, unique compatible symbols; history batch size at most five”; “Success, explicit error, or ambiguous/empty source response; retain successful members”; and “Number of attempts and wait decision, sufficient for deterministic tests and safe diagnostics.”
- [ ] T015 Implement or reuse process-wide download serialization, 10-second downloader timeout, retry limits 0–2, delays 0.5/1 seconds and bounded `Retry-After` handling in `src/market_leadership/infrastructure/yfinance_provider.py`, `src/market_leadership/infrastructure/provider_errors.py` and `src/market_leadership/config.py`; reject invalid configuration, do not retry before an indicated wait, and expose failure if it exceeds 10 seconds.
- [ ] T016 Preserve cache and request invariants in `src/market_leadership/infrastructure/market_data_cache.py` and `src/market_leadership/ui/cache.py`: “Provider, normalized symbols, requested range and all response-affecting parameters; cache key remains exact”; “Bounded concurrency, timeout, retry count, delays and rate-limit handling for the applicable endpoint”; do not cache failures or ambiguous emptiness as success, and keep TTLs, atomic publication and targeted refresh.
- [ ] T017 Verify T004–T007 now pass and retain existing refresh/selection behavior using `uv run pytest -m "not live" -q tests/unit/ui/test_progressive_state.py tests/unit/infrastructure/test_market_data_providers.py tests/unit/infrastructure/test_market_data_cache.py tests/integration/test_progressive_coordinator.py tests/integration/test_refresh_market_data.py`; record the result in `specs/020-progressive-loading/quickstart.md` and fix regressions before story work.

**Checkpoint**: Shared session isolation, cache and provider safety are available to each story.

## Phase 3: User Story 1 — See what is loading (Priority: P1)

**Goal**: Render labeled table, row, metric and mini-chart placeholders across Discovery, and
replace each independently on success or terminal outcome without changing selection or scoring.

**Independent Test**: Using T001–T002, delay selected sector, industry and stock items; observe
each known pending item, release one while another remains pending, then inject failure and
verify the successful item remains visible and the failed one is no longer loading.

### Tests first

- [ ] T018 [P] [US1] Add failing component tests in `tests/app/test_progressive_tape_loading.py` for each pending row/cell/mini-chart, mixed ready/pending/failed states, unresolved versus loading identity, empty tables, stable labels/order/selection and non-color state cues.
- [ ] T019 [P] [US1] Add failing Discovery tests in `tests/app/test_discovery.py` and `tests/app/test_sector_stock_explorer.py` for sector, industry and stock context changes, independent updates, unavailable Total Score under 021 and exact stale/failed-refresh presentation.
- [ ] T020 [US1] Use `tests/fixtures/progressive_loading_app.py` and `specs/020-progressive-loading/quickstart.md` to record a failing browser observation of an intermediate sector/industry/stock placeholder before implementation, including evidence that a ready item can appear while another is pending.

### Implementation

- [ ] T021 [US1] Extend `src/market_leadership/ui/components/progressive_tape.py` to accept per-row/cell/mini-chart display states and render accessible labeled placeholders, ready values and distinct unavailable/empty/failed states while preserving widget keys, ordering, values and table-local scrolling.
- [ ] T022 [US1] Refactor sector and industry acquisition/rendering in `src/market_leadership/ui/workflows/discovery_page.py` to create the catalog-level host before identities, create individual hosts after identities, submit active-view batches via T012–T013 and publish each completed item without blocking unrelated items.
- [ ] T023 [US1] Refactor contained-stock acquisition/rendering in `src/market_leadership/ui/workflows/discovery_page.py` to progressively publish history, verified mini-charts and row fields, retain successful members on partial failure, and show Total Score unavailable under 021.
- [ ] T024 [US1] Integrate current-context fences, permitted stale-result labels, scoped refresh and selected-row behavior in `src/market_leadership/ui/workflows/discovery_page.py`, preserving catalog resolution, technical screening and valid parent/child selections.
- [ ] T025 [US1] Run T018–T019 and repeat the controlled real-browser test from T020 against `tests/fixtures/progressive_loading_app.py`; record result, failures and representative call counts in `specs/020-progressive-loading/quickstart.md`.

**Checkpoint**: US1 is independently verifiable with the safety foundation; US2 is not required.

## Phase 4: User Story 2 — Follow stock detail progress (Priority: P1)

**Goal**: Show independent chart and 021 company-evidence states for both entry points
without concealing successful sections or triggering unrelated optional evidence.

**Independent Test**: Open the same stock via Discovery and Find a stock, delay chart and
evidence independently, release one section, fail another, and confirm unrequested research
remains idle.

### Tests first

- [ ] T026 [P] [US2] Add failing renderer tests in `tests/app/test_stock_detail.py` for per-section pending/ready/error states, chart/company-evidence independence, listing identity, accessible labels, eligible stale refresh and unrelated not-requested controls.
- [ ] T027 [P] [US2] Add failing entry-point tests in `tests/app/test_stock_lookup.py` for delayed chart/evidence, partial failure, selection/range/refresh fencing and a fresh unchanged rerun without another remote call.
- [ ] T028 [P] [US2] Add failing Discovery detail tests in `tests/app/test_progressive_detail_discovery.py` for the same selected listing, independent chart/evidence completion, failed sections, parent changes and preserved chart/021 contracts.
- [ ] T029 [US2] Record a failing intermediate-state browser observation for both entry points using `tests/fixtures/progressive_loading_app.py` and `specs/020-progressive-loading/quickstart.md`, including a selection change while a request is held.

### Implementation

- [ ] T030 [US2] Extend `src/market_leadership/ui/components/stock_detail.py` to consume typed chart and 021 evidence states, display independent placeholders and terminal outcomes, preserve chart/range, listing and provenance behavior, and avoid hiding ready sections.
- [ ] T031 [US2] Integrate 021 selected-company acquisition with T012–T013, preserving independent category failures, identity safeguards and automatic detail loading without a company source-rights gate.
- [ ] T032 [US2] Integrate asynchronous detail history and evidence with T030–T031 in `src/market_leadership/ui/workflows/stock_lookup.py`; preserve exact listing identity, chart range, scoped refresh, cache reuse and generation fencing.
- [ ] T033 [US2] Integrate the same shared detail states and scoped acquisition in `src/market_leadership/ui/workflows/discovery_page.py`; preserve membership and navigation while discarding old-context results and leaving Total Score unavailable.
- [ ] T034 [US2] Run T026–T028 and repeat T029 in a real browser with `tests/fixtures/progressive_loading_app.py`; record both entry points, section outcomes, context changes and failures in `specs/020-progressive-loading/quickstart.md`.

**Checkpoint**: US2 can be verified independently after Phase 2; T033 must follow T024 if US1
is also being implemented because both edit the Discovery workflow.

## Phase 5: User Story 3 — Load responsibly (Priority: P2)

**Goal**: Verify and complete bounded, deduplicated acquisition for every affected active-view
operation, with isolated outcomes and no unnecessary fresh-rerun requests.

**Independent Test**: With T001's instrumented provider, run mixed multi-symbol, retry,
rate-limit, partial-failure, rerun and context-change cases; verify request limits, outcomes,
exact-cache reuse and no unsupported claims about actual provider HTTP or quota.

### Tests first

- [ ] T035 [P] [US3] Add failing integration tests in `tests/integration/test_progressive_acquisition.py` for compatible batching, bounded individual requests where batching is unsupported, deduplication, per-item success/failure/ambiguity, no automatic fanout and explicit deliberate retry.
- [ ] T036 [P] [US3] Add failing workflow tests in `tests/app/test_progressive_request_budget.py` for active-view-only requests, no unrequested evidence, zero additional exact-request calls on fresh reruns, targeted refresh and stale-context rejection across both detail entry points.
- [ ] T037 [P] [US3] Add failing contract tests in `tests/contract/test_progressive_acquisition_policy.py` for bounded non-history endpoint concurrency/timeouts/retries, provider `Retry-After` semantics, exhaustion, process-versus-multiprocess limitations and no silent provider switch.

### Implementation

- [ ] T038 [US3] Complete active-view request grouping, deduplication and per-item partial outcomes in `src/market_leadership/application/load_stock_history.py` and `src/market_leadership/application/discover_sectors.py`, reusing the Phase 2 batching and cache contracts and preserving price/volume/listing continuity.
- [ ] T039 [US3] Apply explicit bounded concurrency, timeout, retry and failure reporting to affected remote operations using the 021 acquisition boundary and `src/market_leadership/infrastructure/yfinance_provider.py`; preserve price authorization and issuer identity, and never automatically fan out failed batches.
- [ ] T040 [US3] Verify exact cache identities, no extra fresh-rerun requests and scoped failure/refresh behavior across `src/market_leadership/ui/cache.py` and `src/market_leadership/application/request_market_data.py`; adjust only the affected paths while keeping failures and ambiguous results out of successful caches.
- [ ] T041 [US3] Run T035–T037 and compare post-change versus T003 counts in `specs/020-progressive-loading/quickstart.md`; report cache/provider/mock invocations separately from actual HTTP, document non-history policy differences and the process-local/shared-account limitation, and do not claim a provider quota or guaranteed absence of throttling.

**Checkpoint**: US3's policy tests can start after Phase 2; full workflow verification requires
the relevant US1 and US2 integrations. US3 provider implementation must not race T038–T040
with other tasks editing the same files.

## Phase 6: Polish and Cross-Cutting Validation

- [ ] T042 Update `specs/020-progressive-loading/quickstart.md` with the exact runnable local fixture setup, test selectors, retry/timeout policy, expected outcomes and cleanup; retain explicit release gaps instead of presenting unperformed checks as passed.
- [ ] T043 Run the targeted non-live tests in `specs/020-progressive-loading/quickstart.md`, then `uv run ruff check src packages services tests`, `uv run pyright` and, when practical, `uv run pytest -m "not live" -q`; record commands, results and any baseline failures in `specs/020-progressive-loading/quickstart.md`.
- [ ] T044 Perform and record actual 1440px and 390px browser validation for all sector/industry/stock/detail flows using `tests/fixtures/progressive_loading_app.py`; verify first/intermediate frames, touch controls, color-independent states, table-local scrolling, no clipping, in-flight context changes and refresh failure in `specs/020-progressive-loading/quickstart.md`.
- [ ] T045 Review `specs/020-progressive-loading/plan.md`, `specs/020-progressive-loading/contracts/` and `specs/020-progressive-loading/quickstart.md` against the implementation for constitution compliance, provider-terms publication gate, backwards compatibility and documented configuration migration; record unresolved browser or provider-limit gaps as release blockers.

## Dependencies & Execution Order

```text
T001 -> T002, T003
T001, T002 -> T004–T008 -> T009–T016 -> T017
T017 -> US1 (T018–T025)
T017 -> US2 (T026–T034)
T017 -> US3 tests (T035–T037); US3 implementation follows relevant shared-file work
US1 T024 -> US2 T033 when both are implemented
US1 + US2 + US3 -> T042–T045
```

T009–T011 are sequential edits to the same state file; T012 precedes T013; T014 precedes
T015–T016 as applicable. Within each story, tests must fail before corresponding code is
changed, and integration follows component/service work. US3's safety essentials are already
in Phase 2; its phase audits the remaining endpoints and complete workflows. Browser checks
are release gates, not optional substitutes for automated tests.

## Parallel Examples

- **US1**: After T017, T018 and T019 can run in parallel; T020 follows the available harness.
  T021 and the test work can proceed only after the relevant failing tests are recorded.
- **US2**: After T017, T026, T027 and T028 touch separate test files and can run in parallel.
  T030 and T031 can proceed independently after their failing tests; T032 and T033 integrate
  their outputs, with T033 serialized after T024.
- **US3**: After T017, T035, T036 and T037 touch separate files and can run in parallel.
  T038 and T039 can proceed after their tests if no other active task edits the same files;
  T040 follows any concurrent work on its cache/request files.

## Implementation Strategy

1. Establish the local fixture and shared safety foundation; reuse feature 019 functionality
   where already present instead of duplicating it.
2. Deliver **MVP: US1** and independently demonstrate all three table levels with real
   intermediate browser states; do not call the entire feature complete at this checkpoint.
3. Deliver US2 for both detail entry points, then complete US3's end-to-end acquisition audit.
4. Run all cross-cutting checks and record desktop/phone evidence and remaining release gates.
