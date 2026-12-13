---
description: "Test-first implementation tasks for the company evidence reset"
---

# Tasks: Company Evidence Reset

**Input**: [spec](spec.md), [plan](plan.md), [research](research.md),
[data model](data-model.md), [acquisition contract](contracts/company-evidence-acquisition.md),
[UI contract](contracts/company-evidence-ui.md), [ETF contract](contracts/etf-preview.md),
[cutover contract](contracts/cutover.md), and [quickstart](quickstart.md).

**Tests**: The specification requests controlled acceptance tests and the constitution
requires tests first. Write each phase's tests and observe meaningful failures before
implementing it. Use synthetic provider responses, isolated stores, a fake clock and held
requests; do not make uncontrolled live requests. Fix fixture or collection errors rather
than treating them as proof of the required behavior. Develop tests and minimal runnable
interfaces in small paired increments; missing new modules do not prevent creating their
interfaces, but are not evidence of behavioral failure. Keep the actual adapter acceptance
gate after its entry points exist and never enable unsafe concurrency to satisfy a test.

**Format**: `[P]` marks tasks that can run in the same execution wave without unfinished
dependencies or edits to the same files. `[US1]` through `[US4]` identify the four P1
stories. Historical T044 retains its original completed status and ID; other task
checkboxes track current execution. Open tasks were reorganized and renumbered to incorporate the new design;
the completed historical cleanup must not be mistaken for implementation acceptance.

## Phase 1: Setup

**Purpose**: Establish a safe baseline and reconcile design before implementation.

- [X] T001 Inventory company-evidence and scoring imports, entry points, cache schemas, persisted paths, dependent tests and unfinished obligations in features 001/002/006/011/012/013/014/017/019/020; record shared price/identity versus company-only boundaries and the current revision in `specs/021-company-evidence-reset/quickstart.md`.
- [X] T002 Create deterministic two-issuer, independent-reference, fake-clock, synthetic price/profile/annual/quarterly and held-request fixtures with component call counts in `tests/fixtures/company_evidence_reset.py`; include valid and conflicting identity evidence.
- [X] T003 Run and record the existing focused price-authority, issuer, chart and list baseline in `specs/021-company-evidence-reset/quickstart.md`, using `tests/unit/test_price_request_context.py`, `tests/integration/test_stock_membership.py`, `tests/app/test_discovery.py` and `tests/app/test_stock_lookup.py`; record existing failures accurately.
- [X] T004 Reconcile remaining affected specifications, plans, contracts and backlogs with automatic and developer-confirmed matching, ETF preview, responsive behavior and approval/publication boundaries before implementation; inventory and resolve any remaining conflicts in `specs/021-company-evidence-reset/quickstart.md`, including `specs/008-industry-representation-tools/`, `specs/010-manifest-csv-catalogs/`, `specs/012-stock-industry-memberships/` and `specs/020-progressive-loading/`; preserve historical completion and unrelated obligations.

## Phase 2: Foundational Prerequisites

**Purpose**: Establish identity, persistence, price-authority separation and bounded
execution before story integration. T044 is already completed historical documentation
work; T004 is the separate, completed reconciliation for the earlier matching and preview
requirements. The later deadline design is reconciled in the current planning artifacts;
its execution and verification remain open. T005, T007 and T008 have partial preservation
checks recorded in `specs/021-company-evidence-reset/quickstart.md`; they are not complete
reset tests and their checkboxes remain open.

For T007, T016 and T017, apply the 8-waiting-request process-local queue in FR-018 and
SC-010: remove work obsolete for its own session/context/generation before rejecting
admission; otherwise report busy and offer targeted retry without evicting valid work,
making a provider attempt or automatically retrying. Count the two active slots separately.
Retain busy as a session-local failure reason for the exact context/generation, never as
a successful cached result.

### Tests first

- [ ] T005 [P] Add identity tests in `tests/unit/test_company_evidence_reset_identity.py` for automatic regulator-ID and independently verified domain agreement, conflicting/missing evidence, wrong listing and ticker reuse, exact-listing references, invalid/expired dates, nullable company IDs and statement continuity.
- [ ] T006 [P] Add match persistence and review-operation tests in `tests/integration/test_company_evidence_reset_identity.py` for successful provider responses with neither, one, or both identity fields, manual confirmation with an independent exact-listing reference and no conflicts, reference provenance, failed provider response, rejected conflicts, cross-session reuse, evidence changes, duplicate active decisions and revision-checked concurrent writes; assert that missing references cause no automatic external-reference lookup.
- [ ] T007 [P] Add cache and execution tests in `tests/integration/test_company_evidence_reset_foundation.py` for exact-context one-hour success caching, pre-cache identity checks, failure and ambiguous-empty non-caching, unchanged-session terminal-failure reuse, targeted retry, generation fencing, a bounded queue, at most one history download and two active company requests. At the actual adapter boundary use controlled profile, annual and quarterly invocations and a monotonic test clock to prove the 10-second whole-request deadline starts at execution rather than enqueue and includes worker startup and response transfer; assert timeout and stop initiation at 10 seconds, cleanup-failure reporting at 12 seconds if stop is unconfirmed, continued cleanup and no slot reuse before confirmed stop. Exercise real held spawned workers offline to verify termination and reaping, an independently ready peer, late-result rejection and retry without clearing successful outcomes. Cover queue saturation, startup failure/hang, blocked or broken IPC, large payloads, worker crash, ignored termination and forced-kill escalation, failed stop/reap, shutdown/orphan prevention, and provider-managed disk-cache concurrency or supported isolation and cleanup on supported platforms. Record timing and platform limits; a future timeout or synthetic transport is not proof of remote cancellation or live-provider behavior.
- [ ] T008 [P] Add authority preservation tests in `tests/integration/test_company_evidence_reset_authority.py` proving that absent company approvals do not gate replacement evidence, while price acquisition, cached-price reuse, assessment administration, verified listing checks and rollback retain their existing safeguards.
- [ ] T009 Run the runnable T005-T008 behavior tests before their matching implementation and record expected assertion failures in `specs/021-company-evidence-reset/quickstart.md`; develop minimal interfaces with each test slice when needed, fix fixture/collection errors, and do not claim a missing module proves the required behavior. Full actual-adapter verification follows T016 in T019.

### Implementation

- [X] T010 Define request and result types in `packages/market-data/src/market_data/domain/company_evidence_reset.py`: preserve “A nullable company identifier stays nullable”; “One selected-company request contains independently resolved `cash_flow`, `business`, `moat`, and `orders` categories”; “A result includes the selected context, provider, original retrieval time, and, for each category, a state and either evidence or a reason”; enforce “The allowed states are `loading`, `available`, `partial`, `unavailable`, `failed`, `stale`, and `identity_limited`” and “`stale` must include its age and failed-refresh context”. Represent exact request identity, component generation, queue state, monotonic execution start, 10-second deadline and local-worker termination separately from the visible outcome; “Queued time does not consume that deadline” and “A terminal timeout is distinct from missing data or success and fences all later results for that generation”.
- [X] T011 Define independent-reference and match-decision records in `packages/market-data/src/market_data/domain/company_evidence.py`: “An independent reference records issuer identity and its linkage to the exact listing, source and location, observed/reviewed date, effective period, supporting regulator ID or verified company-controlled domain where available, and a content revision or fingerprint”; “A match decision binds exact instrument, listing, provider and symbol, catalog identity and dated issuer continuity to reference and provider evidence fingerprints, decision method (`automatic` or `developer_confirmed`), decision date and any reviewer/reference details”; enforce the provenance and validity rules in `specs/021-company-evidence-reset/data-model.md`.
- [ ] T012 Implement catalog and identity matching in `src/market_leadership/application/company_evidence_reset.py`: validate listing/reference context before provider identity lookup, automatically match regulator IDs or independently verified domains with no conflicts, permit manual confirmation after a successfully inspected provider identity response and an independent exact-listing reference whether neither, one, or both provider fields are present, and never attach facts for unresolved conflicts or uncovered statement periods.
- [ ] T013 Implement durable revision-checked identity-only reference and decision persistence in `packages/market-data/src/market_data/company_evidence.py`; detect duplicates and concurrent writes, reuse valid matches across sessions, invalidate changed listings/provider mappings/references or newly observed conflicts, and validate any legacy binding before reuse without importing legacy financial claims.
- [ ] T014 Provide reusable review operations for entering or selecting an independent reference and confirming an eligible match in `services/market-structure/src/market_data_tools/company_evidence_admin.py`; surface provenance, gaps and conflicts, reject conflict overrides, and do not require company-source rights approval, automatically fetch external references or add a runtime market-data provider. T039 must expose entry and selection in the app rather than requiring a command.
- [ ] T015 Implement versioned successful company-result caching in `src/market_leadership/ui/cache.py`: “explicit one-hour lifetime”; key provider, symbol, listing/issuer binding, mapping revision, requested evidence categories and relevant parameters; exclude credentials and user selections, and never cache failures, identity-limited outcomes or ambiguous empty data as success.
- [ ] T016 Implement selected-provider execution and supervision in `src/market_leadership/infrastructure/yfinance_company_evidence.py` and `src/market_leadership/application/progressive_loading.py`: provide the actual profile, annual and quarterly getter entry points for T007 and T019 before story-specific evidence mapping; use separately spawned workers with a bounded process-local queue, at most two active company slots and the unchanged one-history-download limit; enforce a monotonic 10-second whole-operation deadline from execution start, including startup and response transfer, but excluding queue time. On expiry report timeout, fence the generation and start stopping the local worker; escalate to forced termination where supported, confirm exit and reap before freeing the slot, and if stop remains unconfirmed at 12 seconds report a cleanup failure and continue cleanup without releasing the slot. Prevent one launch, IPC or cleanup from blocking peer supervision/publication; handle full queue, startup failure/hang, broken/blocked IPC, large payloads, worker crash, shutdown and orphan prevention. Prove provider-managed disk-cache concurrent safety or supported isolated-cache lifecycle, and keep Streamlit/cache/session operations in the parent. Do not enable concurrent company requests or claim the bound passes if actual adapter-boundary or supported-platform tests fail; record the blocker in `specs/021-company-evidence-reset/quickstart.md`.
- [ ] T017 Wire independent component state, targeted retry and stale-generation rejection in `src/market_leadership/application/company_evidence_reset.py` and `src/market_leadership/ui/progressive_state.py`; “Transitions are `loading` to one of `available`, `partial`, `unavailable`, `failed`, or `identity_limited`; retry or a targeted refresh starts a new generation”; surface timeout and stop failures, retain the slot until cleanup succeeds, and preserve independently available results. Retain same-session terminal failures for unchanged exact context without successful or durable negative caching.
- [ ] T018 Separate or preserve shared issuer-binding and price-source assessment dependencies in `packages/market-data/src/market_data/company_evidence.py`, `packages/market-data/src/market_data/domain/company_evidence.py`, `src/market_leadership/application/ports.py` and `services/market-structure/src/market_data_tools/company_evidence_admin.py`; do not bypass price guards or discard valid identity records. Address Unix-specific `fcntl` import/locking in shared evidence and `packages/market-data/src/market_data/catalog.py` with cross-platform, interoperable writer coordination tested on the current platform; retain Windows and Linux verification for T077 and do not weaken existing locking.
- [ ] T019 Run T005-T008 against T016's actual profile, annual and quarterly getter entry points and the preservation suites from T003 on the available development platform; record 10-second timeout, 12-second unconfirmed-cleanup reporting, real local worker termination/reaping, ready-peer progress, disk-state and unresolved platform/provider/identity limitations in `specs/021-company-evidence-reset/quickstart.md`. Do not treat the earlier offline spawn experiment or a timed wait as acceptance; keep runtime concurrency disabled on an unverified platform. Story implementation may proceed with controlled fakes, but T077 separately requires macOS, Linux and Windows acceptance before the workflow is ready.

**Checkpoint**: Shared boundaries and preservation tests pass; no legacy company
permission assessment is required. Automatic matching is available when supported
references exist, and eligible manual confirmation is possible through the review operations;
the in-app reference entry and selection are completed in US2.

## Phase 3: User Story 1 - See Cash-Flow Risk on Opening a Stock (P1)

**Goal**: Automatically show attributable cash-flow evidence in both detail entry points.

**Independent test**: Open controlled Discovery and Find a stock details for positive,
zero, negative, missing and failed data. In both annual-failed and quarterly-failed cases,
show the available value as partial and not confirmed latest; retry only the failed request.

### Tests first

- [ ] T020 [P] [US1] Add cash-flow model tests in `tests/unit/test_company_evidence_reset.py` for latest annual/quarterly selection, same-date quarter tie, signs, invalid or ambiguous periods, currency, source, continuity and both directions of partial failure.
- [ ] T021 [P] [US1] Add provider and cache integration tests in `tests/integration/test_company_evidence_reset.py` for selected-stock-only requests, aliases, independent annual/quarterly outcomes, partial aggregation, targeted retry, successful-component preservation, ambiguous emptiness, identity mismatch, fresh reuse and failed refresh.
- [ ] T022 [P] [US1] Add both-entry-point cash-flow UI tests in `tests/app/test_company_evidence_reset.py` for automatic requests, evidence states, visible facts, both partial warnings and retries, explicit annual/quarterly timeout and local-stop failure states, preserved independent successes and chart, and in-flight stock change.
- [ ] T023 [US1] Run T020-T022 before story implementation and record expected failures in `specs/021-company-evidence-reset/quickstart.md`.

### Implementation

- [ ] T024 [US1] Implement cash-flow validation and sign interpretation in `packages/market-data/src/market_data/domain/company_evidence_reset.py`: “Choose the most recent period by end date; if annual and quarterly end on the same date, prefer the quarterly value”; “Reject non-finite, ambiguous, cumulative-without-basis, or issuer-unverifiable observations”; “positive = cash generated, zero = no cash generated, negative = cash used”; no score or insolvency inference.
- [ ] T025 [US1] Map selected-stock annual and quarterly operating-cash-flow responses from T016's existing getter entry points in `src/market_leadership/infrastructure/yfinance_company_evidence.py`, reusing row-label prior art from `src/market_leadership/infrastructure/yfinance_fundamentals.py`; discard unrelated metrics and “label missing currency explicitly rather than infer one from a listing currency”.
- [ ] T026 [US1] Aggregate independent annual and quarterly outcomes in `src/market_leadership/application/company_evidence_reset.py`: “If one fails and the other has an interpretable observation, the aggregate is `partial`, displays the available period and basis, explicitly says latest is unconfirmed, and offers retry of the failed operation”; preserve the success and recompute after retry; show missing/failure if neither result is usable.
- [ ] T027 [US1] Connect selected cash-flow requests, source/period evidence and separate component outcomes to the identity/cache coordinator in `src/market_leadership/bootstrap.py` and `src/market_leadership/application/company_evidence_reset.py`.
- [ ] T028 [US1] Render cash-flow loading, available, partial, missing, failed and identity-limited states with value, basis, period, source, retrieval time and currency or explicit unknown in `src/market_leadership/ui/components/stock_detail.py`; identify timed-out annual or quarterly components and local-stop failures, show the partial/not-confirmed-latest warning and targeted retry, and preserve independently available results without blocking charts.
- [ ] T029 [US1] Automatically start selected-stock cash-flow acquisition from `src/market_leadership/ui/workflows/discovery_page.py` and `src/market_leadership/ui/workflows/stock_lookup.py`; remove the cash-flow evidence-load action and preserve selection and generation behavior.
- [ ] T030 [US1] Run T020-T022 and record outcomes and request counts in `specs/021-company-evidence-reset/quickstart.md`.
- [ ] T031 [US1] Exercise and record US1 independently with the controlled fixtures in `tests/fixtures/company_evidence_reset.py`, including both entry points, both partial-failure directions, timed-out statement with targeted retry and an unchanged rerun, in `specs/021-company-evidence-reset/quickstart.md`.

**Checkpoint**: US1 is independently testable with an automatically or previously confirmed
identity. It is not the full reset or a release authorization.

## Phase 4: User Story 2 - Understand the Company (P1)

**Goal**: Display attributable company context and make issuer review practical without
fabricating claims or permitting conflict overrides.

**Independent test**: Open controlled companies with complete, partial and failed profile
data; demonstrate automatic matching, supported developer review and safe cross-session
reuse while conflicts prevent attribution.

### Tests first

- [ ] T032 [P] [US2] Add company-context mapping tests in `tests/unit/test_company_context_reset.py` for explicit business/model, moat and orders claims, blank text, missing publication date and no inference from generic descriptions.
- [ ] T033 [P] [US2] Add profile and identity integration tests in `tests/integration/test_company_context_reset.py` for separate profile/statement outcomes, confirmed association reuse on profile failure, no association on failed identity lookup, absent fields, conflict and no alternate provider.
- [ ] T034 [P] [US2] Add detail and developer-review tests in `tests/app/test_company_context_reset.py` for both entry points, per-category states and attribution, profile timeout and local-stop failure, targeted retry and independent ready content, evidence/provenance display, in-app entry and selection of exact-listing references, eligible confirmation, rejected conflict override, no automatic external-reference lookup and recheck after evidence changes.
- [ ] T035 [US2] Run T032-T034 before story implementation and record expected failures in `specs/021-company-evidence-reset/quickstart.md`.

### Implementation

- [ ] T036 [US2] Implement selected-provider profile extraction from T016's existing getter entry point in `src/market_leadership/infrastructure/yfinance_company_evidence.py`: retain the attributed business description, “`moat` and `orders` are source-attributed, company-specific claims only when explicitly available as such”, and treat ambiguous empty responses as indeterminate failures.
- [ ] T037 [US2] Map company-context categories and their independent result states in `src/market_leadership/application/company_evidence_reset.py` and `packages/market-data/src/market_data/domain/company_evidence_reset.py`; “Blank, ambiguous or absent text is unavailable” and “Unknown publication date is identified as such”.
- [ ] T038 [US2] Render automatically loaded business/model, moat and orders categories with attribution and explicit independent states in `src/market_leadership/ui/components/stock_detail.py`; identify a profile timeout or local-stop failure and offer targeted retry, preserve independent evidence, and remove company-source selector, source approval and evidence-load controls without blocking the chart.
- [ ] T039 [US2] Implement developer identity-review controls in `src/market_leadership/ui/components/company_evidence.py`; allow entry and selection of an independent reference in the app, capture source, location, exact listing/company relationship, relevant dates and supporting identifier or verified domain when available, and show listing, issuer, provenance, gaps and conflicts. Expose T014's eligible confirmation path, disallow conflict override, request rechecking for invalidated matches and never automatically fetch external references.
- [ ] T040 [US2] Connect profile, review and category updates to `src/market_leadership/ui/workflows/discovery_page.py` and `src/market_leadership/ui/workflows/stock_lookup.py`, using the shared identity/generation boundary and allowing independently ready content to appear.
- [ ] T041 [US2] Verify in-app reference entry and selection, conflict resolution and cross-session identity reuse through `src/market_leadership/ui/components/company_evidence.py` without external-reference lookup; record the exercised UI actions and limitations in `specs/021-company-evidence-reset/quickstart.md`.
- [ ] T042 [US2] Run T032-T034 alongside the US1 suites and record identity, partial-failure and request-count results in `specs/021-company-evidence-reset/quickstart.md`.
- [ ] T043 [US2] Exercise and record US2 independently with synthetic matched, manually confirmed, failed and conflicting evidence in `tests/fixtures/company_evidence_reset.py` and `specs/021-company-evidence-reset/quickstart.md`.

## Historical completed prerequisite

- [X] T044 Reconcile superseded company-evidence and financial-score specifications, plans, contracts, backlogs, educational references and `specs/README.md`, including mixed documents for features 001/004/006/010/012/013/015/017/018/019/020 and the 002/005/011/014 redirects. Align affected UI specifications and plans with the constitution's responsive requirements before UI implementation. Preserve historical records and unrelated obligations without marking unimplemented prior tasks complete. Documentation reconciliation does not establish implementation or browser acceptance; see `specs/021-company-evidence-reset/quickstart.md`.

T044 was completed before this task revision and is placed here only to preserve sequential
IDs. It does not replace T004 or imply that any of the preceding open tasks have run.

## Phase 5: User Story 3 - Use the Screener Without Financial Scores (P1)

**Goal**: Leave Total Score unavailable and remove financial scores and broad metrics while
retaining technical screening and using only eligible already-available CAP Type values.

**Independent test**: Seed legacy score caches and test list/detail rendering and CAP
threshold boundaries, including missing, non-USD, mismatched and unverified observations;
assert no score cohort or CAP-only request.

### Tests first

- [ ] T045 [P] [US3] Add list and CAP regressions in `tests/app/test_company_score_retirement.py` for five headings, unavailable Total Score, no score cohort/CAP-only request, USD thresholds S below $2B, M $2B to under $10B, L $10B to under $50B, XL at or above $50B, and unavailable invalid/missing/non-USD/mismatched/unverified inputs.
- [ ] T046 [P] [US3] Add detail and screening regressions in `tests/integration/test_company_score_retirement.py` for absent financial scorecards/quarterly history, retained cash-flow support, unchanged technical screening, unusable legacy snapshots and no currency conversion for CAP Type.
- [ ] T047 [US3] Run T045-T046 before implementation and record expected failures in `specs/021-company-evidence-reset/quickstart.md`.

### Implementation

- [ ] T048 [US3] Remove list financial-cohort scoring and render `Unavailable` for every Total Score row in `src/market_leadership/ui/workflows/discovery_page.py` and `src/market_leadership/ui/components/ranking_table.py`; retain the other columns and technical screening without adding a replacement score.
- [ ] T049 [US3] Implement CAP Type handoff and validation in `src/market_leadership/ui/workflows/discovery_page.py` and `src/market_leadership/ui/components/progressive_tape.py`: “The list may use a pre-existing observation only if it has a finite positive value, exact verified listing binding and established USD denomination”; otherwise render unavailable; never fetch or convert solely for the label or infer denomination from trading currency.
- [ ] T050 [US3] Remove financial scorecards, broad metric/valuation and quarterly-history displays from `src/market_leadership/ui/components/stock_detail.py`, `src/market_leadership/ui/components/fundamental_matrix.py` and `src/market_leadership/ui/workflows/fundamental_grading.py`; retain selected cash-flow support and unrelated detail functionality.
- [ ] T051 [US3] Remove unused financial-score calculation consumers from `src/market_leadership/application/score_industry.py` and `packages/market-data/src/market_data/domain/peer_scores.py` only after checking remaining technical and non-score consumers; preserve unrelated behavior and shared models.
- [ ] T052 [US3] Run T045-T046 and relevant list, detail and technical screening suites; record preservation, threshold and zero-extra-request results in `specs/021-company-evidence-reset/quickstart.md`.

## Phase 6: User Story 4 - Test an Industry ETF (P1)

**Goal**: Preview a selected ETF against an exact industry without altering its approved
representation, and honestly disclose available performance, holdings and coverage.

**Independent test**: Preview a verified ETF for mapped and unmapped industries and an
unverified candidate; inspect price, performance, holdings and match/nonmatch/unknown
outcomes, and prove that every preview leaves the active representation unchanged.

### Tests first

- [ ] T053 [P] [US4] Add ETF preview domain tests in `tests/unit/test_etf_preview.py` for scope/date identity, available weights, valid dated matches, established nonmatches, unresolved identities, incomplete membership and holdings coverage, and unknown rather than presumed nonmatch.
- [ ] T054 [P] [US4] Add holdings/price/cache integration tests in `tests/integration/test_etf_preview.py` for active verified ETF listing and price authority, unverified listing rejection, validated top holdings, ambiguous empty/failure, one-hour exact-context cache, unchanged-session terminal failure, scoped retry, stale generation and no mapping writes.
- [ ] T055 [P] [US4] Add preview UI tests in `tests/app/test_etf_preview.py` for mapped/unmapped industries, candidate identification, listing-verification guidance, independent price/performance/holdings states, weights, coverage limitations, retries and unchanged representation.
- [ ] T056 [US4] Run T053-T055 before story implementation and record expected failures in `specs/021-company-evidence-reset/quickstart.md`.

### Implementation

- [ ] T057 [US4] Define ephemeral preview and holding types in `packages/market-data/src/market_data/domain/etf_preview.py`: bind catalog revision, region/classification, exact industry, candidate, verified listing/provider symbol, price authority fingerprint and generation; “Price, performance and holdings have separate loading, available, unavailable and failure outcomes with source, retrieval time and any known as-of date”; “Each returned holding records its source symbol/name, available weight, resolved instrument and listing if independently established, and `match`, `nonmatch`, or `unknown`”; track separate holdings and membership completeness.
- [ ] T058 [US4] Implement selected-provider top-holdings acquisition in `src/market_leadership/infrastructure/yfinance_etf_holdings.py`; validate symbols, names and weights, record retrieval time and unknown as-of/completeness, classify ambiguous emptiness as indeterminate failure, and never represent top holdings as the whole fund.
- [ ] T059 [US4] Implement selected ETF/industry preview orchestration in `src/market_leadership/application/etf_preview.py`; require an active verified catalog ETF listing and existing price authority before price/cache access, reuse existing history and representation-performance logic, refuse to attribute holdings to unverified ETFs, and preserve the current representation without writes or automatic suitability decisions.
- [ ] T060 [US4] Implement dated holding-identity and membership comparison in `src/market_leadership/application/etf_preview.py`: “A match requires valid dated industry membership”; “A nonmatch requires resolved identity and authoritative evidence establishing nonmembership for the selected scope and date”; unresolved identity, scope, date or insufficient coverage is `unknown`.
- [ ] T061 [US4] Add one-hour validated holdings caching and preview session state in `src/market_leadership/ui/cache.py` and `src/market_leadership/ui/progressive_state.py`, keyed by provider, exact verified listing/symbol, catalog and authority context and parameters; preserve the one-download limit, session terminal-failure reuse, targeted retry and industry/candidate/generation fencing.
- [ ] T062 [US4] Render temporary ETF preview controls and independent result states in `src/market_leadership/ui/components/etf_preview.py`, and connect them to the existing industry workflow in `src/market_leadership/ui/workflows/discovery_page.py`; show existing mapping/unmapped state, price/performance, holdings, weights, classifications, coverage limits and unverified-listing guidance without changing approval or publication.
- [ ] T063 [US4] Run T053-T055 and the affected representation, catalog and price-authority suites; record mapped/unmapped, unverified, failure, retry and unchanged-mapping results in `specs/021-company-evidence-reset/quickstart.md`.

## Phase 7: Cutover and Cross-Cutting Validation

**Purpose**: Retire obsolete behavior, safely migrate legacy data and validate the release.
All migration tests use temporary stores; no task authorizes manually deleting live data.

### Tests first

- [ ] T064 [P] Add cutover storage tests in `tests/integration/test_company_evidence_cutover.py` for empty and populated stores, ownership and mixed/shared records, path containment and symlinks, verified backup and restore, changed sources, backup/separation/removal failure, interruption at each journal boundary, retry and conflicting rollback; prove preservation of price, catalog and valid identity data.
- [ ] T065 [P] Add startup and cutover status tests in `tests/app/test_company_evidence_cutover.py` for automatic first startup, repeated/concurrent startups and cooperating-writer contention, visible failure and later retry, continued replacement evidence without legacy financial data, and unchanged price/identity safeguards; use isolated synthetic stores.
- [ ] T066 Run runnable T064-T065 cases and record behavioral failures in `specs/021-company-evidence-reset/quickstart.md`; develop minimal interfaces with the tests if needed, fix fixture/collection errors and do not treat absent modules as proof of behavior.

### Implementation

- [ ] T067 Inventory remaining runtime and admin consumers, then retire unused company-only permission, evidence loading, storage and administration code across `src/market_leadership/application/load_company_evidence.py`, `src/market_leadership/ui/components/company_evidence.py`, `src/market_leadership/bootstrap.py`, `packages/market-data/src/market_data/company_evidence.py` and `services/market-structure/src/market_data_tools/company_evidence_admin.py`; retain shared price authority, new identity review and valid identity records. Verify legacy evidence and score cache namespaces cannot supply new results.
- [ ] T068 Implement configured-root inventory and candidate classification in `src/market_leadership/infrastructure/company_evidence_cutover.py` and test it in `tests/integration/test_company_evidence_cutover.py`; classify known company-only versus mixed/shared/unknown files, record exact contained relative paths and fingerprints, refuse symlink escapes, preserve the shared evidence root, price caches, catalog and bindings, and do not invent durable files for in-process score caches.
- [ ] T069 Implement versioned backup manifest and durable per-file journal in `src/market_leadership/infrastructure/company_evidence_cutover.py`: record “configured source root, an isolated backup, format version and operation status” and per-file ownership, source fingerprint/revision, backup path/digest and progress; verify a complete restorable backup before source removal and enforce `pending` -> `backing_up` -> `backup_verified` -> `removing` -> `complete`.
- [ ] T070 Implement cutover coordination in `src/market_leadership/infrastructure/company_evidence_cutover.py` using T018's interoperable cross-process writer locking; protect concurrent startup and cooperating writers on macOS, Linux and Windows, never assume Unix `fcntl` is portable, and retain affected files with an explicit failure when safe access cannot be established.
- [ ] T071 Implement scoped removal, interruption recovery, later-startup retry and explicit safe rollback in `src/market_leadership/infrastructure/company_evidence_cutover.py`; revalidate source fingerprints before removal, never delete unknown/mixed/shared/changed files or overwrite newer records, retain failed files and backup metadata, and report conflicts. Do not remove any live files during implementation or validation.
- [ ] T072 Wire first-startup cutover and actionable failure status in `src/market_leadership/app.py`, `src/market_leadership/bootstrap.py` and `src/market_leadership/ui/components/company_evidence.py`; keep replacement evidence available on failure without old financial data and preserve unrelated safety checks. Keep automatic removal disabled outside isolated tests until T077's three-platform gate passes.
- [ ] T073 Run T064-T065 with current-platform temporary stores and record backup integrity, per-file progress, crash recovery, concurrency, error/status and rollback results in `specs/021-company-evidence-reset/quickstart.md`; keep any failing behavior open and automatic removal disabled.
- [ ] T074 Document actual legacy paths and configurable roots, format/version impacts, identity eligibility, automatic first-startup backup/removal, backup location, failure recovery and safe rollback in `specs/021-company-evidence-reset/quickstart.md`, `README.md` and `docs/data-architecture.md`; update related command/configuration help in `src/market_leadership/config.py` without instructing deletion of shared data.
- [ ] T075 Extend `tests/fixtures/progressive_loading_app.py` with synthetic selected-company categories, separate profile/annual/quarterly holds, releases, timeout and stop-failure states, in-app reference entry and selection, cutover failure, ETF preview and call counts; use the controller documented in `specs/021-company-evidence-reset/quickstart.md`.
- [ ] T076 Perform and record real-browser checks at 1440px and 390px for both detail entry points, intermediate states, both cash-flow partial failures, profile and statement timeout/stop-failure states, targeted retries, held-request selection change, in-app identity review, cutover failure, ETF preview and limitations, touch/keyboard access, chart/list preservation and unavailable scores in `specs/021-company-evidence-reset/quickstart.md`; stop the fixture server afterward.
- [ ] T077 Run and record actual-adapter profile, annual and quarterly 10-second timeout/cleanup, worker lifecycle and isolated cutover coordination/filesystem/restore tests on macOS, Linux and Windows in `specs/021-company-evidence-reset/quickstart.md`; add or update `.github/workflows/data-contracts.yml` or a dedicated workflow if needed. Record OS, Python and provider versions and failures; neither a single-platform result nor an isolated library-only experiment substitutes for actual-boundary tests on all three platforms. Controlled offline transport is permitted but does not prove live-provider or remote-cancellation behavior. Keep automatic removal disabled when any cutover platform gate fails and do not claim workflow readiness until all three timeout/cleanup gates pass.
- [ ] T078 Enable the verified first-startup automatic backup/removal path in `src/market_leadership/app.py` only after T073 and T077 pass; confirm concurrent/repeated startup is safe, failures remain visible and retryable, and documented rollback works in isolated stores. No production data is manually removed by this task.
- [ ] T079 Run targeted new and preserved price/catalog/identity suites, `uv run --no-sync ruff check src packages services tests`, `uv run --no-sync pyright`, and `uv run --no-sync pytest -m "not live" -q`; record commands, results, existing failures and unverified gaps in `specs/021-company-evidence-reset/quickstart.md`.
- [ ] T080 Before publication or hosting, have the deployment owner review and document applicable provider terms and display/derived-data rights in `specs/021-company-evidence-reset/quickstart.md`; do not implement a runtime company-rights gate or claim the user's rights statement is this completed review.

## Dependencies & Execution Order

```text
T044 (already complete) + Phase 1 (including T004) -> Phase 2
Phase 2 -> US1 -> US2 -> US3 -> T064-T076 -> T077 -> T078-T079 -> release
Phase 2 -> US4 -------------------------^                           ^
T080 (external owner rights review, before publication/hosting) -----^
```

- US1 and US2 share the detail renderer, provider adapter and coordinator. US2's tests
  can be authored after the foundation; implementation follows US1 to avoid conflicting
  edits. US1 can be tested using automatically matched or previously confirmed identity.
- US3's tests can be designed after the foundation, but implementation follows US1/US2
  because it retires shared detail and list paths. Do not remove scoring modules before
  inventorying their remaining technical-screening consumers.
- US4 depends on the shared foundation and current catalog/price authority, not on company
  stories. Its tests and isolated adapter/domain work may proceed independently; serialize
  edits to `cache.py`, `progressive_state.py` and `discovery_page.py` with US1-US3.
- Write the relevant behavior tests before each implementation slice. Where a new module
  does not yet exist, create its minimal runnable interface alongside the first tests and
  fix collection errors; do not wait for full actual-adapter acceptance before creating
  T016's entry points. Run T005-T009 in paired slices with T010-T018; T019 then verifies
  the actual adapter on the available development platform before dependent story runtime
  integration. Platform-specific concurrent company execution stays disabled until the
  actual boundary and lifecycle are verified on that platform; story work may use fakes
  while other platforms remain pending.
  A timed-out worker continues to consume its slot until confirmed reaped, including when
  a targeted retry is queued. Real-provider cancellation or rate-limit guarantees are not
  inferred from controlled tests.
- T064-T066 precede their T067-T072 implementation slices; T073 validates them locally.
  T075-T076 require all stories. T077 requires the actual T016/T072 paths and their tests,
  and is the cross-platform acceptance gate; T078 enables automatic removal only after
  T073 and T077 pass. T079 follows activation; T080 is an external pre-publication gate,
  not evidence that implementation or browser validation passed.

### Parallel execution examples

- **Foundation**: T005, T006, T007 and T008 can be authored concurrently after T002;
  develop runnable interfaces in the corresponding T010-T018 slices as needed and run
  T009's behavioral baseline incrementally.
- **US1**: T020, T021 and T022 can be authored concurrently after T019; T023 waits for all.
- **US2**: T032, T033 and T034 can be authored concurrently after T019; T035 waits for all.
  Serialize implementation with US1.
- **US3**: T045 and T046 can be authored concurrently after T019; T047 waits for both.
- **US4**: T053, T054 and T055 can be authored concurrently after T019; T056 waits for all.
  Serialize shared UI/cache edits with the company stories.
- **Cutover**: T064 and T065 can be authored concurrently in separate test files; T066
  records the behavioral baseline, and T067-T072 are serialized around shared runtime
  files and writer locks. Three-OS T077 checks can run independently by platform but all
  must pass before T078 activates automatic removal.

## Implementation Strategy

1. Complete setup, the new documentation reconciliation, foundation tests and shared
   identity/price safeguards. Do not conflate existing T044 completion with T004.
2. Deliver US1 as an MVP increment and validate it independently; it is not the complete
   reset or permission to release old financial-score behavior.
3. Add US2 company context and review, US3 score retirement and CAP handling, and US4
   isolated ETF preview. US4 may progress in parallel within the stated file boundaries.
4. Complete first-startup backup/removal and safe recovery, three-platform timeout/cleanup
   and cutover validation, browser checks and non-live regressions before release; obtain
   the external provider-rights review before publication or hosting. Never infer
   implementation success from this task list or existing feature-020 planning artifacts.
