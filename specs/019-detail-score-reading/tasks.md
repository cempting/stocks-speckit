---
description: "Task list for replacing the detail dual cards and chart consolidation marks"
---

# Tasks: Detail Company Score Reading

**Input**: Design documents from `/specs/019-detail-score-reading/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The constitution requires a failing test before each behavior change, and plan.md requires the existing pytest unit and AppTest suites.

**2026-11-23 amendment**: T001–T024 record the original completed slice. Their earlier
no-new-request and file-boundary restrictions are superseded where they conflict with the new
unchecked tasks below; their score, identity, list and chart invariants remain in force. New
fetching work is not complete merely because the original tasks are checked.

**Stock-list amendment**: T055 onward supersede the earlier no-tab/no-new-store and no-list-chrome
restrictions only for the approved CAP display, symbol-equivalence notice and local reviewed
quarantine. Existing completed task history and unfinished fetching, provenance, stale, benchmark
and review gates remain intact.

**Organization**: Tasks are grouped by user story. Feature 017 remains the owner of the price
chart, the Discovery list Total Score, and screening consolidation. The original slice replaces
only the detail dual cards and detail-chart consolidation marks; subsequent amendments also
cover active-view fetching, CAP presentation, and the local reviewed quarantine.

Task IDs are stable historical identifiers, including for completed tasks and amended work.
They are not ordered by execution within the amendment phases; follow the explicit dependencies
instead of numeric order. Do not renumber completed tasks or their cross-artifact references.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Different files and no dependency on an incomplete task
- **[Story]**: User-story phase only
- Every task includes an exact file path

## Path Conventions

- Domain: `packages/market-data/src/market_data/domain/fundamental_pillars.py`
- Detail UI: `src/market_leadership/ui/components/stock_detail.py`
- Workflows: `src/market_leadership/ui/workflows/stock_lookup.py`, `src/market_leadership/ui/workflows/discovery_page.py`
- Tests: `tests/unit/domain/test_fundamental_pillars.py`, `tests/app/test_stock_detail.py`, `tests/app/test_stock_lookup.py`, `tests/app/test_discovery.py`
- Contracts: `specs/019-detail-score-reading/contracts/company-score.md`, `specs/019-detail-score-reading/contracts/stock-detail-reading.md`
- Validation: `specs/019-detail-score-reading/quickstart.md`

## Constraints to preserve

- Do not add a dependency to `pyproject.toml` or `uv.lock` without a documented present need.
  Add only the explicitly approved opt-in local operator tab and separate quarantine store;
  do not add another provider or unrelated page.
- Do not edit `packages/market-data/src/market_data/domain/consolidation.py` or `src/market_leadership/application/consolidation_windows.py`. Edit `src/market_leadership/application/score_industry.py` only as needed for T087's CAP evidence and use-specific financial-permission enforcement. Do not change peer formulas or fallback; preserve scores and cohort behavior where their underlying uses remain permitted.
- Do not change feature 002 EPS consistency. This reading's EPS consistency is a different measure.
- Data-model state, quoted verbatim: "State | Yes | `available`, `unavailable`, or `error`."
- Empty reading, quoted verbatim: "If no pillar is counted, state is `unavailable`, score is absent, and the value 0 is not shown as the score."
- Error, quoted verbatim: "`error` is reserved for a failed evidence load or an unexpected scoring failure. It is not used for missing facts."
- List boundary, quoted verbatim: "The reading is not stored in the Discovery list cohort session result."
- Pillar budgets, quoted verbatim: "Nominal budget | Yes | 30, 20, 10, 10, 10, 15, or 10, in that name order."
- Pillar state, quoted verbatim: "State | Yes | `counted` or `not_counted`."
- Omitted pillar, quoted verbatim: "`not_counted` pillars have no earned points and are omitted from the reading's counted budget."
- Component state, quoted verbatim: "State | Yes | `scored`, `missing`, `not_meaningful`, or `reported_zero`."
- P/E, quoted verbatim: "Price-to-earnings is `not_meaningful` when earnings are missing or non-positive."
- EPS consistency, quoted verbatim: "EPS consistency is `missing` when fewer than four comparable year-over-year diluted-EPS pairs exist. It is not feature 002's positive-EPS count."
- Cash-flow sign, quoted verbatim: "The cash-flow sign uses free cash flow when present and otherwise operating cash flow."
- Dividends, quoted verbatim: "Dividends are `not_counted` for an explicit non-payer or when neither eligible dividend yield nor eligible payout is positive. Otherwise eligible components are scored, including a reported zero yield alongside a positive payout."
- Half up, quoted verbatim: "Half up means a non-negative value whose fractional part is exactly .5 rounds away from zero."
- Labels, quoted verbatim: "below 40% Weak, 40% up to 60% Mixed, 60% up to 80% Good, 80% or more Strong."
- History, quoted verbatim: "At most five points, oldest to newest, chosen from the latest scoreable quarters in the loaded bundle." "A quarter that cannot be scored is omitted, not stored as zero." "The displayed change is the latest score minus the oldest shown score. One point makes the change unavailable." "A historical point must not use a valuation observation dated after its period end."
- Layout, quoted verbatim: "The chart and the company-score reading share no pixels and keep at least a 16px gap, or the reading stacks fully under the chart."

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Limit the change to the existing detail score path

- [X] T001 Confirm branch `019-detail-score-reading` and do not add a dependency to `pyproject.toml` or `uv.lock`. Limit production edits to `packages/market-data/src/market_data/domain/fundamental_pillars.py`, `src/market_leadership/ui/components/stock_detail.py`, `src/market_leadership/ui/workflows/stock_lookup.py`, and `src/market_leadership/ui/workflows/discovery_page.py`. Do not edit `src/market_leadership/application/score_industry.py` or `packages/market-data/src/market_data/domain/consolidation.py`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Replace the detail-only 1–10 card type with one reading that later stories extend

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests

- [X] T002 Add a failing test in `tests/unit/domain/test_fundamental_pillars.py` that calls `score_company_reading` with no facts. Assert state is `unavailable`, the score is absent, and the value 0 is not shown as the score. Quote this data-model rule in the test name or assertion message: "If no pillar is counted, state is `unavailable`, score is absent, and the value 0 is not shown as the score."

### Implementation

- [X] T003 Make T002 pass by replacing `score_fundamental_pillars` and `FundamentalPillarCard` in `packages/market-data/src/market_data/domain/fundamental_pillars.py` with `score_company_reading` and a `CompanyScoreReading`. The reading state must be exactly `available`, `unavailable`, or `error`. An empty fact map returns `unavailable` with score absent. Do not fetch data, read session state, or call peer scoring. Leave `src/market_leadership/ui/components/stock_detail.py` importing the old names until T007.

**Checkpoint**: An empty fact map cannot be mistaken for a zero company score

---

## Phase 3: User Story 1 - Read One Company Score on the Detail (Priority: P1) 🎯 MVP

**Goal**: One company-score reading replaces the peer scorecard and the fundamental pillar card on stock detail.

**Independent Test**: Open a verified stock detail with one usable fact and with no facts. The first shows "Company score", an integer 0–100, and the point statement. The second shows unavailable and does not show 0. Neither shows "Peer scorecard" or "Fundamental pillars".

### Tests for User Story 1

- [X] T004 [P] [US1] Add a failing test in `tests/unit/domain/test_fundamental_pillars.py` for one reported gross margin of 70. Assert Quality is `counted` with nominal budget 30, the other six pillars are present, counted budget is 30, and the score is `round_half_up(100 * exact_earned / counted_budget)`. Assert the statement format "{displayed earned} of {counted} counted points = Company score {score}". Assert a label from the exact share using "below 40% Weak, 40% up to 60% Mixed, 60% up to 80% Good, 80% or more Strong." Assert half up rounds a non-negative .5 away from zero, not with Python banker's `round`.

- [X] T005 [P] [US1] Add a failing test in `tests/app/test_stock_detail.py` that renders detail with an attached company-evidence fact and with no facts. Assert the heading "Company score" is present, "Peer scorecard" and "Fundamental pillars" are absent, and the empty case does not render score 0. Update the existing "Peer scorecard" assertions in `test_stock_detail_uses_stable_identity_and_returns_to_industry` in the same file so they expect "Company score" instead.

### Implementation for User Story 1

- [X] T006 [US1] Implement the current-period score in `score_company_reading` in `packages/market-data/src/market_data/domain/fundamental_pillars.py`. Pillar nominal budgets are "30, 20, 10, 10, 10, 15, or 10, in that name order." A counted pillar's available components share that nominal budget equally. "`not_counted` pillars have no earned points and are omitted from the reading's counted budget." Displayed earned points are the exact sum rounded half up. The score uses the exact sum before that display rounding. Do not implement quarter history in this task.

- [X] T007 [US1] Map the already loaded company-evidence bundle to `score_company_reading` and render one "Company score" reading in `src/market_leadership/ui/components/stock_detail.py`. Remove the "Peer scorecard" and "Fundamental pillars" subsections. Show the company name, listing symbol, as-of period, integer score, label, and point statement without a separate score action. Do not pass the reading into Discovery session state. Quote and obey: "The reading is not stored in the Discovery list cohort session result."

- [X] T008 [US1] Keep failure isolation in `src/market_leadership/ui/components/stock_detail.py`. A scoring exception or failed evidence load uses state `error` and stays visible. Missing facts stay `unavailable`, not `error`. Quote: "`error` is reserved for a failed evidence load or an unexpected scoring failure. It is not used for missing facts." A score failure must not hide a valid chart, profile, or quarterly history, and a chart failure must not hide a valid company score. Update `test_profile_quarterly_chart_and_score_failures_stay_visible` and `test_one_path_failure_does_not_hide_the_other_three` in `tests/app/test_stock_detail.py` so the score path is the company score, not the peer card.

**Checkpoint**: User Story 1 is testable without component breakdown, score history, or list-score changes

---

## Phase 4: User Story 2 - See Which Facts Earned the Score (Priority: P1)

**Goal**: Each pillar shows points, completeness, and component readings, with missing facts excluded.

**Independent Test**: Score a fixture with one missing pillar, one missing component, a not-meaningful P/E, and a zero dividend yield with no positive payout. Completeness shows the gap, excluded facts are not zero, and the detail shows each scored component's value, unit, period, and ends without hover.

### Tests for User Story 2

- [X] T009 [P] [US2] Add failing tests in `tests/unit/domain/test_fundamental_pillars.py` for the component rules in `specs/019-detail-score-reading/contracts/company-score.md`. Assert component state is exactly `scored`, `missing`, `not_meaningful`, or `reported_zero`. Assert "Price-to-earnings is `not_meaningful` when earnings are missing or non-positive." Assert "EPS consistency is `missing` when fewer than four comparable year-over-year diluted-EPS pairs exist. It is not feature 002's positive-EPS count." Assert "The cash-flow sign uses free cash flow when present and otherwise operating cash flow." Assert "Dividends are `not_counted` at the pillar level when there is no positive dividend fact." Assert a reported zero margin is `reported_zero` or `scored`, not `missing`. Assert interest cover and insider ownership are `missing` when absent, without a fetch.

- [X] T010 [P] [US2] Add a failing test in `tests/app/test_stock_detail.py` that the company-score reading shows each scored component's latest value, unit, period, plain-language label, and scoring ends in secondary text. Assert completeness shows available facts out of defined facts beside a partial pillar. Assert the non-advisory sentence names the strongest and weakest counted pillars and says the reading is not a recommendation. Assert no reference-site product name, mascot, or trial prompt is rendered.

### Implementation for User Story 2

- [X] T011 [US2] Implement the component sets and ends in `packages/market-data/src/market_data/domain/fundamental_pillars.py` so T009 passes. Use these ends, first number scores 0 and second scores full points unless reversed: gross margin 0% and 70%; operating margin 0% and 30%; net margin 0% and 20%; return on capital 0% and 30%; revenue growth and diluted-EPS growth −10% and 35%; free-cash-flow margin −10% and 25%; current ratio 0.6 and 2.5; interest cover 1x and 8x; FCF yield 0% and 8%; insider ownership 0% and 10%; dividend yield 0% and 6%. Reversed: debt-to-equity 2.0 and 0.2; P/E 55 and 8; P/S 10 and 1; EV/EBITDA 30 and 8; payout 90% and 25%. Positive cash-flow sign scores full points and a non-positive reported value scores 0. Do not edit `packages/market-data/src/market_data/domain/fundamentals.py`.

- [X] T012 [US2] Render pillar completeness, component readings, and the non-advisory sentence from T011 in `src/market_leadership/ui/components/stock_detail.py`. Keep that text visible without hover and without leaving the detail. Do not add an insider or interest-cover request when the loaded bundle lacks those facts.

**Checkpoint**: User Story 2 explains the current score without quarter history or list changes

---

## Phase 5: User Story 3 - Keep the Price Chart and the List Score (Priority: P1)

**Goal**: The detail chart keeps User Story 1 from feature 017 and loses consolidation marks. The Discovery list keeps its peer Total Score.

**Independent Test**: Open the Discovery list, record the row Total Score, open a listed stock, and return. The detail chart still has price, both averages when history allows, volume, and the six ranges. It has no consolidation control. The list Total Score is unchanged. Find a stock does not call `score_selected_stock`.

### Tests for User Story 3

- [X] T013 [P] [US3] Add failing assertions in `tests/app/test_stock_detail.py` that detail passes no consolidation interval or window and renders no consolidation selectbox. Rewrite `test_automatically_loaded_history_preserves_typed_consolidation_intervals`, `test_consolidation_selection_defaults_to_latest_and_does_not_change_chart_period`, `test_detail_shows_every_window_and_subtle_pillar_thresholds`, and `test_consolidation_text_stays_above_and_outside_the_chart_host` so they assert the chart remains and the consolidation control is absent. Keep the six range labels `1m`, `3m`, `6m`, `12m`, `18m`, and `24m`. In `test_chart_host_stays_inside_its_column_and_stacks_above_the_scorecard`, assert the row style still sets `gap: 16px` outside `max-width: 640px` and stacks the score reading under the chart at that breakpoint. Quote: "The chart and the company-score reading share no pixels and keep at least a 16px gap, or the reading stacks fully under the chart."

- [X] T014 [P] [US3] Change `test_detail_open_automatically_loads_history_and_peer_score_once` and `test_lookup_history_failure_does_not_skip_peer_score_request` in `tests/app/test_stock_lookup.py` so they fail if Find a stock calls `score_selected_stock` while opening a detail. Assert chart history still loads and a history failure does not hide an available company score.

- [X] T015 [P] [US3] Add a failing assertion in `tests/app/test_discovery.py` around `test_contained_list_scores_once_and_reuses_listing_history`. The contained-stock list still shows "Total Score" from one cohort. Opening a row and returning does not replace that list result with the company score. The list does not show "Company score". Do not weaken `test_contained_list_uses_one_explicit_non_score_state`.

### Implementation for User Story 3

- [X] T016 [P] [US3] Stop rendering consolidation evidence in `src/market_leadership/ui/components/stock_detail.py`. Pass no consolidation interval or window into `src/market_leadership/ui/sector_chart.py`. Do not delete the chart primitive's optional overlay parameters. Do not edit `packages/market-data/src/market_data/domain/consolidation.py`. Keep candle colors, moving averages, and the six ranges.

- [X] T017 [P] [US3] Stop calling `score_selected_stock` from the open-detail path in `src/market_leadership/ui/workflows/stock_lookup.py`. Do not create a list cohort there. Do not pass a peer scorecard into `render_stock_detail`. Keep listing verification and chart-history loading.

- [X] T018 [P] [US3] Keep the one-cohort list Total Score in `src/market_leadership/ui/workflows/discovery_page.py`. Stop passing the peer scorecard into detail if `render_stock_detail` no longer displays it. Do not clear or overwrite the list cohort session result when a detail opens or closes. Do not render "Company score" on the list.

**Checkpoint**: The chart and list score survive without the dual cards or detail consolidation marks

---

## Phase 6: User Story 4 - See How the Company Score Moved (Priority: P2)

**Goal**: The same company score is shown for up to five loaded fiscal quarters, without using later valuation.

**Independent Test**: Provide five scoreable quarters and one quarter with only a later valuation snapshot. The reading lists five scores oldest to newest, the change equals the latest minus the oldest, and the later snapshot is not used. One scoreable quarter leaves the change unavailable.

### Tests for User Story 4

- [X] T019 [P] [US4] Add a failing test in `tests/unit/domain/test_fundamental_pillars.py` for quarter history. Assert "At most five points, oldest to newest, chosen from the latest scoreable quarters in the loaded bundle." Assert "A quarter that cannot be scored is omitted, not stored as zero." Assert "The displayed change is the latest score minus the oldest shown score. One point makes the change unavailable." Assert "A historical point must not use a valuation observation dated after its period end."

- [X] T020 [P] [US4] Add a failing test in `tests/app/test_stock_detail.py` that score history is visible as quarter labels and an integer change, and is not drawn on the price chart. Assert a one-quarter fixture shows the current score and an explicit unavailable change.

### Implementation for User Story 4

- [X] T021 [US4] Accept already loaded per-quarter fact maps in `score_company_reading` in `packages/market-data/src/market_data/domain/fundamental_pillars.py` and return `ScoreHistoryPoint` values that satisfy T019. Do not request an older financial bundle. Do not fill a past quarter from today's price.

- [X] T022 [US4] Map the loaded quarterly bundle into those historical fact maps and render the history beside the company score in `src/market_leadership/ui/components/stock_detail.py`. Omit quarters that cannot be scored. Do not draw the history on the price chart.

**Checkpoint**: All four user stories are independently checkable

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Prove the offline selectors and leave the human gates open

- [X] T023 Run the focused offline selectors from `specs/019-detail-score-reading/quickstart.md`, then Ruff and Pyright on the touched Python files. Do not add a dependency. Do not mark a live-provider test as part of the default suite.

- [X] T024 Record the selector result in `specs/019-detail-score-reading/quickstart.md`. Leave the 1440px and 390px browser check, the 10-detail review, and the 10-investor check open. Automated tests do not close those gates.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on T001. Blocks every user story.
- **User Story 1 (Phase 3)**: Depends on T003. No dependency on US2, US3, or US4.
- **User Story 2 (Phase 4)**: Depends on T006 and T007 because it extends the same scorer and renderer.
- **User Story 3 (Phase 5)**: Depends on T007 because T016 edits `stock_detail.py` after the dual cards are gone. T014, T015, T017, and T018 do not depend on US2.
- **User Story 4 (Phase 6)**: Depends on T011 so history uses the same component rules.
- **Polish (Phase 7)**: Depends on the desired stories. The MVP can stop after US1 and run only the US1 selectors.

### User Story Dependencies

- **US1 (P1)**: Start after Foundational. This is the MVP.
- **US2 (P1)**: After US1. Independently testable with domain fixtures and one detail render.
- **US3 (P1)**: After US1. Do not run T012 and T016 at the same time. Both edit `src/market_leadership/ui/components/stock_detail.py`.
- **US4 (P2)**: After US2. Do not run T012 and T022 at the same time. Both edit `stock_detail.py`.

### Within Each User Story

- Write the failing test and confirm it fails before the implementation task in that story.
- Domain scoring before detail rendering when both are in the same story.
- Do not start the next story's edit to a shared file until the current story's edit to that file is complete.

### Parallel Opportunities

- T004 and T005 can run together.
- T009 and T010 can run together.
- T013, T014, and T015 can run together.
- T016, T017, and T018 can run together after those tests exist.
- T019 and T020 can run together.
- T017 and T018 can run while US2 domain work is in progress only if no one is editing `stock_detail.py` for US2 at the same time.

---

## Parallel Example: User Story 3

```bash
# Tests in different files:
Task: "T013 detail chart and 16px layout assertions in tests/app/test_stock_detail.py"
Task: "T014 Find a stock must not call score_selected_stock in tests/app/test_stock_lookup.py"
Task: "T015 Discovery list Total Score stays in tests/app/test_discovery.py"

# Implementation in different files after those tests fail:
Task: "T016 remove detail consolidation marks in src/market_leadership/ui/components/stock_detail.py"
Task: "T017 stop the lookup peer-score request in src/market_leadership/ui/workflows/stock_lookup.py"
Task: "T018 preserve the list cohort in src/market_leadership/ui/workflows/discovery_page.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete T001 through T003.
2. Complete T004 through T008.
3. Stop and validate User Story 1 with `tests/unit/domain/test_fundamental_pillars.py` and `tests/app/test_stock_detail.py`.
4. Demo one detail that shows "Company score" and does not show the two old cards.

### Incremental Delivery

1. Setup and foundational reading type.
2. US1: one score instead of two cards.
3. US2: pillar and component explanations.
4. US3: chart and list score preserved.
5. US4: quarter history.
6. Polish: offline selectors only. Leave the browser and usability gates open.

### Parallel Team Strategy

After T003, one person can own `fundamental_pillars.py` for US1 and US2 while another prepares the US3 lookup and discovery tests. Only one person may edit `stock_detail.py` at a time.

---

## Notes

- Every task uses the required checkbox, ID, optional parallel marker, story label on story tasks only, and a file path.
- Do not copy the reference site's name, mascot, editorial prose, or trial prompt.
- Screening consolidation remains owned by feature 017 outside the detail chart.

---

## Amendment Phase 8: Baseline and Shared Fetch Contract

**Purpose**: Establish a measured active-view baseline and fail-first per-symbol contract.

- [X] T025 Record the unmodified provider-invocation count and elapsed time for an identical deterministic five-symbol active-view stock/ETF sequence, including an unchanged rerun and A-to-B-to-A return, in `specs/019-detail-score-reading/quickstart.md`; identify the fixture and count mocked downloader invocations separately from calls served by cache. Actual HTTP requests are not measured.
- [X] T045 Before further retrieval changes, record a separate deterministic five-symbol stock/ETF baseline through the actual stock and ETF view workflows and their actual cache layers in `specs/019-detail-score-reading/quickstart.md`, including unchanged rerun and A-to-B-to-A navigation. Identify the revision and existing amendment changes, fixture, windows and cache state; count workflow/cache, provider and mocked downloader calls separately. Identify each cache layer and explicitly record when a workflow has no Streamlit price cache; do not add one to manufacture the baseline. If a truly pre-change workflow baseline cannot be verified, label the available baseline accurately and record the missing baseline rather than inventing one.
- [X] T047 Document batch size, concurrency, timeout, retry and delay choices in `specs/019-detail-score-reading/research.md`, their reproducible supporting measurements or provider guidance, and a conservative bounded fallback when evidence is unavailable. Distinguish application policy from provider quotas and specify deterministic tests for the chosen limits and exhaustion behavior.
- [X] T052 Add deterministic tests in `tests/unit/infrastructure/test_market_data_providers.py` for T047's chosen batch size, timeout, delay, retry limits and conservative fallback, including boundary values and exhaustion. Test `Retry-After` delay seconds and HTTP-dates using an injected UTC clock, including past dates, 10 seconds and above 10 seconds, absent and unreadable instructions; do not shorten default delays, and stop automatic retries with an explicit failure for unreadable instructions or waits above 10 seconds. Test public exception-header and response-header mappings, case-insensitive header names, response-attached status, empty inspectable headers versus unavailable headers, and a surfaced `YFRateLimitError` without headers; a known rate limit without inspectable headers stops automatic retry but permits deliberate retry. Reconcile existing 429 fixtures with this intentional policy change without weakening timeout, 5xx or non-retryable coverage. Verify two 10-second waits are allowed when two retries remain: there is no separate total waiting-time budget. Verify explicitly selected failures use one-symbol downloader calls with zero, one and two configured retries for classified retryable failures, do not fan out an exhausted batch automatically, and preserve unrelated successes. Distinguish retry intent from ordinary refresh and diagnostic. Demonstrate failures before implementing new or defective behavior and record the baseline for behavior already working. Inject request, clock and delay behavior as needed; do not rely on live network calls or real waiting or claim injected headers prove live yfinance exposure.
- [X] T053 Complete and run the pre-change provider-port compatibility baseline in `tests/contract/test_runtime_market_data_providers.py`, `tests/contract/test_market_data_provider.py` and `tests/unit/infrastructure/test_market_data_cache.py`, covering yfinance, Massive, Parquet, request-wrapper and cache behavior, selected-provider behavior and affected cache consumers. Record each selector and its existing behavior before T028 without changing the previously recorded 48-test result; no implicit provider substitution is allowed. The post-change verification is T074.
- [X] T075 After the T053 baseline, add fail-first request-boundary tests in `tests/contract/test_runtime_market_data_providers.py` for verified listing, authoritative symbol, reviewed mapping revision, current permission context and explicit retry intent passing through provider selection and caching. Distinguish explicit retry from refresh and diagnostic. Verify explicit price-specific source assessment and applicable collection, normalized retention, display and derived-use permissions; approval for financial facts alone is insufficient. Test missing, invalid, unreviewed, expired, revoked and denied approval before cache reuse and remote acquisition, plus each affected use, and verify no credentials or user-specific selections appear in cached response values. Add assessment validation and persistence/migration regressions in `tests/unit/domain/test_company_evidence.py` and `tests/integration/test_company_evidence.py`, preserving existing company-evidence behavior. Run these tests before T028 and T078.
- [X] T081 Add fail-first local price-permission administration tests in `tests/integration/test_company_evidence_admin.py` for explicit reviewed creation, update and revocation; required evidence, expected-revision conflicts, invalid permissions and missing or denied approval; independent operation with quarantine disabled; and preservation of existing financial source assessments. Use synthetic evidence only.
- [X] T089 Add and run fail-first deterministic tests in `tests/unit/infrastructure/test_market_data_providers.py` before T029 for a classified non-rate-limit failure such as 503 with no visible instruction, one exposed header mapping inspectable and empty and another exposed mapping inaccessible. Exercise both exception-empty/response-inaccessible and response-empty/exception-inaccessible shapes; assert one attempt, no automatic delay, explicit failure and deliberate retry availability. Preserve tests for the default delay when no header mapping is inspectable on a non-rate-limit failure, stopping when rate-limit metadata is unavailable, and honoring a visible valid instruction. Record fail-first results in `specs/019-detail-score-reading/quickstart.md`; use injected metadata and do not claim live yfinance exposes these shapes.
- [X] T090 Before T029, add and run fail-first deterministic tests in `tests/unit/infrastructure/test_market_data_providers.py` for one visible valid `Retry-After` instruction and another exposed inaccessible header mapping. Exercise both exception-visible/response-inaccessible and response-visible/exception-inaccessible shapes for known 429 and classified non-rate-limit 503 failures. Assert 429 stops after one attempt without delay and allows deliberate retry; 503 honors the visible wait and existing default, 10-second cap and retry limits. Preserve T085/T089 controls for conflicting or unreadable visible instructions, empty/inaccessible mappings, and fully inaccessible mappings. Record the fail-first baseline in `specs/019-detail-score-reading/quickstart.md`; use injected metadata and do not claim live yfinance exposes these shapes.
- [X] T085 Add and run fail-first deterministic tests in `tests/unit/infrastructure/test_market_data_providers.py` before T029 for exposed exception and response header mappings together: an instruction in either mapping with the other empty, equivalent delay-seconds and HTTP-date waits using the same injected UTC time, conflicting waits, an unreadable instruction in either mapping, and an empty exception mapping with inaccessible attached response headers on a known rate limit. Assert conflicts, unreadable instructions and unconfirmed rate-limit absence stop automatic retry and expose a deliberate retry; apply the existing default to non-rate-limit failures without inspectable headers. Include classified 503 responses with a valid `Retry-After`, an unreadable instruction and conflicting mappings; verify bounded waits and no premature retry. Preserve timeout, 5xx and non-retryable coverage. Record the fail-first baseline in `specs/019-detail-score-reading/quickstart.md`; use injected metadata and do not claim live yfinance exposes these shapes.
- [X] T026 Add failing mixed stock/ETF tests for single-symbol and MultiIndex/flat frames, inclusive end dates, adjustment and action semantics, and per-symbol success versus ambiguous emptiness in `tests/unit/infrastructure/test_market_data_providers.py`.
- [X] T027 Add failing tests for bounded concurrency and retries, concurrent request isolation, known exceptions versus unclassified empty results, and preservation of successful symbols when another fails in `tests/unit/infrastructure/test_market_data_providers.py`.
- [X] T088 Add and run fail-first current-catalog authority tests in `tests/contract/test_runtime_market_data_providers.py` before the remaining T028 implementation. Through the actual request and cache boundaries, test a current verified listing and revision, a changed provider-symbol binding, a fabricated or missing listing, a superseded revision with an unchanged mapping, and missing, unreadable or invalid catalog authority. Cover both an eligible warm cache and forced acquisition; exercise refresh, selected retry and diagnostic intents. Assert invalid context never returns cached prices or reaches the source, and that a newly constructed authorized request against the current revision can acquire fresh data. Verify an unrelated catalog revision change makes all old-revision prices ineligible without misrepresenting targeted refresh behavior. Record fail-first results in `specs/019-detail-score-reading/quickstart.md`, separately from the completed T075 baseline; do not treat isolated context-model tests as proof of boundary enforcement. T039–T042 separately cover retained stale-price display.
  The retry and diagnostic intent cases check rejection before dispatch; successful provider retry and diagnostic behavior remain owned by T029 and T059.
- [ ] T028 Define typed per-symbol request context and outcomes in `src/market_leadership/application/ports.py`, including verified listing, authoritative symbol, reviewed mapping revision, current permission context, request identity, explicit selected-failure retry intent distinct from refresh and diagnostic, `"available", "unavailable", or "error"`, explicit non-success reason and actual retrieval time for successes. Carry intent through provider and cache boundaries without including it in successful price identity. Enforce data-model rules: "Selected permitted source; no implicit substitution."; "Nonempty, unique active-view symbols with their existing verified identities."; "Inclusive requested dates, interval, adjustment, actions and schema revision participate in identity."; "Binding and applicable source assessment/permission context remain part of financial evidence identity."; "`available`, `unavailable`, or `error`, with an explicit reason when not available."; "Time of the actual successful source acquisition, never reset by cache reuse."; and "Keep separate from retrieval time and fiscal period; unknown stays unknown." Inventory and adapt or preserve the contracts of `src/market_leadership/infrastructure/yfinance_provider.py`, `src/market_leadership/infrastructure/massive_provider.py`, `src/market_leadership/infrastructure/parquet_provider.py`, `src/market_leadership/application/request_market_data.py`, `src/market_leadership/infrastructure/market_data_cache.py`, `src/market_leadership/ui/cache.py` and affected consumers and test doubles. Preserve selected-provider and snapshot behavior; do not invent retrieval or availability timestamps. Reject missing, invalid or denied context before cache reuse or remote acquisition without silently converting ambiguity to success.
  Make T088 pass: obtain the current authoritative reviewed catalog via the configured entry and existing `CatalogReader`, verify the requested listing ID, authoritative symbol and revision against its verified listing record before price reuse or acquisition, and fail explicitly if authority is unavailable or invalid, the binding differs or the revision is superseded. Do not rely solely on caller-supplied context or a session-held snapshot, and do not silently substitute current identity into an old request. Cover forced, retry and diagnostic paths without bypassing the check on a cache hit; T041–T042 implement retained stale-price display.
- [X] T078 Extend the existing reviewed source-assessment authority in `packages/market-data/src/market_data/domain/company_evidence.py`, its persistence in `packages/market-data/src/market_data/company_evidence.py`, and runtime loading in `src/market_leadership/bootstrap.py` as needed to represent explicit selected-source price approval and collection, normalized retention, display and derived-use permissions. Keep company-financial-fact approval distinct. Make T075's direct assessment validation and persistence/migration tests pass; the request-boundary and use-propagation tests remain open until T028 and T031–T032 are complete and are verified by T084. Preserve existing company-evidence behavior, do not treat synthetic fixtures as real provider-rights evidence, and document any assessment schema migration and cache invalidation in T054.
- [ ] T082 Extend the trusted local administration command in `services/market-structure/src/market_data_tools/company_evidence_admin.py` and its existing entry point `src/market_leadership/company_evidence_admin.py` as needed to make T081 pass after T078. Record, update and revoke reviewed price-specific permissions with required evidence and conflict-safe expected revisions; do not automatically grant approval or depend on the optional quarantine tab. Document owner-controlled command and store access, installation, usage, review evidence, expiry and revocation in `specs/019-detail-score-reading/quickstart.md`; use no real provider approval in examples.
- [ ] T029 Implement measured active-view request coalescing, bounded batches, concurrency and retries in `src/market_leadership/infrastructure/yfinance_provider.py` and classified public error metadata handling in `src/market_leadership/infrastructure/provider_errors.py`. Honor exposed `Retry-After` according to T047; stop automatic retry for a surfaced known rate limit whose headers cannot be inspected, without claiming that swallowed yfinance errors or hidden HTTP requests are classified. Consume T028's explicit retry intent: retry selected failures in one-symbol downloader calls within T047's classified-error retry and delay limits, without automatic batch fan-out or invalidating unrelated successes. Preserve `auto_adjust=True`, `actions=True`, ticker grouping, inclusive application end dates, split evidence and independent per-symbol outcomes; do not rely on private yfinance globals or undocumented quotas.

**Checkpoint**: The concurrency-isolation slice already has a fail-first test and implementation.
For each remaining T026–T027 behavior, demonstrate a failure before its implementation and a
pass afterward; no other provider is implicitly selected. Validate existing provider contracts
before continuing.

## Amendment Phase 9: User Story 5 — Active-View Stock and ETF Prices

**Goal**: Load only active-view prices, retaining successful rows and reusing fresh results.

**Independent Test**: A mixed five-symbol fixture retains successful symbols when one fails,
identifies ambiguous emptiness, and makes no additional remote call on an unchanged fresh rerun.

- [ ] T030 [US5] Add failing tests for mixed stock/ETF active-view requests, matching fresh reuse across overlapping batches, A-to-B-to-A return, missing/denied context, listing, provider, mapping revision, window, parameter, schema and permission isolation, targeted refresh without invalidating unrelated symbols, and partial result propagation in `tests/unit/test_load_stock_history.py`, `tests/unit/infrastructure/test_market_data_cache.py` and `tests/app/test_discovery.py`. Extend `tests/benchmarks/active_view_fetch.py` with explicitly synthetic reviewed listings, mapping revision and matching permissions after the request boundary supports them; preserve original symbols, windows and view sequence. Add `tests/benchmarks/test_active_view_fetch.py` to verify the post-change fixture makes exactly one total provider call. Preserve and label the recorded pre-change baseline, which lacked those identity inputs; coordinate shared cache test edits with T053 and T039.
  Supply a valid synthetic reviewed catalog through the configured catalog authority, with its catalog-computed revision unchanged across the benchmark sequence. Test catalog-revision changes separately: old-revision entries are ineligible even when an unrelated listing change leaves their mappings unchanged.
- [ ] T079 [US5] Add fail-first Discovery tests in `tests/integration/test_discover_sectors.py` and `tests/app/test_discovery.py` proving that a reviewed ETF, benchmark and every reviewed basket constituent carry the matching verified listing and current price permission through the request boundary. Test an unavailable or unauthorized constituent without changing the reviewed basket composition, and verify unrelated valid views remain usable. Coordinate the shared AppTest edits with T030 and T061.
- [ ] T031 [US5] Wire verified listing, reviewed mapping revision, current permission context, per-symbol outcomes and active-view-only requests through `src/market_leadership/application/load_stock_history.py`, `src/market_leadership/application/discover_sectors.py`, `src/market_leadership/application/request_market_data.py`, `src/market_leadership/ui/workflows/discovery_page.py`, and `src/market_leadership/ui/workflows/stock_lookup.py`; preserve valid charts, ETF discovery and list cohort behavior when one symbol fails.
- [ ] T080 [US5] Preserve or resolve verified listing identities for ETF representations, benchmarks and reviewed basket constituents through `src/market_leadership/application/industry_representations.py` and `src/market_leadership/application/discover_sectors.py` as needed, and carry them to the shared price request boundary. Preserve reviewed composition and existing unavailable behavior; make T079 pass after T028 and T078.
- [ ] T032 [US5] Update `src/market_leadership/infrastructure/market_data_cache.py` and `src/market_leadership/ui/cache.py` to accept the verified listing, reviewed mapping revision and current permission context from T028/T031, recheck permissions before reuse, and reuse validated fresh per-symbol successes across overlapping batches only with matching provider, verified listing, authoritative symbol, mapping revision, window, parameters, schema and applicable permissions. Explicitly reject missing, invalid or denied context before reuse or acquisition. Preserve actual retrieval time and targeted refresh without invalidating unrelated successes; never publish failed, ambiguous or excluded symbols as successful data.
  Recheck current catalog authority outside any Streamlit or disk cache hit that would otherwise bypass it; no old-revision price is reusable after a catalog-wide revision change. Apply the same rule to retained stale display in T041–T042.
- [ ] T083 [US5] Add and run fail-first controlled local-command-to-runtime integration tests in `tests/integration/test_company_evidence_admin.py` and `tests/contract/test_runtime_market_data_providers.py`: a synthetic reviewed price approval enables only its permitted uses; revocation blocks subsequent affected cache reuse and acquisition; quarantine remains disabled and unrelated company-evidence behavior is preserved. Run before T031–T032 and T082; use no live provider calls or real approval evidence.
- [ ] T084 [US5] After T028, T031–T032, T041–T042 and T082, run T075's complete request-boundary and use-propagation regressions and T083's controlled local-command-to-runtime integration tests in `tests/integration/test_company_evidence_admin.py` and `tests/contract/test_runtime_market_data_providers.py`, and record results in `specs/019-detail-score-reading/quickstart.md`. Preserve the fail-first baseline and do not describe synthetic approvals as actual provider rights.
  Also rerun T088's current-catalog authority regressions and T039–T040's stale-display catalog cases after all affected request, cache and workflow paths are wired; record their results separately from the fail-first runs.

**Checkpoint**: T030 fails before T031–T032 and passes afterward; existing stock and ETF prices,
adjustment and screening semantics remain intact.

## Amendment Phase 10: User Story 6 — More Available Stock Facts

**Goal**: Use eligible selected-source facts for the verified stock without inventing evidence.

**Independent Test**: A verified stock fixture with complete statements and current observations
shows each eligible score fact with the right value, unit and provenance, while missing and
historically unprovable facts remain excluded.

- [ ] T033 [P] [US6] Add failing acquisition tests in `tests/integration/test_yfinance_fundamentals.py` for current assets, interest expense, cash flow, dividend, valuation and insider percentage fields, numeric/unit validation, partial provider errors and bounded optional active-stock requests.
- [ ] T034 [P] [US6] Add failing derivation and temporal tests in `tests/unit/test_fundamentals.py` and `tests/unit/domain/test_fundamental_pillars.py` for ROE then ROIC, interest cover, cash-flow signs, eligible valuation and dividend ratios, valid denominators, quarter/TTM alignment, reported zero, and inclusion of eligible retrieved-current multiples only in the current score when historical availability is unproven.
- [X] T077 [US6] Add regression fixtures in `tests/unit/domain/test_fundamental_pillars.py` for eligible zero dividend yield with positive payout: with no explicit non-payer status, assert the pillar is counted, both facts are scored, the yield remains reported zero, and completeness and points use both components. Also cover zero yield with no positive payout and explicit non-payer status with a positive fact as uncounted, plus a reported-zero non-dividend pillar as counted. Run and record the existing-behavior baseline; demonstrate failure first for any behavior that requires a change, without fabricating a failing baseline for behavior already correct. Complete before T038 and coordinate shared test edits with T034.
- [ ] T035 [P] [US6] Add failing identity, provenance, partial-failure and user-visible component tests in `tests/integration/test_company_evidence.py` and `tests/app/test_stock_detail.py`; verify retrieved-current labels, actual retrieval times and unknown observation dates, an available score with "financial period unavailable" when no fiscal period is established, unavailable components, score failure isolation, and existing chart/list behavior.
- [ ] T036 [US6] Extend `src/market_leadership/infrastructure/yfinance_fundamentals.py` and `packages/market-data/src/market_data/domain/fundamentals.py` to normalize supported public single-ticker responses and derive score facts only from comparable inputs; preserve units, reporting currency, fiscal basis and actual provider/retrieval dates, and leave unreported facts unavailable.
- [ ] T037 [US6] Extend identity-gated provenance and permitted observations in `src/market_leadership/application/load_company_evidence.py` and `packages/market-data/src/market_data/domain/company_evidence.py`; apply bounded active-stock acquisition only where needed and prevent cross-issuer or unauthorized attachment.
- [ ] T038 [US6] Update `src/market_leadership/ui/components/stock_detail.py` and `packages/market-data/src/market_data/domain/fundamental_pillars.py` to use the verified new observations, enforce ROE otherwise ROIC rather than ROCE, keep fact periods and units visible, label retrieved-current multiples with their retrieval time and any unknown observation date, display "financial period unavailable" without inferring a period when needed, and exclude historically unprovable current snapshots without changing peer formulas. Preserve the T077 dividend precedence and make its regressions pass.

**Checkpoint**: T033–T035 fail before corresponding implementation; re-run them after
T036–T038. Provider coverage is not assumed to be complete.

## Amendment Phase 11: User Story 7 — Explicit Stale and Partial Results

**Goal**: Distinguish an eligible retained success from a failed refresh and an unavailable result.

**Independent Test**: An eligible exact-request last success is explicitly stale after a failed
refresh through the 24-hour boundary; expired or unauthorized values are never presented.

- [ ] T039 [P] [US7] Add failing clock-controlled tests in `tests/integration/test_fundamental_cache.py` and `tests/unit/infrastructure/test_market_data_cache.py` for one-hour freshness, exact request and authorization matching, targeted refresh, failed attempts, and retained last success at and beyond 24 hours.
  For retained prices, also test that unavailable or invalid catalog authority, changed binding and a superseded revision prevent stale reuse even when the previous mapping is unchanged.
- [ ] T040 [US7] Add failing AppTests in `tests/app/test_discovery.py` and `tests/app/test_stock_lookup.py` for partial batches and a visible stale label, original retrieval time and refresh failure; verify stale values are not silently used as fresh scoring or screening inputs.
  Verify that stale prices are not displayed when current catalog authority is unavailable or invalid, the binding changed or the request revision is superseded.
- [ ] T041 [US7] Implement separate successful-value retention and refresh-failure state in `src/market_leadership/ui/cache.py` and `src/market_leadership/infrastructure/market_data_cache.py`. Enforce data-model rules: "Exact match of provider, symbol, window, parameters, schema and applicable authorization."; "Validated, still permitted and no more than 24 hours old after a failed refresh."; "Explicit reason, separate from the successful value."; and "`fresh`, `stale`, or `unavailable`; stale never means a successful refresh." Do not cache failures as successes.
  Revalidate the retained price against the current authoritative reviewed catalog before stale reuse; a changed binding, superseded revision or unavailable or invalid authority blocks it explicitly.
- [ ] T042 [US7] Integrate explicit per-item stale and error presentation with retry in `src/market_leadership/ui/workflows/discovery_page.py`, `src/market_leadership/ui/workflows/stock_lookup.py`, and `src/market_leadership/ui/components/company_evidence.py`; do not clear unrelated entries or silently promote stale values to fresh scores.
  Do not display a retained stale price when current catalog validation fails; present the explicit failure instead.

**Checkpoint**: T039–T040 fail before T041–T042 and pass afterward. Stale display does not
hide the refresh failure or bypass identity and permission checks.

## Amendment Phase 12: Validation and Release Gates

- [ ] T076 After T028–T032, T041, T059, T069 and T078–T080, adapt provider/cache instrumentation and required test-only identity and permission context in `tests/benchmarks/test_active_view_workflow.py` to the changed port before T043. Retain the T045 synthetic stocks/ETF, cutoff, views, navigation, requested workload, initial cache state and exclusion of financial acquisition; identify fixture or instrumentation changes and non-comparable measurements for T046 without altering the recorded baseline.
- [ ] T043 Run the focused offline suites and Ruff/Pyright for affected files as specified in `specs/019-detail-score-reading/quickstart.md`; compare the recorded baseline and post-change five-symbol invocation counts, disclose the added synthetic identity/permission context, require exactly one total provider call and zero calls on the unchanged fresh rerun, and report timings without a guaranteed percentage.
- [ ] T054 Document the provider-port, source-assessment and cache compatibility decisions and versioning impact in `specs/019-detail-score-reading/research.md` and `specs/019-detail-score-reading/quickstart.md` after T074 and the affected interface and cache changes. If incompatible, include caller and assessment migration and cache schema invalidation guidance; otherwise explicitly record why existing callers, assessments and cache data remain compatible.
- [ ] T046 Re-run the T045 workflow fixture in `tests/benchmarks/test_active_view_workflow.py` after T076 adapts its provider/cache instrumentation and test context, and record fixture/instrumentation differences and comparable workflow/cache, provider and mocked downloader counts and timings separately in `specs/019-detail-score-reading/quickstart.md`. Preserve the recorded T045 baseline and identify when a cache layer or measurement cannot be compared directly. Require zero new mocked downloader calls on the unchanged fresh rerun; do not equate mocked calls with HTTP requests or claim a comparison to a missing pre-change baseline.
- [ ] T048 Perform the SC-001 and SC-002 scripted review of 10 verified stock details with mixed complete and missing facts; record the identification time and correctness against the specified thresholds in `specs/019-detail-score-reading/quickstart.md`. For SC-006, check all sampled history points for absence of later valuation and each sampled detail with five scoreable quarters for latest-minus-oldest change; record whether any sample qualifies. If the review, history points or a qualifying five-quarter sample is unavailable, record the corresponding check as an open release gate.
- [ ] T049 Perform the SC-003 scripted task with 10 investors unfamiliar with the detail; record the count of correct responses against the required nine in `specs/019-detail-score-reading/quickstart.md`. If unavailable, record this as an open release gate.
- [ ] T050 Check SC-004 on 10 stocks with qualifying consolidation windows, at each of the six chart ranges, and record chart content and absence of consolidation markings in `specs/019-detail-score-reading/quickstart.md`. If unavailable, record this as an open release gate.
- [ ] T051 Check SC-005 on 10 sampled details at both 1440px and 390px, including overlap, touch, no-hover readability and page-wide scrolling; record results in `specs/019-detail-score-reading/quickstart.md`. If unavailable, record this as an open release gate.
- [ ] T044 Record offline results, both benchmark comparisons, timing, implementation limitations and unresolved review and rights gates in `specs/019-detail-score-reading/quickstart.md`; do not treat AppTests as a substitute for browser checks or mark an unperformed review complete.

### Amendment Dependencies and Parallel Work

- T025–T027, T045 and T053 precede remaining T028–T029 work; T075 follows the T053 baseline
  and precedes T078, which precedes T028 and the permission-dependent parts of T031–T032.
  T088 precedes the remaining T028 implementation; T084 verifies T088 and the stale-display
  catalog cases after T031–T032 and T041–T042.
  T081 and T083 precede T082, which follows T078; T083 also follows T028 and precedes T031–T032.
  T084 follows T028, T031–T032, T041–T042 and T082 and precedes T074 and T076.
  T079 precedes T080, which follows T028 and T078; coordinate its shared edits with T031.
  T047 precedes T052, T085, T089 and T090; all precede remaining T029 work. Coordinate
  T026, T027, T052, T085, T089 and T090 because they edit the same file. T028 precedes the T030 fixture update;
  T029 precedes T031–T032, and T030 precedes its implementation.
- T033–T035 precede T036–T038; T077 precedes T038, and its shared test edits are coordinated
  with T034. T045 precedes further retrieval changes in T036–T037.
  The stock-fact slice may run independently of the price slice, except for shared cache edits.
- T039–T040 precede T041–T042. Coordinate T032 and T041 sequentially because they edit the
  same cache files; coordinate T031 and T042 sequentially because they edit the same workflows.
  Coordinate T030 and T040 because both edit `tests/app/test_discovery.py`.
- T074 verifies T053 after the provider and cache interface changes. T054 follows T074. T076
  follows T028–T032, T041, T059, T069 and T078–T080 and prepares the workflow fixture before T043; T043
  follows T054 and all implementation and tests. T046 follows T043 and uses that fixture.
  T048–T051 follow the implemented detail and may be attempted independently. T044 records
  their results or unresolved status after T043 and the comparison attempt; an unavailable
  review remains unchecked and a release gate. Provider display and derived-use permissions
  remain a separate pre-publication gate.

---

## Amendment Phase 13: User Story 8 — CAP Labels and Stock Failure Diagnostics

**Goal**: Preserve the stock list and cohort score while making CAP concise and source failures
independently visible, attributable only when actual evidence supports a classification.

**Independent test**: Boundary market-cap fixtures produce S/M/L/XL at $2B, $10B and $50B;
mixed stock/ETF results retain successes, show ambiguity or observed typed failures per row,
and do not silently remap a verified listing.

- [X] T055 [P] [US8] Add fail-first boundary and unavailable-state tests to `tests/unit/ui/test_progressive_tape.py` and `tests/app/test_discovery.py` for S `<$2B`, M `[$2B,$10B)`, L `[$10B,$50B)`, XL `≥$50B`, preserving the existing market-cap eligibility, peer Total Score and successful row actions; add a browser-testable ticker/CAP font-size selector.
- [X] T056 [US8] Make T055 pass in `src/market_leadership/ui/components/progressive_tape.py` using shared rendered ticker/CAP typography, an accessible explanation without hover, and the same eligibility and cohort behavior; do not add per-row acquisition.
- [ ] T086 [US8] Add and run fail-first CAP evidence tests in `tests/integration/test_yfinance_fundamentals.py`, `tests/integration/test_fundamental_cache.py`, `tests/app/test_score_industry.py`, `tests/unit/ui/test_progressive_tape.py` and `tests/app/test_discovery.py` as applicable. Exercise end-to-end reuse of a finite positive observation bound to the same verified listing with a direct USD designation or an explicitly documented source rule connecting the value to an available USD currency field. Include missing, unknown and non-USD currency; an unsupported currency-field assumption; missing, mismatched and unverified listing binding; and valid threshold boundaries. Separately test CAP-display denial with independently permitted peer-score uses, and missing, denied or revoked permission affecting peer-score inputs. Verify affected acquisition, cache reuse and scoring are blocked, with explicit non-score states when required inputs are not permitted. After revocation, verify no cached or session-held cohort score dependent on the affected input remains visible as permitted, including scores for other rows; an independent permitted cohort and unrelated row actions remain usable. Use synthetic evidence and source rules without claiming a real provider supplies them. Assert no conversion or additional CAP fetch and preserve cohort behavior for permitted uses. Record fail-first results separately from the historical T055 baseline.
- [ ] T087 [US8] Make T086 pass by carrying the existing market-cap observation's verified listing binding and supported denomination evidence through `src/market_leadership/infrastructure/yfinance_fundamentals.py`, `src/market_leadership/bootstrap.py`, `src/market_leadership/ui/cache.py`, `src/market_leadership/application/score_industry.py`, `src/market_leadership/ui/workflows/discovery_page.py` and `src/market_leadership/ui/components/progressive_tape.py` as needed, reusing existing identity and source-evidence mechanisms. Show CAP unavailable unless FR-026 is satisfied; do not infer USD from ticker, exchange or an undocumented field relationship. Enforce current permissions for each intended use before affected acquisition, cache reuse and scoring; recheck cached and session-held cohort results before display and prevent reuse of every score dependent on a denied or revoked input. Preserve independently permitted peer scores when CAP display alone is denied; show an explicit non-score state when required score inputs are not permitted. Do not add a fetch, convert currency, fabricate provider semantics, or change peer formulas or fallback. Preserve cohort behavior for permitted uses. Document supported source evidence and any affected interface or cache migration/versioning in `specs/019-detail-score-reading/research.md` and `specs/019-detail-score-reading/quickstart.md`; preserve the recorded T055–T056 results.
- [ ] T057 [US8] Add fail-first tests in `tests/unit/infrastructure/test_market_data_providers.py` for mixed successes, ambiguous empty batches, actual typed timezone/no-price exceptions, unknown exceptions, deliberately requested one-call diagnostics, timeout/adjustment/action/window semantics and isolation; use injected fakes and do not read private yfinance globals.
- [ ] T058 [P] [US8] Add fail-first verified-symbol-equivalence and collision tests in `tests/unit/test_load_stock_history.py`, `tests/integration/test_stock_membership.py` and `tests/integration/test_discover_sectors.py`: preserve exchange suffixes, only convert a dot share class when the verified catalog explicitly pairs the dotted and corresponding hyphenated spellings for the same listing, carry explicit unverified-equivalence notice state for stock, ETF and benchmark listings without inferring the dot's meaning, and reject cross-listing collisions. Include identical dotted ticker/provider-symbol values without reviewed dot-to-hyphen equivalence: preserve the provider symbol and retain the notice state. Omit the notice state when the explicit same-listing equivalence is verified.
- [ ] T059 [US8] Implement T057 in `src/market_leadership/infrastructure/yfinance_provider.py` and `src/market_leadership/application/ports.py` after T026–T029: retain batch results, allow at most one explicit `Ticker.history(..., raise_errors=True)` diagnostic for an authorized selected symbol and exact window, classify only actually observed public exceptions and validate any returned price normally.
- [ ] T060 [US8] Implement T058 in `src/market_leadership/application/load_stock_history.py`, `src/market_leadership/application/discover_sectors.py` and the existing catalog identity boundary under `packages/market-data/src/market_data/catalog.py` after T031; use each stock, ETF or benchmark listing's reviewed ticker/provider-symbol pairing and catalog revision, recognizing equivalence only for the explicit same-listing dotted-to-hyphen pairing, not identical dotted values. Carry the unverified-equivalence notice state to active views independently of price success or failure, and do not guess aliases, invent an alias table, change listed membership or suppress non-yfinance provider behavior.
- [ ] T061 [US8] Add fail-first per-row failure, deliberate diagnostic/retry, successful-neighbor and no-delisting-claim AppTests in `tests/app/test_discovery.py`, including unchanged rerun, identity changes and no cross-row refresh. Verify selected retry intent reaches the request boundary distinctly from refresh and diagnostic. Add a controlled UI-to-provider retry fixture in `tests/app/test_discovery.py` with an eligible matching cached value, a selected failure and an unrelated successful symbol; assert explicit retry reaches the mocked downloader in one-symbol calls within the configured retry limits instead of being served from cache, preserves the unrelated success, and obeys current identity and permission checks. In `tests/app/test_discovery.py`, `tests/app/test_stock_lookup.py` and `tests/app/test_stock_detail.py`, use displayed stock, ETF and benchmark fixtures to test that each affected dotted ticker visibly explains unverified dot-to-hyphen equivalence beside its symbol without hover, preserves successful results, and does not display that notice for verified equivalence. Exercise stock details opened from Discovery and Find a stock, including an identical dotted ticker/provider-symbol pair without reviewed equivalence; do not add symbol displays solely for the notice.
- [ ] T062 [US8] Integrate T061 in `src/market_leadership/ui/workflows/discovery_page.py`, `src/market_leadership/ui/workflows/stock_lookup.py`, `src/market_leadership/ui/components/progressive_tape.py`, `src/market_leadership/ui/components/stock_detail.py` and `src/market_leadership/application/load_stock_history.py` after T030–T032 and T060; show explicit visible reasons/window and the FR-028 notice beside each affected displayed stock, ETF and benchmark symbol in the active view without hover, including stock details opened from Discovery and Find a stock, without adding symbol displays solely for the notice. Carry selected retry intent to the request boundary and preserve valid rows, exact selected-provider behavior and list score.

## Amendment Phase 14: User Story 9 — Reviewed Quarantine and Local Operator Tab

**Goal**: Persist evidence and reviewed temporary exclusions separately from price successes;
permit only locally authenticated operators to approve and release exact-scope exclusions.

**Independent test**: An injected-clock candidate does not block; authorized review blocks only
its exact scope until release or expiry at most seven days later, explicit retry remains possible,
and unconfigured or unauthorized mutations fail.

- [ ] T063 [P] [US9] Add fail-first repository tests in `tests/unit/infrastructure/test_quarantine_store.py` for transactional candidate/approval/release/audit persistence, concurrent writes, schema version, corrupt/unavailable store, sanitized evidence, UTC time and expiry boundaries. Quote invariant: "A failure becomes a candidate, not an exclusion."
- [ ] T064 [P] [US9] Add fail-first authorization and AppTests in `tests/app/test_quarantine_operator.py` and `tests/unit/ui/test_operator_auth.py` for absent, empty and whitespace-only secrets; missing, invalid, known-outdated, owner-revoked or wrong-deployment verification and security-review records, including revocation during an authorized session and a mismatched listener-configuration fingerprint; loopback-only prerequisites; timing-safe comparison; atomic five-failure lockout across new sessions, concurrent attempts and restarts; unavailable limiter; exact 15-minute idle and one-hour total expiry across new sessions and concurrent attempts before restart and after a new sign-in, and invalidation of existing authorization and required reauthentication on restart; server-side mutation checks; no secrets in logs/audit; disabled service causing no store access; existing four-tab navigation and the opt-in fifth `Quarantine Review` tab. Model owner-reported exposure without claiming automatic tunnel detection.
- [ ] T065 [US9] Define scoped quarantine records and lifecycle in `src/market_leadership/application/quarantine.py` and implement a configured versioned SQLite repository in `src/market_leadership/infrastructure/quarantine_store.py`; write state changes and sanitized audit events atomically. Enforce data-model rules: "Provider, verified listing ID, authoritative provider symbol, reviewed mapping revision, inclusive request dates and relevant history parameters."; "Observed time, sanitized reason, source and classification: ambiguous empty, observed timezone exception, observed no-price exception, or other known error. Do not infer permanent inactive status."; "Authenticated local operator session; reason, approval time, exact candidate scope and explicit expiration no later than seven days after approval. Shared-secret authentication does not establish a personal identity."; "`candidate`, `approved`, `released`, `expired`; failure candidates do not themselves block requests."; and "A deliberate retry bypasses only the selected exclusion for one logical request, which may contain the bounded provider attempts; record outcome separately. Release requires review and an audit event. Store no secrets or unbounded provider payloads."
- [ ] T066 [US9] Implement opt-in deployment configuration and authenticated local operator session in `src/market_leadership/config.py`, `src/market_leadership/ui/operator_auth.py` and `src/market_leadership/infrastructure/quarantine_store.py` after T065. Require the deployment verification/review record to identify the reviewed deployment, listener-configuration fingerprint, verification evidence and passing security review; reject missing, invalid, mismatched or owner-revoked records, including during an authorized session, and fail mutations closed when the record cannot be checked. Reject missing or empty secrets. Require owner-verified loopback-only access and do not claim automatic detection of independently added tunnels. Atomically persist the deployment-wide limiter across sessions and restarts: five failures in a rolling 15 minutes lock sign-in for 15 minutes; fail sign-in closed if limiter state is unavailable. Expire authorization after 15 minutes idle or one hour total and recheck on every mutation. Invalidate existing authorization at application restart and require a new sign-in without resetting the limiter. Never store secrets or claim a named identity from a shared password.
- [ ] T067 [US9] Implement the dedicated `Quarantine Review` operator tab and review/approval/release/diagnostic controls in `src/market_leadership/app.py` and `src/market_leadership/ui/workflows/quarantine_operator.py`, integrating T065–T066 without altering unrelated tab names or namespaced state; fail closed if configuration or private deployment controls are absent.
- [ ] T068 [US9] Add fail-first integration tests in `tests/integration/test_quarantine_workflow.py` and `tests/app/test_discovery.py` covering exact provider/listing/symbol/mapping/window/parameter scope, expiry instant, changed permissions, deliberate one-logical-request retry with bounded provider attempts, no automatic release, store failures, no success-shaped cached exclusion and other-symbol isolation.
- [ ] T069 [US9] Wire reviewed scope checks and record eligible observed failures as nonblocking candidates through `src/market_leadership/application/load_stock_history.py`, `src/market_leadership/ui/workflows/discovery_page.py` and `src/market_leadership/ui/cache.py` after T062 and T065–T068; candidate creation needs no operator login but cannot approve an exclusion, explicit retry bypasses only its selected exclusion, normal validation/permission applies and any failure stays visible.

## Amendment Phase 15: Stock-List Validation and Release Gates

- [ ] T070 Document local operator configuration, loopback-only binding and no external proxy/tunnel, owner verification and protected deployment record, security-review approval, re-verification before re-enabling after changes, secret provisioning, authentication limits, SQLite schema/version and migration, backup/recovery, audit and seven-day expiry in `specs/019-detail-score-reading/quickstart.md`; do not include a real credential or claim that a flag or record proves locality.
- [ ] T071 Run the focused offline suites, Ruff and Pyright for new/affected production files, T025 and T045/T046 comparisons, and record results in `specs/019-detail-score-reading/quickstart.md`; include diagnostic calls, policy compatibility and unchanged fresh-rerun counts separately from mocked downloader calls.
- [ ] T072 Browser-check CAP/ticker computed font-size equality, visibility, controls and no horizontal page scrolling at 1440px and 390px, including optional local operator navigation and SC-015's notice beside affected displayed stock, ETF and benchmark symbols in active views and stock details opened from Discovery and Find a stock, with verified and unverified fixtures including identical dotted ticker/provider-symbol values, and record in `specs/019-detail-score-reading/quickstart.md`; leave the release gate open if unperformed.
- [ ] T073 Obtain and record a security review of authentication, shared limiter, authorization, mutation boundaries, secret handling, session lifetime, deployment-owner evidence of loopback-only access with no external proxy/tunnel, owner revocation procedure and trusted-owner exposure-detection limitation in `specs/019-detail-score-reading/quickstart.md`; keep operator enablement blocked when unperformed or evidence is invalid. Do not claim continuous tunnel monitoring.
- [ ] T074 Reconcile and re-run the T053 compatibility regressions in `tests/contract/test_runtime_market_data_providers.py`, `tests/contract/test_market_data_provider.py` and `tests/unit/infrastructure/test_market_data_cache.py` after T028, T029, T032, T041, T059, T069 and T078–T080. Verify yfinance, Massive, Parquet, request-wrapper and cache implementations and affected test doubles; preserve provider selection and snapshot semantics, confirm no implicit substitution and record intentional incompatibilities for T054 migration/versioning guidance.

### Stock-List Amendment Dependencies

- T055 precedes T056; T086 and T056 precede T087. Coordinate T086–T087 with T031, T036–T037,
  T061–T062 and other work touching the same list, evidence or test files. T043, T071 and T072
  follow T087. T057–T058 precede T059–T060; T059 depends on T026–T029, T060 follows
  T031, and T061
  precedes T062, which depends on T030–T032 and T059–T060.
- T063 and T064 are independent test work; T065 follows T063, T066 follows T064 and T065, and T067
  follows T065–T066. T068 precedes T069, which also follows T062 and T065–T067.
- T074 follows T053, T028–T029, T032, T041, T059, T069 and T078–T080; T054 follows T074, then T043 and
  T046 follow in that order. T070 follows the actual storage/auth design; T071 follows T046,
  T054 and all implementation tasks. T072–T073 are release gates following the relevant
  implementation. T044 records the results or unresolved gates after these validation attempts.
- Parallel example: T055 and T063/T064 can run in separate files; coordinate T057 with T026,
  T027 and T052; coordinate T061/T068 with existing edits to `tests/app/test_discovery.py`,
  T061 with T035 in `tests/app/test_stock_detail.py`, and T062 with T038 in
  `src/market_leadership/ui/components/stock_detail.py`.
- Incremental MVP: T055–T056 delivered CAP presentation, while T086–T087 remain necessary
  to verify and enforce its listing and USD eligibility; T057–T062 build on the
  shared price outcome work; T063–T069 add reviewed quarantine only after its tests and
  security boundaries. Do not mark the overall amendment complete until T070–T073 and earlier
  applicable release gates are satisfied.

### Parallel Examples by Story

- US1: T004 and T005 exercised separate domain and detail tests; both are complete.
- US2: T009 and T010 exercised separate domain and detail tests; both are complete.
- US3: T013, T014 and T015 exercised separate detail, lookup and Discovery tests; all are complete.
- US4: T019 and T020 exercised separate domain and detail tests; both are complete.
- US5: T030's test files and benchmark changes form one coordinated unit; implement T031 and
  T032 only after its fail-first tests and their shared prerequisites. Independent US6 or US9
  tests may proceed separately if they do not edit the same files.
- US6: T033, T034 and T035 can run in parallel on their separate test files; T077 is complete.
- US7: T039 and T040 use separate test files, subject to the shared-file coordination with
  T030 and T053 above.
- US8: T055 and T058 use separate test files; coordinate T055 with T030, T040, T061 and T068,
  and T058 with T030, when those tasks touch the same test files.
- US9: T063 and T064 use separate repository and operator test files; both precede their
  respective implementation. Coordinate T068 with other Discovery AppTest edits.
