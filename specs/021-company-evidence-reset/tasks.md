---
description: "Test-first implementation tasks for the company evidence reset"
---

# Tasks: Company Evidence Reset

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md),
[data-model.md](data-model.md), [acquisition contract](contracts/company-evidence-acquisition.md),
[UI contract](contracts/company-evidence-ui.md), and [quickstart.md](quickstart.md).

**Tests**: The specification defines independently testable scenarios and the constitution
requires tests first. Write each phase's tests and observe the expected failures before
implementing it. Use synthetic data; do not make uncontrolled live provider requests.

**Format**: `[P]` indicates tasks in the same execution wave that have no unfinished
dependencies and do not edit the same files. `[US1]`, `[US2]`, and `[US3]` identify the
specification's three P1 stories.

## Phase 1: Setup

**Purpose**: Establish a safe baseline and controlled fixtures without changing dependencies.

- [ ] T001 Inventory company-evidence and scoring imports, entry points, cache schemas, persisted paths, dependent tests, and unfinished obligations in features 001/002/006/011/012/013/014/017/019/020; record the exact shared price/identity versus company-only boundaries and current revision in `specs/021-company-evidence-reset/quickstart.md`.
- [ ] T002 Create deterministic two-issuer, reviewed-association, fake-clock, synthetic price/profile/cash-flow and held-request fixtures in `tests/fixtures/company_evidence_reset.py`; include controls for separate profile and statement outcomes and request counts.
- [ ] T003 Run and record the existing focused price-authority, issuer, chart and list baseline in `specs/021-company-evidence-reset/quickstart.md`, using `tests/unit/test_price_request_context.py`, `tests/integration/test_stock_membership.py`, `tests/app/test_discovery.py`, and `tests/app/test_stock_lookup.py`; record existing failures rather than claiming success.
- [X] T044 Reconcile superseded company-evidence and financial-score specifications, plans, contracts, backlogs, educational references and `specs/README.md`, including mixed documents for features 001/004/006/010/012/013/015/017/018/019/020 and the 002/005/011/014 redirects. Align affected UI specifications and plans with the constitution's responsive requirements before UI implementation. Preserve historical records and unrelated obligations without marking unimplemented prior tasks complete. Documentation reconciliation does not establish implementation or browser acceptance; see `specs/021-company-evidence-reset/quickstart.md`.

## Phase 2: Foundational Prerequisites

**Purpose**: Establish identity, caching, bounded execution, and price-authority separation
before any story integrates the new workflow.

### Tests first

- [ ] T004 [P] Add identity-context tests in `tests/unit/test_company_evidence_reset_identity.py` for nullable issuer IDs, independently reviewed dated associations, current catalog revision, conflicting/absent provider corroboration, ticker reuse, and statement-period continuity.
- [ ] T005 [P] Add cache and execution-boundary tests in `tests/integration/test_company_evidence_reset_foundation.py` for one-hour freshness, exact request identity, pre-cache identity checks, failure/ambiguous-empty non-caching, targeted retry/refresh, selection-generation fencing, actual concurrency, attempts and provider timeout behavior.
- [ ] T006 [P] Add preservation tests in `tests/integration/test_company_evidence_reset_authority.py` proving that absent company source approvals do not gate replacement evidence, while price acquisition, cached-price reuse, assessment administration and rollback still require their unchanged price authority.
- [ ] T007 Run the new T004-T006 tests before implementation and record which expected assertions fail, including any collection failures, in `specs/021-company-evidence-reset/quickstart.md`; fix broken fixtures before using failures as evidence.

### Implementation

- [ ] T008 Define the replacement request and category-result types in `packages/market-data/src/market_data/domain/company_evidence_reset.py`: preserve “A nullable company identifier stays nullable”; “One selected-company request contains independently resolved `cash_flow`, `business`, `moat`, and `orders` categories”; “A result includes the selected context, provider, original retrieval time, and, for each category, a state and either evidence or a reason”; enforce “The allowed states are `loading`, `available`, `unavailable`, `failed`, `stale`, and `identity_limited`” and “`stale` must include its age and failed-refresh context”.
- [ ] T009 Implement current catalog, dated issuer association and provider-corroboration validation in `src/market_leadership/application/company_evidence_reset.py`: “neither a ticker, exchange nor name alone establishes issuer ownership”; reject unresolved association before provider/cache access and prevent attachment on conflict, absent corroboration or uncovered statement period.
- [ ] T010 Implement the new versioned successful-result cache in `src/market_leadership/ui/cache.py`: “explicit one-hour lifetime”; key provider, symbol, listing/issuer binding, mapping revision, requested evidence categories and relevant parameters; exclude credentials and user selections, and never cache failures, identity-limited or ambiguous empty results as successes.
- [ ] T011 Implement bounded actual provider execution, classified failures and targeted retry in `src/market_leadership/infrastructure/yfinance_company_evidence.py`; prove real timeout/concurrency/attempt behavior rather than treating a future timeout as cancellation, and classify ambiguous empty responses as indeterminate failure without silent provider switching. If actual bounds cannot be established, stop and record the blocker in `specs/021-company-evidence-reset/quickstart.md`.
- [ ] T012 Wire independent component state, targeted refresh and stale-generation rejection through `src/market_leadership/application/company_evidence_reset.py` and `src/market_leadership/ui/progressive_state.py`; enforce “Transitions are `loading` to one of `available`, `unavailable`, `failed`, or `identity_limited`; retry or a targeted refresh starts a new generation”, preserve successful unrelated components and prevent old listing, issuer, mapping, provider or generation results from becoming current.
- [ ] T013 Separate or retain only the shared issuer-binding and price-source assessment dependencies needed by `packages/market-data/src/market_data/company_evidence.py`, `packages/market-data/src/market_data/domain/company_evidence.py`, `src/market_leadership/application/ports.py`, and `services/market-structure/src/market_data_tools/company_evidence_admin.py`; do not remove or bypass price guards or existing issuer records.
- [ ] T014 Run T004-T006 and the preservation suites from T003; document results and any unresolved real-provider timeout or identity limitations in `specs/021-company-evidence-reset/quickstart.md` before starting story implementation.

**Checkpoint**: Shared boundaries and their preservation tests pass; no legacy company
permission assessment is required by the replacement.

## Phase 3: User Story 1 - See Cash-Flow Risk on Opening a Stock (P1)

**Goal**: Automatically show a source-attributed, descriptive cash-flow indication for
the selected stock in both detail entry points.

**Independent test**: Open controlled Discovery and Find a stock details with positive,
zero, negative, loading, missing, and failing cash-flow data; verify the indication,
period, source, currency or explicit unknown, and no separate evidence-load action.

### Tests first

- [ ] T015 [P] [US1] Add cash-flow model tests in `tests/unit/test_company_evidence_reset.py` for latest annual/quarterly selection, same-date quarter tie, signed zero/negative/positive values, non-finite and ambiguous periods, currency, source and continuity.
- [ ] T016 [P] [US1] Add statement-provider and cache integration tests in `tests/integration/test_company_evidence_reset.py` for selected-stock-only requests, aliases, independent provider outcomes, ambiguous emptiness, identity mismatch, period continuity, fresh reuse and failed refresh.
- [ ] T017 [P] [US1] Add both-entry-point cash-flow UI tests in `tests/app/test_company_evidence_reset.py` for automatic requests, all evidence states, visible supporting facts, preserved chart, and an in-flight stock change.
- [ ] T018 [US1] Run T015-T017 before implementing the story and record expected failures in `specs/021-company-evidence-reset/quickstart.md`.

### Implementation

- [ ] T019 [US1] Implement cash-flow validation and sign interpretation in `packages/market-data/src/market_data/domain/company_evidence_reset.py`: “Choose the most recent period by end date; if annual and quarterly end on the same date, prefer the quarterly value”; “Reject non-finite, ambiguous, cumulative-without-basis, or issuer-unverifiable observations”; “positive = cash generated, zero = no cash generated, negative = cash used”; no score or insolvency inference.
- [ ] T020 [US1] Adapt selected-stock annual and quarterly operating-cash-flow acquisition in `src/market_leadership/infrastructure/yfinance_company_evidence.py` using existing `src/market_leadership/infrastructure/yfinance_fundamentals.py` row-label prior art; discard unrelated metrics and “label missing currency explicitly rather than infer one from a listing currency”.
- [ ] T021 [US1] Connect the cash-flow request, source/period evidence and independent outcome to the shared identity/cache coordinator in `src/market_leadership/application/company_evidence_reset.py` and `src/market_leadership/bootstrap.py`.
- [ ] T022 [US1] Render cash-flow loading, available, zero, negative, missing, failed and identity-limited states with value, basis, period, source, retrieval time and currency or explicit unknown in `src/market_leadership/ui/components/stock_detail.py`; keep price charts usable.
- [ ] T023 [US1] Automatically start selected-stock cash-flow acquisition from `src/market_leadership/ui/workflows/discovery_page.py` and `src/market_leadership/ui/workflows/stock_lookup.py`, remove the cash-flow evidence-load action, and preserve namespaced selection and generation behavior.
- [ ] T024 [US1] Run the US1 tests in `tests/unit/test_company_evidence_reset.py`, `tests/integration/test_company_evidence_reset.py`, and `tests/app/test_company_evidence_reset.py`; record results in `specs/021-company-evidence-reset/quickstart.md`.

**Checkpoint**: US1 is independently testable. It is not the complete release: US2, US3
and cutover remain necessary before the old system is retired.

## Phase 4: User Story 2 - Understand the Company (P1)

**Goal**: Automatically display attributable business context, moat and orders/backlog
where explicitly available, without fabricating claims.

**Independent test**: Open a controlled company with all categories and a second with
partial, delayed and failed evidence; verify each category and source independently.

### Tests first

- [ ] T025 [P] [US2] Add company-context mapping tests in `tests/unit/test_company_context_reset.py` for explicit business/model, moat and orders claims, blank text, missing publication date, and no inference from generic descriptions.
- [ ] T026 [P] [US2] Add separate profile/statement outcome tests in `tests/integration/test_company_context_reset.py` for successful, missing, failed and ambiguous profile data, independently corroborated statements, absent corroboration and no alternative provider.
- [ ] T027 [P] [US2] Add detail tests in `tests/app/test_company_context_reset.py` for both entry points, per-category loading/failure/unavailable states, source labels and independent ready content while another component is held.
- [ ] T028 [US2] Run T025-T027 before implementing the story and record expected failures in `specs/021-company-evidence-reset/quickstart.md`.

### Implementation

- [ ] T029 [US2] Implement selected-provider profile extraction in `src/market_leadership/infrastructure/yfinance_company_evidence.py`: retain the attributed business description, “`moat` and `orders` are source-attributed, company-specific claims only when explicitly available as such”, and treat ambiguous empty responses as failures.
- [ ] T030 [US2] Map company-context categories and their independent result states in `src/market_leadership/application/company_evidence_reset.py` and `packages/market-data/src/market_data/domain/company_evidence_reset.py`; “Blank, ambiguous or absent text is unavailable” and “Unknown publication date is identified as such”.
- [ ] T031 [US2] Render automatically loaded business/model, moat and orders categories with attribution and explicit independent states in `src/market_leadership/ui/components/stock_detail.py`; remove the company source selector, source approval and evidence-load controls without blocking the chart.
- [ ] T032 [US2] Connect the profile request and category updates to both `src/market_leadership/ui/workflows/discovery_page.py` and `src/market_leadership/ui/workflows/stock_lookup.py`, using the US1 generation/identity boundary and allowing verified ready data to appear while another component is pending.
- [ ] T033 [US2] Run T025-T027 alongside the US1 suites and record partial-failure, identity and request-count results in `specs/021-company-evidence-reset/quickstart.md`.

**Checkpoint**: US2 can be verified with controlled profile outcomes independently of
financial scoring; normal yfinance moat/backlog gaps remain explicitly unavailable.

## Phase 5: User Story 3 - Use the Screener Without Financial Scores (P1)

**Goal**: Leave Total Score explicitly unavailable and remove financial scores and broad
financial displays without changing price, CAP Type or technical screening behavior.

**Independent test**: Seed old score/evidence caches, open the stock list and detail, and
verify no old or substituted score or broad financial history appears while unrelated
list columns, cash-flow support and price charts remain usable.

### Tests first

- [ ] T034 [P] [US3] Add Discovery list regressions in `tests/app/test_company_score_retirement.py` for five unchanged headings, `Unavailable` in every Total Score row, no cohort fundamental fetch, preserved CAP Type/price/volume and ignored cached scores.
- [ ] T035 [P] [US3] Add detail and screening regressions in `tests/integration/test_company_score_retirement.py` for absent financial scorecards/quarterly history, retained cash-flow support, unchanged technical screening and unusable legacy snapshots.
- [ ] T036 [US3] Run T034-T035 before implementation and record expected failures in `specs/021-company-evidence-reset/quickstart.md`.

### Implementation

- [ ] T037 [US3] Remove list financial-cohort scoring and render `Unavailable` for every Total Score row in `src/market_leadership/ui/workflows/discovery_page.py` and `src/market_leadership/ui/components/ranking_table.py`; preserve the other four columns, CAP Type and technical screening without adding a replacement score.
- [ ] T038 [US3] Remove financial scorecards, broad metric/valuation and quarterly-history displays from `src/market_leadership/ui/components/stock_detail.py` and obsolete matrix rendering in `src/market_leadership/ui/components/fundamental_matrix.py` and `src/market_leadership/ui/workflows/fundamental_grading.py`; retain selected cash-flow support, size and charts.
- [ ] T039 [US3] Remove or disconnect obsolete financial score computations and callers in `src/market_leadership/application/score_industry.py`, `packages/market-data/src/market_data/domain/fundamental_pillars.py`, and their dependent wiring, only after confirming technical screening and other non-score consumers are preserved.
- [ ] T040 [US3] Run T034-T035, relevant tests in `tests/app/test_discovery.py` and `tests/app/test_stock_lookup.py`, and the US1/US2 suites; record preservation results in `specs/021-company-evidence-reset/quickstart.md`.

**Checkpoint**: All three stories are independently verified, with no legacy financial
score or broad metrics displayed.

## Phase 6: Cutover and Cross-Cutting Validation

**Purpose**: Complete actual retirement and validate the full release.

- [ ] T041 Inventory remaining runtime and admin consumers, then retire unused company-only permission, evidence loading, storage and administration code across `src/market_leadership/application/load_company_evidence.py`, `src/market_leadership/ui/components/company_evidence.py`, `src/market_leadership/bootstrap.py`, `packages/market-data/src/market_data/company_evidence.py`, and `services/market-structure/src/market_data_tools/company_evidence_admin.py`; retain shared price and issuer functions and remove obsolete company-only tests/fixtures.
- [ ] T042 Verify legacy evidence and score cache namespaces cannot be read as new results, and update legacy configuration, command help and operator instructions in `src/market_leadership/config.py`, `README.md`, and `docs/data-architecture.md`; preserve price-source configuration and do not automatically delete files.
- [ ] T043 Document exact legacy paths, compatibility/version impact, backup, rollback and opt-in individually scoped cleanup after explicit approval in `specs/021-company-evidence-reset/quickstart.md`; preserve company data on disk and all shared price/identity records.
- [ ] T045 Extend `tests/fixtures/progressive_loading_app.py` with synthetic selected-company categories, separate holds/releases/failures and call counts; use the documented controller in `specs/021-company-evidence-reset/quickstart.md` without a production-only fixture path.
- [ ] T046 Perform and record real-browser checks at 1440px and 390px for both entry points, intermediate loading, independently ready/failed evidence, retry, held-request selection change, sources, touch/keyboard access, chart/list preservation and unavailable scores in `specs/021-company-evidence-reset/quickstart.md`; stop the fixture server afterward.
- [ ] T047 Run targeted new and preserved price/catalog/identity suites, `uv run --no-sync ruff check src packages services tests`, `uv run --no-sync pyright`, and `uv run --no-sync pytest -m "not live" -q`; record commands, results, existing failures and unverified gaps in `specs/021-company-evidence-reset/quickstart.md`.
- [ ] T048 Before publication or hosting, have the deployment owner review and document applicable provider terms and display/derived-data rights in `specs/021-company-evidence-reset/quickstart.md`; do not implement a runtime company-rights gate or claim the user's rights statement is this completed review.

## Dependencies & Execution Order

### Phase and story dependencies

```text
Phase 1 -> Phase 2 -> US1 (Phase 3) -> US2 (Phase 4) -> US3 (Phase 5)
                   \\-------------------------------------> US3 test design
All stories -> Phase 6 -> release
```

- US1 and US2 share the detail renderer, provider adapter and coordinator. US2's tests can
  be designed independently after the foundation, but its implementation follows US1 to
  avoid conflicting edits; it can be tested independently with a synthetic statement.
- US3's tests can be designed after the foundation, but its implementation follows US1/US2
  because it removes the old detail and list paths they replace. Do not remove shared
  scoring modules before their remaining consumers and technical-screening dependencies
  are inventoried.
- Complete T044 in Phase 1 before Phase 2 and any UI implementation; precedence notices
  alone do not satisfy responsive and evidence-document reconciliation.
- Phase 6 is mandatory: a passing story test does not prove old code was retired, shared
  price/identity paths still work, or actual browser and publication gates passed.
- Within each phase, test-writing tasks precede their pre-implementation run, then
  models/providers, orchestration, UI, and verification. For example T019/T020 follow
  T018, T021 follows T019/T020, and T022/T023 follow T021. T029 follows T028, T030
  follows T029, and T031/T032 follow T030. T037/T038 follow T036 and T039 follows both.

### Parallel execution examples

- **Foundation**: T004, T005 and T006 can be authored concurrently after T002; T007 waits
  for all three. No implementation touching their shared boundaries should start first.
- **US1**: T015, T016 and T017 can be authored concurrently after T014; T018 waits for all.
- **US2**: T025, T026 and T027 can be authored concurrently after T014; T028 waits for all.
  Their implementation follows US1 because the implementation files overlap.
- **US3**: T034 and T035 can be authored concurrently after T014; T036 waits for both.
  T037 and T038 are not marked parallel because their implementation may share detail/list
  callers; sequence them after US2.

## Implementation Strategy

1. Complete setup and foundational tests and preservation boundaries.
2. Deliver US1 as the MVP increment, then validate it independently; do not claim the
   reset is complete or release with old financial scores merely because US1 passes.
3. Add US2 company context, then US3 score retirement; rerun each preceding story suite.
4. Complete migration, legacy retirement, browser checks, non-live regressions and external
   provider-rights review before release. Never infer implementation success from this task
   list or from existing feature-020 planning artifacts.
