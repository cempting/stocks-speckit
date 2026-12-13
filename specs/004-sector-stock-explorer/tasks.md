# Tasks: Sector-to-Stock Explorer

> Consolidation notice (2026-11-02): [004](spec.md) owns former 003's live interface/momentum.
> Reconcile unfinished work against the consolidated spec, 006's five-column stock table and
> 010/012 migration boundaries. Existing task IDs/completion markers and test evidence are retained.

The completed score-related tasks and examples below are historical, not instructions to
restore peer scoring or manual financial cohort loads. [021](../021-company-evidence-reset/spec.md)
retires those behaviors while preserving applicable chart, catalog and navigation obligations.

**2026-11-01 presentation amendment**: Current regression tests cover clickable sector and
industry names, stable node identity despite duplicate names, hidden industry Status,
Representation, and Representation type columns, and navigation to uncovered/empty cohorts with
preserved controls.
The historical tasks below retain their original completion evidence; the current spec and
contract supersede the earlier entity-column presentation.

**2026-11-06 column amendment**: Sector Ticker and industry ETF are now internal
fields, displayed in their entity buttons rather than separate columns. Each
entity tape now has nine fields under 016; stock tapes retain five. Current execution
and regression evidence are tracked by [015 T023-T025](../015-dedicated-stock-lookup/tasks.md).
Historical completed tasks below are not instructions to restore the removed columns.

**Input**: Design documents from `/specs/004-sector-stock-explorer/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/`, and `quickstart.md`

**Tests**: Tests are included because the project constitution requires tests first and the plan defines automated acceptance evidence. Write each behavior test before its implementation and confirm it fails for the missing behavior.

**Organization**: Tasks are grouped by the three prioritized user stories. Existing application dependencies and test tooling are reused; SQLite uses Python's standard library.

## Phase 1: Setup

**Purpose**: Project initialization

No setup tasks are needed. Python dependencies, test runners, and the two-tab Streamlit entrypoint already exist.

## Phase 2: Foundational

**Purpose**: Blocking prerequisites shared by all user stories

The original foundation is completed history; current catalog, chart and company-evidence
ownership follows 010/012, 017 and 021 respectively.

## Phase 3: User Story 1 - Explore Market Leadership by Hierarchy (Priority: P1) 🎯 MVP

**Goal**: Replace the required `STOCK_MEMBERSHIP_CATALOG` runtime configuration with a populated SQLite regional universe and show the correct region, sector, industry, and member-stock hierarchy with truthful coverage and setup states.

**Independent Test**: Using a temporary database and controlled imports, verify database initialization, atomic validation/import, US region coverage, deduplicated multi-listing membership, placeholder handling, conflict reporting, and sector-to-industry-to-stock selection without stale rows. With no valid database, verify Discovery explains how to initialize and populate it.

### Tests for User Story 1

- [X] T001 [P] [US1] Add schema and repository tests in `tests/unit/infrastructure/test_region_database.py` for foreign keys, effective-date queries, region-scoped deduplication, chart representations, and the exact states `coverage_state` (`complete | partial | unverified`), `resolution_state` (`identified | placeholder`), and `classification_state` (`classified | unclassified | conflict`); verify at most one active primary listing per provider and region.
- [X] T002 [P] [US1] Add CSV/JSON validation and atomic-import tests in `tests/unit/infrastructure/test_universe_import.py` for missing classification, placeholders, duplicate listings, local-source conflicts, idempotency, and the exact import statuses `validated | committed | committed_partial | rejected`; prove rejected imports preserve the last valid database state.
- [X] T003 [P] [US1] Add CLI contract tests in `tests/integration/test_universe_admin.py` for `init`, `validate`, `import`, and approval-gated `refresh`, including nonzero failures, actionable reports, and no provider call before review approval.
- [X] T004 [P] [US1] Extend region and parent/child transition tests in `tests/unit/domain/test_progressive_selection.py` to prove stable-ID selection, region scoping, invalid-descendant clearing, and database-revision reconciliation.
- [X] T005 [P] [US1] Extend hierarchy AppTest cases in `tests/app/test_sector_stock_explorer.py` to cover database-missing/invalid/unpopulated setup guidance, region coverage disclosure, US sector-to-industry-to-stock views, and no stale rows after changing parents.

### Implementation for User Story 1

- [X] T006 [US1] Implement the SQLite schema, initialization, and focused repository queries in `src/market_leadership/infrastructure/region_database.py`; persist region, classification, sector, industry, stock, listing, membership, representation, provenance, import-run, and issue records with foreign keys, stable IDs, and the data-model effective-date and uniqueness rules.
- [X] T007 [US1] Implement reviewed CSV and JSON parsing, validation, conflict reporting, placeholder/unclassified handling, coverage updates, and atomic/idempotent writes in `src/market_leadership/infrastructure/universe_import.py`; preserve local classifications as authoritative and record live differences without overwriting them.
- [X] T008 [US1] Implement `init`, `validate`, `import`, and gated `refresh` commands in `src/market_leadership/universe_admin.py`; originally used `.data/market-universe.sqlite` by default (now `data/market-universe.sqlite`), support `--database`, require reviewed source/coverage metadata for imports, and keep refresh disabled until the single selected provider's coverage, terms, and display rights are approved.
- [X] T009 [US1] Adapt membership loading in `src/market_leadership/infrastructure/stock_membership.py` and `src/market_leadership/application/discover_sectors.py` to read active region/classification/industry records from SQLite instead of requiring `STOCK_MEMBERSHIP_CATALOG`; return each `instrument_id` once and preserve explicit missing-database, invalid-database, empty-membership, and coverage states.
- [X] T010 [P] [US1] Extend typed selection and reconciliation in `src/market_leadership/domain/progressive_selection.py` to carry stable `region_id` and `database_revision` context and clear only descendants invalidated by a region, sector, or industry change.
- [X] T011 [US1] Update `src/market_leadership/ui/workflows/discovery_page.py` to select the US region initially, show a region control when multiple regions are populated, render only the valid hierarchy stage, display reviewed coverage scope/as-of/completeness, and show actionable initialization/import guidance rather than a valid-empty-market state.
- [X] T012 [US1] Update `src/market_leadership/ui/workflows/industry_deep_dive.py` to obtain the same region-scoped memberships from the SQLite repository while retaining its current evidence and review gates.

**Checkpoint**: A reviewed local import can populate a US regional database, and Discovery can show its sector/industry/member hierarchy without requiring `STOCK_MEMBERSHIP_CATALOG`; setup, coverage, conflicts, and unresolved records remain explicit.

## Phase 4: User Story 2 - Compare Sector, Industry, and Stock Evidence (Priority: P1)

**Goal**: Show each sector, industry, and stock's own price thumbnail beside an adjacent volume thumbnail, with directional bars. The historical peer-score goal is retired under 021.

**Independent Test**: With a controlled catalog and completed histories, verify all three tapes bind both thumbnails to the row's identity and same sessions, show the 50-session average when supported, color volume bars by close direction, and retain explicit unavailable/insufficient evidence. Total Score is unavailable under 021.

**Dependency**: Requires User Story 1's database-backed hierarchy and active-member query.

### Tests for User Story 2

- [X] T013 [P] [US2] Add or extend domain tests in `tests/unit/domain/test_stock_chart.py` for row-bound preview series, 50-session averages over exactly 50 completed closes, identical price/volume sessions, and `up`/`down`/`neutral` direction including first, unchanged, and indeterminate observations.
- [X] T014 [P] [US2] Extend component tests in `tests/unit/ui/test_progressive_tape.py` to verify separate adjacent price and volume columns for sector, industry, and stock rows, the directional-color explanation, and independent missing-price, missing-volume, and insufficient-average states.
- [X] T015 [P] [US2] Extend provider/cache integration tests in `tests/integration/test_stock_evidence.py` to prove only verified active listings in the selected region/industry are requested, placeholders are skipped, histories are not borrowed across rows, and financial evidence loads only on explicit intent for the complete eligible cohort.
- [X] T016 [US2] Extend AppTest coverage in `tests/app/test_sector_stock_explorer.py` to verify chart-column adjacency and row identity in all three stages, directional legend wording, and visible unavailable states without hiding otherwise valid rows.

### Implementation for User Story 2

- [X] T017 [US2] Extend chart evidence calculation in `src/market_leadership/domain/stock_chart.py` to produce each entity's same-session close, 50-session average, volume, and close-to-close direction series; compute averages from exactly 50 completed closes and retain available evidence when another series is insufficient.
- [X] T018 [US2] Update `src/market_leadership/ui/components/progressive_tape.py` to render row-specific price and separate adjacent volume thumbnails for all tape types, use green for up, red for down, and neutral for unchanged/unknown direction, and identify the colors as price-direction indications rather than verified buyer/seller activity.
- [X] T019 [US2] Scope member price-history loading in `src/market_leadership/application/load_stock_history.py` and successful response caching in `src/market_leadership/ui/cache.py` to verified active listings for the selected region and industry; preserve per-instrument failures and do not request unresolved placeholders.
- [X] T020 [US2] Connect database-backed eligible memberships to score loading in `src/market_leadership/application/score_industry.py` and `src/market_leadership/ui/workflows/discovery_page.py`; retain the existing 001 Quality, Growth, and Cash Flow peer-score contract, load only after explicit user intent, score the full eligible cohort before display filtering, and expose partial/insufficient/error states.

**Checkpoint**: Each visible row has its own adjacent price and volume evidence, with correct 50-session and direction semantics. Former score acceptance is superseded by 021.

## Phase 5: User Story 3 - Inspect an Individual Stock (Priority: P2)

**Goal**: Open the selected stable stock identity in a detailed view with its own price/volume chart and 50/150-session averages; selected-company evidence follows 021.

**Independent Test**: Select a known instrument from a controlled regional database, verify detail identity and chart values/states, then return to the same valid region, sector, and industry context.

**Dependency**: Requires stable member identities and eligible stock history; company evidence has its own 021 identity requirements.

### Tests for User Story 3

- [X] T021 [P] [US3] Extend chart-domain tests in `tests/unit/domain/test_stock_chart.py` to verify 50- and 150-session simple averages use exactly that many completed observations and each insufficient series is represented independently, not as zero.
- [X] T022 [P] [US3] Extend detail AppTest cases in `tests/app/test_stock_detail.py` to verify activation opens the same stable `instrument_id`, presents the matching three peer scores and explicit missing-evidence states, and returns to the prior valid hierarchy context.

### Implementation for User Story 3

- [X] T023 [US3] Update `src/market_leadership/ui/components/stock_detail.py` to render the selected instrument's own completed price/volume history and 50/150-session averages, identify each unavailable series independently, and show the same Quality, Growth, and Cash Flow score states as the stock tape.
- [X] T024 [US3] Wire stable stock-row activation, stale-ID validation, detail return, and context preservation in `src/market_leadership/ui/workflows/discovery_page.py`; retain valid region/sector/industry selections and clear only the stock-detail selection on return.

**Checkpoint**: Activating a stock opens that exact security's detail view, and returning restores its valid Discovery context.

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Keep operational guidance and regression evidence aligned with the implementation.

- [X] T025 [P] Update `specs/004-sector-stock-explorer/contracts/universe-management-cli.md` and `specs/004-sector-stock-explorer/quickstart.md` to document the implemented reviewed-file inputs, database lifecycle, import/validation commands, approval gate, and focused verification workflow.
- [X] T026 Run the focused feature tests and quality checks from `specs/004-sector-stock-explorer/quickstart.md`, then run `uv run ruff check src/market_leadership tests`, `uv run pyright`, and `uv run pytest -m "not live"`; resolve feature-caused failures without weakening existing checks.

## Phase 7: Preserve the Accepted Sector Performance Baseline

**Scope**: Reverse-document the existing implementation under FR-025-FR-032 / SC-012-SC-015,
not rebuild it. Completed items record inspected implementation and existing evidence, not
newly executed code changes. Preserve all earlier task IDs and completion history.

### Completed implementation and reconciliation

- [X] T027 [US2] Record the accepted heading/controls, labels/order, chart size, period/basis behavior, colors, ETF basis, and explicit change-approval rule in `specs/004-sector-stock-explorer/spec.md`, `specs/004-sector-stock-explorer/plan.md`, and `specs/004-sector-stock-explorer/contracts/progressive-discovery.md`; retain this feature and leave runtime code unchanged during reconciliation.
- [X] T028 [US2] Preserve the implemented left/middle/right header and namespaced control persistence in `src/market_leadership/ui/workflows/discovery_page.py`; existing defaults/options/navigation checks are in `tests/app/test_sector_stock_explorer.py`.
- [X] T029 [US2] Preserve inclusive calendar-window cropping after SMA/direction calculation in `src/market_leadership/ui/components/progressive_tape.py`; all five windows, warmup, first-visible direction, and empty-window behavior are covered by `tests/unit/ui/test_progressive_tape.py`.
- [X] T030 [US2] Preserve 84-pixel height and nominal 135-pixel width for price with/without SMA and volume in `src/market_leadership/ui/components/progressive_tape.py`; exact chart-spec dimensions are covered by `tests/unit/ui/test_progressive_tape.py`.
- [X] T031 [US2] Preserve shared light/dark per-period/per-sign colors, two-decimal percentages, neutral zero, and uncolored missing values in `src/market_leadership/ui/performance_table.py` and `src/market_leadership/ui/components/progressive_tape.py`; existing checks are in `tests/unit/ui/test_progressive_tape.py` and `tests/unit/ui/test_performance_table.py`.
- [X] T032 [US2] Preserve Ticker and the independence of preview windows from the five returns in `src/market_leadership/ui/workflows/discovery_page.py`; existing tests in `tests/app/test_sector_stock_explorer.py` prove the heading and unchanged sufficient returns for short/long windows.
- [X] T033 [US2] Document reviewed ETF setup and implemented controls/formatting in `specs/004-sector-stock-explorer/quickstart.md`; reconcile `specs/004-sector-stock-explorer/checklists/requirements.md` without treating ignored local database contents as clean-checkout defaults.

### Remaining regression protection (no presentation changes)

- [X] T034 [US2] Extend `tests/app/test_sector_stock_explorer.py` and `tests/integration/test_region_discovery.py` with deterministic baseline assertions for complete ordered sector/industry columns, cleared-control defaults, and all 11 FR-032 mappings; use temporary databases to prove effective-date filtering, missing-mapping states, and unchanged membership counts. Do not seed runtime fallback mappings or modify UI behavior to pass tests.
- [X] T035 [US2] After T034, run focused tests from `specs/004-sector-stock-explorer/quickstart.md` and verify a fresh browser session at a wide viewport retains heading/period/basis order, both 84-pixel plots, colored percentages, and all five selectable windows. Record observed results in `specs/004-sector-stock-explorer/quickstart.md`; report discrepancies rather than redesigning the baseline.

**Dependencies**: T027 records accepted behavior from T028-T032 and follows original US2 work
(T017-T020). T033 follows T027. T034 follows T027-T033; T035 follows T034.
T028-T032 are completed implementation history, not instructions to replace the UI.
The original reconciliation implemented no runtime changes. T034-T035 were subsequently
completed during convergence implementation; the quickstart records automated and browser evidence.

## Dependencies & Execution Order

The original completed phase graph, parallel examples and SQLite/score delivery strategy
are historical; see the [original backlog](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/004-sector-stock-explorer/tasks.md).
For current work follow the remaining task dependencies and the owning 010/012 catalog,
016 presentation, 017 chart and 021 company-evidence plans. Preserve test-first ordering
and do not parallelize edits to the same file.

## Notes

- Every task uses the required checklist format: unchecked checkbox, sequential ID, optional `[P]`, story label for story tasks, and exact file path(s).
- The live membership refresh remains disabled until the single selected provider passes the required coverage, terms, and display-rights review; tasks must not select or substitute an unreviewed provider.
- No source-priority merge, fabricated classification, proxy-chart substitution, or score aggregate is introduced.

## Phase 8: Convergence

Assessment date: 2026-10-30. These tasks address verified implementation gaps; they do not
authorize a redesign of FR-025-FR-032. Retain all earlier task IDs, checkbox states, and the
accepted Sector performance layout, dimensions, controls, labels, palettes, and calculations.
The existing feature suite passed 74 tests, but targeted temporary-database/provider checks
reproduced the gaps below. Live membership refresh remains approval-gated as planned; this
phase does not authorize enabling it or selecting a new provider.

- [X] T036 [US2] CRITICAL — Fix unsuccessful member-history caching and refresh persistence in `src/market_leadership/ui/cache.py`: an empty provider response is cached as an unavailable batch, a forced refresh returns recovered evidence, and the next ordinary call returns the old unavailable batch. Cache only successful evidence, keep per-member failures explicit and retryable, and replace/invalidate the matching successful-cache entry on refresh without clearing unrelated scopes. Add recovering-provider, partial-batch, and refresh-then-rerun regressions in `tests/integration/test_stock_evidence.py` per Constitution application constraint on successful-only caching and scoped refresh, T019 (contradicts). Finding F1.

- [X] T037 [US2] CRITICAL — Remove hidden industry-proxy history requests when the stock tape/detail is active in `src/market_leadership/ui/workflows/discovery_page.py`; a controlled stock-tape navigation currently requests `('SPY', 'PPP')` for an invisible industry proxy before requesting member symbols `('AAA', 'BBB')`. Restrict requests to evidence required by the active view, retaining any benchmark request needed for the visible provenance/freshness contract, all explicit score-load gates, and the accepted header/control presentation. Add recording-provider tests for stock-tape/detail navigation in `tests/app/test_sector_stock_explorer.py` and `tests/integration/test_stock_evidence.py` per Constitution IV and the application active-view request constraint, plan: Phase 1 data flow steps 2-5 (contradicts). Finding F2.

- [X] T038 [US1] Deduplicate effective-dated membership results by stable `instrument_id` in `src/market_leadership/infrastructure/region_database.py` and reconcile accepted overlapping same-industry records in `src/market_leadership/infrastructure/universe_import.py` without losing listing/source history. Two reviewed listings for the same instrument, with membership starts in 2020 and 2021, currently return two member rows on 2026-10-30 because `SELECT DISTINCT` includes membership dates. Add differing-start/overlapping-period and multi-listing tests in `tests/unit/infrastructure/test_region_database.py` and `tests/integration/test_region_discovery.py`; prove each stock is returned/scored once and historical queries remain correct per FR-016, SC-006, US1/AC7, T001/T006/T009 (partial). Finding F3.

- [X] T039 [US1] Make row quarantine and rejected publication atomic in `src/market_leadership/infrastructure/universe_import.py`: validate identity/listing conflicts before publishing dependent records or use transactional row isolation, and preserve the prior published hierarchy, stocks, memberships, coverage, and revision when no rows are accepted. A rejected conflicting listing currently leaves an orphan stock and new sector, while rejected classification input changes region coverage metadata. Keep actionable import-run/issues audit records without publishing rejected data. Add database-snapshot regressions for all-rejected and mixed accepted/quarantined inputs in `tests/unit/infrastructure/test_universe_import.py` per T002/T007, plan: atomic import/publication decision and referenced data-model rejection invariant (contradicts). Finding F4.

- [X] T040 [US1] Reconcile stored stock states after reviewed imports in `src/market_leadership/infrastructure/universe_import.py` rather than leaving the first `INSERT OR IGNORE` state forever: a placeholder receiving a verified listing remains `placeholder` and is still excluded from live requests; likewise an unclassified stock receiving reviewed membership must reflect its accepted classification. Preserve stable identity, report conflicting changes, and do not downgrade already verified/classified evidence on an incomplete later row. Add promotion/state-coherence tests in `tests/unit/infrastructure/test_universe_import.py` and request-eligibility tests in `tests/integration/test_stock_evidence.py` per FR-021, US1/AC8, T006/T007/T019 (partial). Finding F5.

- [X] T041 [US1] Make reviewed-file validation detect existing local-source conflicts using the target `--database` in `src/market_leadership/universe_admin.py` and `src/market_leadership/infrastructure/universe_import.py`. Currently the validate command accepts a database option but never consults it, so a file that conflicts with stored reviewed membership reports zero conflicts before import rejects it. Share conflict checks with import, also detect inconsistent identity/name/parent values within input, and keep validation read-only and usable before database initialization. Add CLI and importer regressions in `tests/integration/test_universe_admin.py` and `tests/unit/infrastructure/test_universe_import.py` per FR-023, US1/AC11, T002/T003/T007 (partial). Finding F6.

- [X] T042 [US1] Restore persisted conflict diagnostics and enforce matching review/import context on idempotent replay in `src/market_leadership/infrastructure/universe_import.py` and, if required, `src/market_leadership/infrastructure/region_database.py`. A repeated database-conflicting file currently keeps `rejected` status but returns zero conflicts and no issues because only fresh parse issues are returned. Validate source/approval/region/classification context before the early return; preserve accurate original row issues/counts with `inserted_rows=0`, and document any necessary schema migration without overwriting existing databases. Add repeat-partial/rejected and changed-context tests in `tests/unit/infrastructure/test_universe_import.py` and `tests/integration/test_universe_admin.py` per T002/T007/T025 and plan: idempotent imports with reviewed provenance (partial). Finding F7.

- [X] T043 [US2] Preserve independent price/volume evidence end-to-end in `src/market_leadership/application/load_stock_history.py`, `src/market_leadership/domain/stock_chart.py`, and `src/market_leadership/ui/components/stock_detail.py`, with necessary wiring in `src/market_leadership/ui/workflows/discovery_page.py`. Valid closes with missing volume currently become an empty insufficient history, hiding both price and latest-price evidence; detail also gates all chart rendering on price availability. Preserve validated available series, identify only affected series as unavailable/insufficient, and show independently usable volume without fabricating prices. Add pipeline/detail tests in `tests/integration/test_stock_evidence.py`, `tests/unit/domain/test_stock_chart.py`, and `tests/app/test_stock_detail.py` per FR-011/FR-017, US2/AC5, US3/AC4, T014/T019/T023 (partial). Finding F8.

- [X] T044 [US2] Expose insufficient/unavailable 50-session SMA state within existing price-chart cells in `src/market_leadership/ui/components/progressive_tape.py` while retaining the available price line, 84-pixel plot height, current column order, and all baseline controls/colors. Currently `build_price_thumbnail` silently returns a price-only chart when no SMA exists, with no row-specific insufficiency indication despite the shared SMA heading. Add component/AppTest coverage for short histories and cropped windows with/without valid warmup in `tests/unit/ui/test_progressive_tape.py` and `tests/app/test_sector_stock_explorer.py` per FR-019, US2/AC5, T014/T018 (partial). Finding F9.

- [X] T045 [US1] Select active classifications by the requested as-of date in `src/market_leadership/infrastructure/region_database.py` and wire that date consistently through `src/market_leadership/infrastructure/stock_membership.py`, `src/market_leadership/ui/workflows/discovery_page.py`, and `src/market_leadership/ui/workflows/industry_deep_dive.py`. `get_classification_id` currently selects the newest classification without effective-date filtering; a future 2030 classification hides valid 2026 sectors and can make historical membership look empty. Add future/expired/current classification and historical-navigation tests in `tests/unit/infrastructure/test_region_database.py`, `tests/integration/test_region_discovery.py`, and `tests/app/test_sector_stock_explorer.py` per FR-014/FR-016, T001/T006/T009, plan: dated database-query semantics (partial). Finding F10.

- [X] T046 [US1] Preserve truthful region-wide coverage scope across accepted imports in `src/market_leadership/infrastructure/universe_import.py` and `src/market_leadership/infrastructure/region_database.py`: source-specific provenance must not unconditionally replace the region's combined reviewed scope, especially when importing the 11 unclassified chart ETF listings after exchange memberships. Retain source coverage records, preserve partial/unverified completeness semantics, and add sequential exchange/chart-only import tests in `tests/unit/infrastructure/test_universe_import.py` plus coverage-disclosure checks in `tests/integration/test_region_discovery.py` per FR-024, SC-011, US1/AC12, T007/T011 (contradicts). Finding F11.

- [X] T047 [US2] Complete the already-pending T034 then T035 preservation checks rather than creating a parallel redesign: add exact ordered sector/industry label, cleared-control default, and all-11-reviewed-mapping assertions in `tests/app/test_sector_stock_explorer.py` and `tests/integration/test_region_discovery.py`, including effective-date/missing-mapping behavior and unchanged stock memberships. After relevant convergence fixes, run the focused quality gates, verify the existing wide-screen header/controls, both 84-pixel plots, colored percentages, and all five periods in a fresh browser session, and record actual results in `specs/004-sector-stock-explorer/quickstart.md`. Use temporary reviewed test inputs, not runtime fallback mappings; report any baseline discrepancy without silently redesigning it per T034/T035, FR-025-FR-032, SC-014/SC-015, plan: preservation evidence (partial). Finding F12.

### Convergence dependencies and validation

- T039 precedes T040-T042 and T046 because accepted/quarantined publication boundaries must be
  correct before state, replay, and coverage reconciliation. T038 can be assessed independently,
  but coordinate edits to the same importer/repository files.
- T036 and T043 must be validated together for partial-series caching and refresh behavior;
  neither is permission to hide failed members or repeat successful requests unnecessarily.
- T037, T044, and T045 must preserve FR-025-FR-032 while correcting data/request/state behavior.
- T047 follows T036-T046 and completes existing T034 before existing T035. Keep the original
  T034/T035 entries and update their checkboxes only when their evidence is actually complete.
- Write reproducing tests before fixes. Run focused importer/repository/CLI, cache/history,
  component, and AppTest selectors for each affected behavior, then Ruff, Pyright, and the
  non-live regression suite. Use temporary databases and injected providers/clocks; never
  delete or rebuild a user's populated database as a test shortcut.

## Phase 9: Discovery Navigation Layout Amendment (2026-12-13)

**Scope**: Implement only the approved layout amendment in
[plan](plan.md#2026-12-13-discovery-navigation-layout-plan), [spec](spec.md),
[view model](data-model.md#2026-12-13-discovery-navigation-view-model), and
[UI contract](contracts/progressive-discovery.md). Existing T001-T047 and their
completion markers remain historical evidence, not instructions to restore superseded
headings or rerun retired database work. The original US1-US3 labels below map to this
feature's existing user stories; no new user story is implied.

### Phase 9.1: Setup

The existing Python 3.12/Streamlit environment, test tooling, catalog fixtures and provider
fixtures are sufficient. No project initialization, package installation, database change,
or additional dependency is required.

### Phase 9.2: Foundational regressions (all stories)

Write the shared regressions below before editing the application. Each task modifies a
different test file and can be performed in parallel. Use controlled fixtures, not a live
provider or user-owned data.

- [X] T048 [P] Update `tests/app/test_sector_stock_explorer.py` to assert the selected `Region / Sector / Industry / Stock` path and slash separators, current-level text and clickable ancestors, no separate list headings, empty and unresolved states, stable-ID descendant clearing, and preservation of date, period, basis and loaded context on return.
- [X] T049 [P] Update `tests/app/test_market_selection.py` to assert that the existing controls are in the same navigation group as breadcrumbs, appear once per rerun, retain `1w`, `1m`, `3m`, `6m`, `1y` / `3m` and `Absolute`, `vs S&P 500` / `Absolute`, and retain state across list navigation, cleared selections and reruns.
- [X] T050 [P] Update `tests/app/test_discovery.py` to assert source, requested date, observed date or `UNAVAILABLE`, and adjusted-bars disclosure follow the applicable sector/industry list; verify stale warnings, controlled load errors, per-row evidence and no extra provider calls on an unchanged rerun.
- [X] T051 [P] Update `tests/app/test_stock_detail.py` to verify full selected-stock breadcrumb and ancestor return while thumbnail period, performance basis, shared source caption and list headings remain hidden in stock detail; preserve existing chart, company evidence, continuity and failure assertions.
- [X] T052 Run the focused new or revised layout cases in `tests/app/test_sector_stock_explorer.py`, `tests/app/test_market_selection.py`, `tests/app/test_discovery.py`, and `tests/app/test_stock_detail.py` against the pre-change implementation; record that the intended new layout assertions fail for the expected reasons before starting T053-T056, without treating unrelated failures as expected.

### Phase 9.3: User Story 1 - Explore Market Leadership by Hierarchy (P1, MVP)

**Goal**: Make the selected path identify the current list without a separate list heading,
while keeping existing navigation and state semantics.

**Independent test**: Navigate a controlled region through sector, industry, stock and each
ancestor, including a sector without industries and an empty or unresolved stock list.
Verify the correct slash-separated path, one active view, stable selections and no stale rows.

- [X] T053 [US1] Update breadcrumb/list rendering in `src/market_leadership/ui/workflows/discovery_page.py` so that `region` is “always present for an active path”, `sector` “requires region”, `industry` “requires sector”, and `stock` “requires industry”; show only selected levels in region/sector/industry/stock order with `/` separators, preserve full catalog labels and native ancestor callbacks, and remove `Sector performance`, `Industry momentum`, and `Contained stocks` list headings in all normal and empty-list branches.

**Checkpoint**: The path alone identifies each list, ancestors clear only invalid descendants,
and list membership and selected-stock identity remain unchanged.

### Phase 9.4: User Story 2 - Compare Sector, Industry, and Stock Evidence (P1)

**Goal**: Align the applicable existing controls with the path and move informational
provenance below entity lists without changing evidence, calculations or error handling.

**Independent test**: With controlled histories, switch period and basis on each applicable
list, navigate away and back, and inspect results, source ordering, stale/error states and
provider calls; compare controls and displayed evidence against the pre-change behavior.

- [X] T054 [US2] Integrate the breadcrumb and existing controls into one responsive group in `src/market_leadership/ui/workflows/discovery_page.py`: `thumbnail_period` is “available on lists where currently rendered; default `3m`”, and `performance_basis` is “rendered on sector/industry lists only; preserved across the stock list, default `Absolute`”; retain keys, choices, callbacks, empty-selection defaults, return calculations and a single native widget instance, with one row at 1440px for typical labels and accessible wrapping/stacking on narrow screens.
- [X] T055 [US2] Relocate the existing shared source caption in `src/market_leadership/ui/workflows/discovery_page.py` so `source_disclosure` contains “source, requested date, observed date or unavailable state, and adjusted-bars text” and is “displayed after the applicable entity list”; retain its existing conditional visibility, per-row evidence, immediate actionable errors and stale warnings, cache semantics, provider requests and disabled price-permission behavior.

**Checkpoint**: Sector/industry lists have both controls; the stock list has only its
existing thumbnail control. Lists, performance values and availability disclosures retain
their established semantics.

### Phase 9.5: User Story 3 - Inspect an Individual Stock (P2)

**Goal**: Keep stock detail and return navigation intact under the revised breadcrumb layout.

**Independent test**: Open a verified and an unresolved stock, inspect the full selected
path and detail/error states, then return to industry, sector and region; verify detail
controls, charts, evidence, and valid prior selections remain unchanged.

- [X] T056 [US3] Integrate and verify the selected-stock path through `src/market_leadership/ui/workflows/discovery_page.py` and `tests/app/test_stock_detail.py`: keep stock as the non-clickable current level, preserve each ancestor return action and loaded context, and retain existing hidden list controls and shared caption, chart, company evidence, continuity and failure behavior; change only wiring needed by T053-T055.

**Checkpoint**: Detail remains usable and no stock-detail control or disclosure is added.

### Phase 9.6: Polish and cross-cutting validation

- [X] T057 Run the focused test command in `specs/004-sector-stock-explorer/quickstart.md`, including `tests/app/test_progressive_tabs.py`, and fix layout-caused failures without weakening unchanged chart, detail, loading, price-authority or navigation coverage.
- [X] T058 Run the Ruff, Pyright and offline pytest commands in `.github/workflows/data-contracts.yml` against the changed `src/market_leadership/ui/workflows/discovery_page.py` and test suite; address layout-caused failures and report any pre-existing failures explicitly.
- [ ] T059 Execute the real-browser matrix in `specs/004-sector-stock-explorer/quickstart.md` at 1440px, 390px, 640px and 641px in both themes: verify the desktop single row, narrow reflow, full long labels, touch/keyboard actions, chart readability, no page-level horizontal scrolling, local table scrolling, empty/error states, unchanged controls, source placement and request reuse; record actual viewport, workflow, result and unresolved gaps in that guide.
- [X] T060 Measure cached navigation/control interaction p95 with up to 100 displayed entities using controlled catalog/provider data as required by `specs/004-sector-stock-explorer/plan.md`; verify p95 is at most 2 seconds and requests do not exceed existing active-view behavior, and record method, sample count, result and any limitation in `specs/004-sector-stock-explorer/quickstart.md`.

### Dependencies and parallel execution

- T048-T051 are independent, touch different test files, and may run in parallel. T052
  follows all four and blocks source edits; do not mark it complete without observed
  pre-implementation failures attributable to the new requirements.
- T053 follows T052. T054 follows T053 because it composes the active path with controls;
  T055 follows T054 to avoid overlapping edits to the same workflow. T056 follows T053-T055
  and must retain stock-detail behavior rather than adding new features.
- T057 follows T053-T056; T058 follows T057. T059 and T060 follow T057 and may run
  independently only if their fixtures and result recording do not collide. Both are
  required before claiming responsive and performance acceptance.
- Example parallel test batch: T048, T049, T050 and T051. Runtime work in T053-T056 is
  sequential because it touches the same workflow file; never parallelize those edits.

### Implementation strategy

Deliver the US1 path and navigation first as the MVP, followed by US2 control/provenance
placement and US3 stock-detail continuity. Run the independent tests at each checkpoint,
then complete the full quality, real-browser and performance gates. Do not report the
amendment as complete when a required viewport or performance measurement is unavailable.

## Phase 10: Discovery Stock Pagination Amendment (2026-12-13)

**Scope**: Implement the pagination requirements in [spec](spec.md#pagination-acceptance-requirements),
[plan](plan.md#2026-12-13-discovery-stock-pagination-plan),
[data model](data-model.md#2026-12-13-stock-pagination-view-model),
[UI contract](contracts/progressive-discovery.md#stock-list-pagination-planned), and
[quickstart](quickstart.md#2026-12-13-stock-pagination-validation-planned). Preserve the
T001-T060 history, including the unresolved T059 layout-browser acceptance gap. This
amendment applies only to Discovery's industry stock list; Find a stock, sector and industry
tapes, and stock-detail controls do not gain pagination. Do not alter source-permission
checks or claim to resolve the separately documented feature 021 cohort-scoring discrepancy.

### Phase 10.1: Setup

The existing Python 3.12 environment, Streamlit and test tooling are sufficient. No new
dependency, catalog migration, external service, or user-owned data mutation is required.

### Phase 10.2: Foundational fixtures and test-first regressions

- [ ] T061 Extend `tests/fixtures/catalogs/ui.py` with an opt-in temporary reviewed catalog fixture builder for configurable member counts including at least 121 distinct, stably ordered instrument IDs, unique verified provider symbols and unresolved placeholders; use existing catalog publication helpers, deterministic dates, and no user-owned files or live data.
- [ ] T062 Extend `tests/fixtures/progressive_loading_app.py` to opt into T061's multi-page catalog for browser validation without changing its default fixture behavior; retain isolated temporary files and network-disabled controlled providers.
- [ ] T063 [P] Add pagination contract regressions to `tests/app/test_sector_stock_explorer.py` using T061: verify `20`, `50`, `100`, `All` in order with default `20`; 0, 1, 20, 21, 50, 100 and 121 members; exact ordered, deduplicated coverage across pages; inclusive ranges/totals; empty state; boundary actions; uncapped `All`; page-size first-visible anchoring including page 3 at 20 to page 1 at 50; context reset, membership shrink/clamp, reruns, and no controls on sector/industry lists.
- [ ] T064 [P] Add recorded-provider pagination regressions to `tests/app/test_discovery.py` using T061: assert loading placeholders, batch history and verified listing-window requests include only eligible visible-page symbols; placeholders make no price requests; next/previous, overlapping sizes, warmed-page return, explicit refresh, controlled failure and retry preserve cache/error semantics; distinguish benchmark, selected-detail and non-chart calls from list chart requests.
- [ ] T065 [P] Add multi-page stable-identity and detail-return regressions to `tests/app/test_stock_detail.py` using T061: open a verified member and an unresolved placeholder from later pages, assert the correct instrument rather than a full-list row offset, verify full-membership revalidation, page/size/date/period preservation on return, invalid-descendant clearing, and unchanged detail chart, evidence and failure behavior.
- [ ] T066 [P] Add or extend `tests/app/test_stock_lookup.py` to verify Find a stock keeps its existing query, identity/listing selection and detail behavior without pagination controls or new chart prefetch; do not change the lookup workflow.
- [ ] T067 Run the new T063-T065 cases against the pre-pagination implementation in `tests/app/test_sector_stock_explorer.py`, `tests/app/test_discovery.py`, and `tests/app/test_stock_detail.py`; record in `specs/004-sector-stock-explorer/quickstart.md` which cases fail specifically because pagination or page-scoped loading is missing, and resolve unrelated fixture failures before application edits.

### Phase 10.3: User Story 1 - Explore Market Leadership by Hierarchy (P1, MVP)

**Goal**: Navigate the complete reviewed stock membership through native page controls
without changing hierarchy identity, ordering or non-stock views.

**Independent test**: For a controlled 121-member industry, traverse every page and each
page size, check first-visible anchoring and context reset/clamping, and compare the
concatenated stable IDs against the complete reviewed membership.

- [ ] T068 [US1] Implement native list pagination and namespaced session-state reconciliation in `src/market_leadership/ui/workflows/discovery_page.py`: `pagination_context` is “Active region/classification, industry node and requested date; a change resets page to 1”; `page_size` is “One of `20`, `50`, `100`, `All`; initial value `20`, retained across contexts during the session”; and `page` is “One-based positive integer; clamped to the last valid page after membership changes”; use the existing stable instrument-ID order, offset formula in `specs/004-sector-stock-explorer/data-model.md`, one set of labeled page-size/previous/next widgets, accurate inclusive range/total and disabled boundaries, no bogus empty range, and responsive reflow.

**Checkpoint**: All members are reachable exactly once in stable order, size changes keep
the old first-visible member in view, and empty or changed contexts cannot leave stale pages.

### Phase 10.4: User Story 2 - Compare Sector, Industry, and Stock Evidence (P1)

**Goal**: Load list chart evidence only for visible members, retaining existing caching,
chart quality, error reporting and unrelated evidence semantics.

**Independent test**: Record list-history and verified-window symbol sets while visiting,
revisiting and refreshing pages containing eligible and unresolved members; compare
against the visible slice and verify failures are explicit and retryable.

- [ ] T069 [US2] Update `src/market_leadership/ui/workflows/discovery_page.py` to derive `members` as “Complete deduplicated `StockRow` tuple in existing stable instrument-ID order; authority for selection and total count” and `visible_members` as “Contiguous slice of `members`; only its eligible symbols are requested for list chart history”; use the slice for `stock_loading_rows`, `load_member_history`, `_load_verified_window`, `StockTapeRow` construction and tape rendering, retain per-symbol/context caching and explicit failure/retry behavior, refresh only visible list charts, and never request an unresolved placeholder or treat a page as the full peer cohort.

**Checkpoint**: Chart requests and loading rows follow the visible page, without changing
the existing benchmark/entity, non-chart evidence, or score-comparison contracts.

### Phase 10.5: User Story 3 - Inspect an Individual Stock (P2)

**Goal**: Open the exact stock from any page and return to the same valid list context.

**Independent test**: Open a verified member and an unresolved placeholder on a later
page, check their identity and detail states, then return and confirm page, size, date,
thumbnail period and valid cached history remain.

- [ ] T070 [US3] Update `src/market_leadership/ui/workflows/discovery_page.py` to keep `selected_stock` as “Stable instrument ID checked against all `members`, not the visible slice's ordinal; detail return retains a valid page”; resolve clicks through the visible member ID, validate a selected stock against full membership before page-local rendering, load detail only for the selected stock under existing detail rules, and preserve return, chart, company-evidence and error behavior.

**Checkpoint**: Page-local row positions cannot select another stock, including after a
size or catalog change; returning from detail retains the valid page.

### Phase 10.6: Polish and cross-cutting validation

- [ ] T071 Run the focused automated command in `specs/004-sector-stock-explorer/quickstart.md` after T068-T070, including `tests/app/test_stock_lookup.py` and `tests/unit/ui/test_progressive_tape.py`; fix pagination-caused failures without weakening unchanged coverage.
- [ ] T072 Run Ruff, Pyright, the non-live pytest suite and wheel builds from `.github/workflows/data-contracts.yml` against the final changes; report any pre-existing failures and the separately documented 021 discrepancy rather than expanding this scope.
- [ ] T073 Execute the actual-browser pagination matrix in `specs/004-sector-stock-explorer/quickstart.md` using the opt-in controlled fixture in `tests/fixtures/progressive_loading_app.py`: at 1440px and 390px in both themes verify page-size/previous/next controls, ranges, later-page detail return, keyboard and touch, long labels, charts, local table scrolling, empty and failed-load states, and no clipped controls or page-level horizontal overflow; record actual observations and unresolved gaps in the guide.
- [ ] T074 Update `specs/004-sector-stock-explorer/quickstart.md` with completed automated and browser evidence, including viewport, workflow, request/cache observations and any gaps; distinguish list chart requests from benchmark, selected-detail and other evidence requests, and do not claim browser or feature 021 acceptance without evidence.

### Dependencies and parallel execution

- T061 precedes T062-T065 because they use the shared controlled catalog; T062 enables
  the later browser check. Once T061 is complete, T063-T066 touch different files and can
  run in parallel. T067 follows T063-T065 and blocks T068-T070 until the intended
  pre-implementation failures are recorded. T066 is an independent scope guard.
- T068 precedes T069 and T070: the visible slice and pagination state must exist before
  acquisition and detail integration. T069 precedes T070 because both edit the same
  workflow and the detail branch must not repeat list-wide chart loading.
- T071 follows T068-T070 and T066; T072 and T073 follow T071. Run T072 and T073 in
  parallel only when test/browser processes and temporary fixtures are isolated. T074
  follows both, and T073/T074 must not edit the guide concurrently.
- Parallel example after T061: T063, T064, T065, T066. All source edits T068-T070 are
  sequential because they modify `src/market_leadership/ui/workflows/discovery_page.py`.

### Implementation strategy

Deliver US1's page navigation as the MVP increment, then complete US2's page-scoped
acquisition and US3's stable detail handoff before claiming the pagination feature is
ready. Run the focused regression, CI and real-browser gates; leave incomplete browser
checks unchecked and report their gaps. Preserve the existing T059 status separately.
