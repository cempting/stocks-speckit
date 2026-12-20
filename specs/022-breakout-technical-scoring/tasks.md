---
description: "Reconciled implementation tasks for stock and industry scoring"
---

# Tasks: Stock and Industry Breakout Scoring

**Input**: [spec](spec.md), [plan](plan.md), [research](research.md),
[data model](data-model.md), [assessment contract](contracts/technical-assessment.md),
[UI contract](contracts/detail-ui.md) and [quickstart](quickstart.md).

**Revision**: User decisions on 2026-12-13 replace the proposed heartbeat with existing
industry-relative windows and historical peer medians. Original unchecked T003–T040 are
superseded, not completed. New task IDs start at T041. T001 and T002 were completed before
the conflict was discovered; their fixture remains useful. Tests precede implementation.
Checklist files remain reviewer-owned and must not be changed by implementation.

## Phase 1: Setup

- [X] T001 Verify Python 3.12 and existing `uv`/test tooling from `pyproject.toml`; record the exact available commands and any baseline blockers in `specs/022-breakout-technical-scoring/quickstart.md`.
- [X] T002 Create deterministic exchange-session OHLCV fixture builders with configurable trends, intervals, gaps, split/comparability metadata, as-of dates and fresh/stale context in `tests/support/technical_assessment_fixtures.py`.
- [X] T041 Reconcile and validate the revised specification, design artifacts and affected current contracts in `specs/022-breakout-technical-scoring/`; explicitly preserve feature 017 screening and flag the earlier quality checklist as predating the revision.

## Phase 2: Shared Foundation

**Independent test**: For controlled daily bars and verified peer medians at historical
cutoffs, check component points, first crossings, session boundaries, absent versus
insufficient evidence, tie-breaking and no future leakage.

### Tests first

- [X] T042 [P] Add controlled scoring tests in `tests/contract/test_technical_assessment.py` for 50/25/25, first crossing, strict resistance and SMA boundaries, five-session recency and breakout windows, exact 2x volume, latest equal maximum, slope, total states, tie ordering and no future leakage.
- [X] T043 [P] Add historical median tests in `tests/integration/test_historical_consolidation.py` for all six existing windows, all valid exact-industry members, five-member minimum, effective membership/listing dates, changing cohorts, longest-checkable-window rule, failure and no future leakage.
- [X] T044 Run `tests/contract/test_technical_assessment.py` and `tests/integration/test_historical_consolidation.py` and record expected missing-feature failures in `specs/022-breakout-technical-scoring/quickstart.md` before implementing.

### Implementation

- [ ] T045 Implement typed context, per-cutoff window evidence, component/result states and pure 50/25/25 scoring in `packages/market-data/src/market_data/domain/technical_assessment.py`; use existing `detect_consolidation`, validate cutoff/identity, distinguish insufficient from zero, and retain the deterministic duration tie-break.
- [X] T046 Extend `src/market_leadership/application/consolidation_windows.py` for exact selected-industry historical median resolution across all relevant effective members, preserving existing callers and selected-stock inclusion, minimum five, historical cutoff semantics and explicit failures.
- [ ] T047 Implement authorized selected-entity and peer-history orchestration in `src/market_leadership/application/technical_assessment.py`; bound requests to the earliest needed 1.5-year window and latest completed session, retain provenance and adjustment evidence, and never fetch unrelated industries.
- [ ] T048 Extend `src/market_leadership/ui/cache.py` for one-hour successful exact-context request reuse and deterministic assessment caching with identity, dates, source, ruleset, catalog/authority/membership revisions and data identity; targeted refresh cannot promote old data or cache failure as success.
- [ ] T049 Create a reusable non-hover assessment panel in `src/market_leadership/ui/components/technical_assessment.py` showing score/components, windows, dates, selected industry, peer coverage, source, status, evidence, limitations and historical-not-predictive notice.
- [ ] T050 Run foundation and existing consolidation/chart regression tests in `tests/contract/test_technical_assessment.py`, `tests/integration/test_historical_consolidation.py`, `tests/unit/domain/test_consolidation.py`, and `tests/unit/domain/test_stock_chart.py`; record results in `specs/022-breakout-technical-scoring/quickstart.md`.

## Phase 3: User Story 1 — Stock Assessment (P1)

**Independent test**: Assess controlled stock histories through Discovery and Find a stock,
including multiple/absent memberships, stale data and change of chart range.

- [ ] T051 [P] [US1] Add stock assessment integration tests in `tests/integration/test_stock_technical_assessment.py` for verified membership choices, peer coverage, bounded acquisition, authorization, provenance, stale/failure states, cache keys and refresh.
- [ ] T052 [P] [US1] Add stock detail tests in `tests/app/test_stock_technical_assessment.py` for Discovery and Find a stock, multiple/absent memberships, preserved chart/company evidence and unavailable Total Score.
- [ ] T053 [US1] Run `tests/integration/test_stock_technical_assessment.py` and `tests/app/test_stock_technical_assessment.py` before stock UI integration; record expected failures in `specs/022-breakout-technical-scoring/quickstart.md`.
- [ ] T054 [US1] Wire verified stock assessment and session-local industry selection into `src/market_leadership/ui/workflows/discovery_page.py`, `src/market_leadership/ui/workflows/stock_lookup.py` and `src/market_leadership/ui/components/stock_detail.py`; preserve chart-range independence and existing navigation.
- [ ] T055 [US1] Run the new stock suites and `tests/app/test_stock_detail.py`, `tests/app/test_stock_lookup.py`, and `tests/integration/test_stock_evidence.py`; record results in `specs/022-breakout-technical-scoring/quickstart.md`.

## Phase 4: User Story 2 — Industry Assessment (P1)

**Independent test**: Assess an approved ETF against exact member medians and verify explicit
unavailable states for missing mappings, inadequate peers and unsupported baskets.

- [ ] T056 [P] [US2] Add exact-representation tests in `tests/integration/test_industry_technical_assessment.py` for approved ETF, historical member medians, invalid/out-of-date mappings, unapproved overrides, unsupported baskets and missing peers.
- [ ] T057 [P] [US2] Add industry detail tests in `tests/app/test_industry_technical_assessment.py` for scores, empty memberships, distinct errors, exact representation and retained navigation.
- [ ] T058 [US2] Run `tests/integration/test_industry_technical_assessment.py` and `tests/app/test_industry_technical_assessment.py` before industry integration; record expected failures in `specs/022-breakout-technical-scoring/quickstart.md`.
- [ ] T059 [US2] Wire approved industry representation scoring and the shared panel into `src/market_leadership/ui/workflows/discovery_page.py` before the empty-membership return; preserve existing user override behavior elsewhere without using it for scoring.
- [ ] T060 [US2] Run the new industry suites plus `tests/integration/test_industry_representations.py` and `tests/app/test_sector_stock_explorer.py`; record results in `specs/022-breakout-technical-scoring/quickstart.md`.

## Phase 5: User Story 3 — Explain and Compare (P2)

**Independent test**: Compare identical controlled stock/representation inputs, inspect
window and peer evidence and exercise the panel on desktop and phone without hover.

- [ ] T061 [P] [US3] Add parity and tie-break tests in `tests/unit/domain/test_technical_assessment_comparison.py` for matching stock/industry evidence, longer observed window and stable identity ties.
- [ ] T062 [P] [US3] Add shared-panel tests in `tests/app/test_technical_assessment_panel.py` for historical window, peers, breakout, averages, volume, component states and non-predictive disclosures.
- [ ] T063 [US3] Run `tests/unit/domain/test_technical_assessment_comparison.py` and `tests/app/test_technical_assessment_panel.py`; implement missing comparison and responsive evidence in `packages/market-data/src/market_data/domain/technical_assessment.py` and `src/market_leadership/ui/components/technical_assessment.py`, then record results in `specs/022-breakout-technical-scoring/quickstart.md`.

## Final Phase: Validation

- [ ] T064 Update `README.md` and `specs/022-breakout-technical-scoring/quickstart.md` with the actual scoring, historical industry-median and membership-choice workflows and limitations.
- [ ] T065 Run targeted and existing regression tests, Ruff, Pyright and the non-live suite when practical; record exact commands and failures in `specs/022-breakout-technical-scoring/quickstart.md`.
- [ ] T066 Validate affected stock and industry views in a real browser at 1440px and 390px, including touch, selection, stale data and empty membership; record actual results in `specs/022-breakout-technical-scoring/quickstart.md`.
- [ ] T067 Conduct and record the 90%-within-two-minutes comprehension check with real participants in `specs/022-breakout-technical-scoring/quickstart.md`; leave incomplete if participants are unavailable.
- [ ] T068 Review permitted provider display and derived-data rights before publication or hosting and record the evidence or blocker in `specs/022-breakout-technical-scoring/quickstart.md`.

## Dependencies and Parallel Opportunities

T041 precedes T042–T044; T042 and T043 are parallel-safe. T044 precedes T045–T049;
T045 and T046 precede orchestration T047; T047 precedes caching T048; T050 validates
the foundation. Each story requires the foundation. The paired test tasks T051/T052,
T056/T057 and T061/T062 are independently parallel-safe. Story integration edits to
`discovery_page.py` must be serialized. Final validation follows all stories. A stock-only
MVP is foundation plus US1; US2 and US3 remain required for the complete feature.

## Phase 6: Convergence

- [ ] T069 Wire stock technical assessments into Discovery and Find a stock using the selected verified industry, sole membership or an explicit session-local choice, and show unavailable reasons without disturbing existing chart, company evidence, navigation or table Total Score per US1/AC1–3 and FR-002, FR-014 (missing).
- [ ] T070 Wire assessments for the exact approved effective industry representation into the selected-industry detail, including explicit unavailable states for missing mappings, insufficient peers and unsupported baskets, without substituting other instruments per US2/AC1–2 and FR-011 (missing).
- [X] T071 Validate each peer's full required historical window, completed-session freshness and price evidence before including it in historical medians; add cases where five truncated or stale histories must not produce a valid 1.5-year median, preserving the existing screening rule per FR-003, FR-004 and SC-002 (partial).
- [ ] T072 Require trustworthy, correctly ordered results for all six detector windows at each cutoff and verify longest-checkable-window qualification and evidence provenance before awarding breakout points; cover incomplete, mismatched and malformed results per FR-003, FR-005 and FR-009 (partial).
- [ ] T073 Implement bounded, authorized selected-entity and exact-industry historical peer acquisition with effective membership and listing checks, adjustment and provenance validation, and revalidation after loading; batch and reuse requests without fetching unrelated industries per FR-001, FR-004, FR-011, FR-014 and plan: historical acquisition (missing).
- [ ] T074 Add one-hour successful-request reuse and deterministic assessment caching with identity, dates, source, ruleset, catalog, authority, membership and data revisions; target refresh and prevent failed, stale or mismatched evidence from appearing current per FR-009 and plan: caching (missing).
- [ ] T075 Implement the shared responsive, non-hover technical assessment panel with identity, freshness, peer coverage, interval and duration, breakout and moving averages, volume ratio, component contributions, explicit limitations and non-predictive disclosure per US3/AC1, FR-010 and FR-013 (missing).
- [ ] T076 Add and run stock and industry integration, assessment-panel, parity, tie-break and failure-path tests for historical membership, authorization, representation changes, cache refresh, independent evidence and unavailable totals per US1/AC3, US2/AC2, US3/AC2, SC-002 and SC-003 (missing).
- [ ] T077 Validate both stock entry paths and selected-industry assessments at 1440px and 390px in a real browser, including touch, missing evidence, navigation and no page-wide clipping; record results and unresolved gaps per US3/AC3, SC-005 and Constitution: UI quality gates (missing).
- [ ] T078 Document the implemented scoring and limitations, record the representative comprehension check and review provider display and derived-data rights before publication or hosting; leave unavailable release evidence explicitly open per plan: release gates and tasks T064, T067, T068 (missing).

## Phase 7: Convergence

- [ ] T079 Wire verified stock technical assessments into Discovery and Find a stock, including sole or selected industry membership and explicit unavailable states, while preserving navigation, company evidence, charts and the unavailable table Total Score per US1/AC1–3, FR-002 and FR-014 (missing).
- [ ] T080 Wire the exact approved effective industry representation's technical assessment into the selected-industry view, including explicit missing-representation, unsupported-basket and insufficient-peer states per US2/AC1–2 and FR-011 (missing).
- [ ] T081 Bind each historical detector result to verified exact-industry peer evidence and validate the measured range, peer median and qualification before awarding breakout points; reject absent, malformed or mismatched evidence per FR-003, FR-005, FR-009 and task T072 (partial).
- [X] T082 Report actionable per-window peer coverage limitations for truncated, stale, gapped and invalid histories, including nonempty histories excluded from a median, and test that insufficient coverage identifies its cause per FR-010, SC-002 and task T071 (partial).
- [ ] T083 Implement bounded authorized selected-entity and exact-industry historical peer acquisition, effective membership and listing checks, provenance and adjustment validation, post-load revalidation and batched reuse without unrelated industry fetches per FR-001, FR-004, FR-011, FR-014 and plan: historical acquisition (missing).
- [ ] T084 Implement successful-request reuse and assessment caching with identity, dates, source, ruleset, catalog, authority, membership and data revisions; target refresh and prevent stale or failed evidence from appearing current per FR-009 and plan: caching (missing).
- [ ] T085 Implement the shared responsive non-hover assessment panel with identity, freshness, peer coverage, interval, duration, breakout, averages, volume, component points, limitations and non-predictive disclosure per US3/AC1, FR-010 and FR-013 (missing).
- [ ] T086 Add and run stock, industry, parity, panel and failure-path tests covering historical membership, authorization, representation changes, cache refresh, independent evidence and unavailable totals per US1/AC3, US2/AC2, US3/AC2, SC-002 and SC-003 (missing).
- [ ] T087 Validate both stock entry paths and selected-industry assessments at 1440px and 390px in a real browser, including touch, missing evidence and navigation; record results and unresolved gaps per US3/AC3, SC-005 and Constitution: UI quality gates (missing).
- [ ] T088 Document the implemented scoring and limitations, record representative comprehension results and review provider display and derived-data rights before publication or hosting; leave unavailable release evidence explicitly open per plan: release gates and tasks T064, T067, T068 (missing).

## Phase 8: Convergence

- [ ] T089 Integrate verified stock assessments and selected or explicitly chosen industry membership into both stock detail workflows, preserving existing navigation, chart, company evidence and unavailable table score per US1/AC1–3 and FR-002, FR-014 (missing).
- [ ] T090 Integrate assessment of the exact approved effective industry representation, with explicit missing, insufficient and unsupported states and no substitution per US2/AC1–2 and FR-011 (missing).
- [ ] T091 Bind historical detector outputs to independently acquired and verified exact-industry peer evidence before awarding points, rejecting malformed or mismatched provenance per FR-003, FR-005 and FR-009 (partial).
- [ ] T092 Complete authorized bounded selected and peer history acquisition with effective listing and membership checks, source and adjustment provenance and post-load revalidation per FR-001, FR-004, FR-014 and plan: historical acquisition (partial).
- [ ] T093 Add one-hour exact-context request reuse and deterministic assessment caching with identity, freshness, revisions and targeted refresh fencing per FR-009 and plan: caching (missing).
- [ ] T094 Implement the shared responsive non-hover evidence panel with identity, dates, coverage, windows, signals, points and explicit limitations per FR-010 and FR-013 (missing).
- [ ] T095 Complete and run stock, industry, parity, cache, authorization and failure-path integration and panel tests per SC-002 and SC-003 (partial).
- [ ] T096 Validate affected stock and industry assessment workflows in a real browser at 1440px and 390px, including touch and error states per SC-005 and Constitution: UI quality gates (missing).
- [ ] T097 Document the actual scoring workflow and record real-participant comprehension results and provider-rights review, leaving unavailable evidence open per SC-004 and plan: release gates (partial).
