---
description: "Task list for chart separation, consolidation windows, and the pillar scorecard"
---

# Tasks: Stock Detail Chart and Scorecard Separation

**Input**: Design documents from `/specs/017-stock-detail-analysis/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The constitution requires a failing test before each behavior change, and plan.md requires the existing pytest unit and AppTest suites.

**Organization**: T001–T012 are the 2026-11-16 chart and scorecard separation. T013–T016 are the 2026-11-17 path-isolation slice. T017–T022 are the industry ticker-box slice. T023–T029 replace the shared consolidation detector. T030–T033 add the detail-only pillar card. T034–T035 record validation without closing the browser gate. Listing history, peer-score formulas, company-evidence loading, candle coloring, and Discovery chrome are already implemented and must not be reopened.

**Visual review**: The chart still covers about 10% of the peer scorecard. That coverage fails.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Different files and no dependency on an incomplete task
- **[Story]**: User-story phase only
- Every task includes an exact file path

## Path Conventions

- Application UI: `src/market_leadership/ui/`
- Application loading: `src/market_leadership/application/`
- Domain: `packages/market-data/src/market_data/domain/`
- Tests: `tests/unit/domain/`, `tests/unit/ui/`, `tests/app/`
- Contract and validation: `specs/017-stock-detail-analysis/contracts/stock-detail-ui.md`, `specs/017-stock-detail-analysis/contracts/consolidation-windows.md`, `specs/017-stock-detail-analysis/contracts/industry-ticker-box.md`, `specs/017-stock-detail-analysis/quickstart.md`

## Constraints to preserve

- Chart periods remain exactly `1m`, `3m`, `6m`, `12m`, `18m`, and `24m`. The initial selection remains `6m`.
- Do not infer open, high, or low from close. Stock-detail volume direction remains only `Up` or `Down`. `build_sector_chart` keeps volume domain `["Buy", "Sell", "Neutral"]`.
- Data-model placement, quoted verbatim: "They may sit side by side only when they share no pixels and keep at least a 16px gap. Otherwise the scorecard stacks fully under the chart. About 10% coverage of the scorecard violates that placement."
- Do not add a dependency to `pyproject.toml` or `uv.lock`. Do not set a fixed pixel chart width.
- T012 is human-only. Automated tests do not close the 1440px or 390px browser check.
- Industry ticker-box rule, quoted verbatim: "Visible box: text after the final ` / `, with one trailing ` [node_id]` omitted." "No slash: the whole title with that same trailing suffix omitted." "Blank result: if omission would leave the box empty and the title is non-blank, show the title with the node-id brackets removed. Do not substitute a parent section."
- Consolidation window fields, quoted verbatim: "`length` | One of `1w`, `1m`, `3m`, `6m`, `1y`, `1.5y`." "`state` | `qualifies`, `does_not_qualify`, or `insufficient`." "A window qualifies only when both percents are at or below that window's industry median." "The shared screening flag is true only when the longest window whose state is not `insufficient` has state `qualifies`."
- Pillar scale, quoted verbatim: "These ends score 1 and 10: gross margin 0% and 70%; operating margin 0% and 30%; net margin 0% and 20%; return on equity or invested capital 0% and 30%; revenue growth and EPS growth −10% and 35%; free-cash-flow margin −10% and 25%; current ratio 0.6 and 2.5; FCF yield 0% and 8%; dividend yield 0% and 6%." "debt-to-equity 2.0 scores 1 and 0.2 scores 10; P/E 55 scores 1 and 8 scores 10; P/S 10 scores 1 and 1 scores 10; EV/EBITDA 30 scores 1 and 8 scores 10; payout ratio 90% scores 1 and 25% scores 10."
- Do not edit `specs/017-stock-detail-analysis/checklists/stock-detail.md`, including CHK022 and CHK023.

---

## Phase 1: Setup

**Purpose**: Limit the change to the chart and scorecard layout

- [X] T001 Confirm branch `017-stock-detail-analysis` and do not add a dependency to `pyproject.toml` or `uv.lock`. Limit edits to `src/market_leadership/ui/sector_chart.py`, `src/market_leadership/ui/components/stock_detail.py`, `tests/unit/ui/test_sector_chart.py`, `tests/app/test_stock_detail.py`, `specs/017-stock-detail-analysis/contracts/stock-detail-ui.md`, and `specs/017-stock-detail-analysis/quickstart.md`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Keep axis labels and legends inside the stock-detail chart width so later layout work is not undone by Vega padding

**⚠️ CRITICAL**: Scorecard layout work must not start until T003 is complete

### Tests

- [X] T002 Add a failing test in `tests/unit/ui/test_sector_chart.py`: `build_stock_price_chart` keeps `width` `"container"` and heights 190 and 70 on the price and volume panes, and its spec contains autosize whose `contains` value is `"padding"`. Accept that autosize on the top-level vconcat or on both panes. Assert no pane `width` is a number. Keep the moving-average and volume legends at `orient` `bottom` and `direction` `horizontal`. A close-only frame still has a line mark, no bar mark, and no synthesized `open`. `build_sector_chart` still uses volume domain `["Buy", "Sell", "Neutral"]` and does not gain this autosize change.

### Implementation

- [X] T003 Make `tests/unit/ui/test_sector_chart.py` pass by setting autosize that contains padding on the stock-detail chart returned by `build_stock_price_chart` in `src/market_leadership/ui/sector_chart.py`. If `alt.vconcat` rejects top-level autosize, set the same autosize on each pane and assert that shape in T002. Do not set a fixed pixel width. Do not change `build_sector_chart`. Do not synthesize open, high, or low.

**Checkpoint**: Stock-detail chart padding is inside the container width, and sector tape charts are unchanged

---

## Phase 3: User Story 1 - Read Price, Trend, and Volume Together (Priority: P1) 🎯 MVP

**Goal**: The price chart and peer scorecard share no pixels. Side by side, they keep at least a 16px gap. If that separation cannot be kept, the scorecard stacks fully under the chart.

**Independent Test**: Open one verified stock detail with a chart and peer scorecard. The injected row style reserves at least a 16px gap, the chart host cannot grow past its column, and at `max-width: 640px` the scorecard is in the second grid row. "Peer scorecard" and "Price and volume" remain readable.

### Tests for User Story 1

- [X] T004 [US1] Add a failing test in `tests/app/test_stock_detail.py` that renders stock detail with an available chart and scorecard. Assert the injected chart/score row style sets `gap: 16px` on the row horizontal block outside the `max-width: 640px` media query, keeps the chart host at `max-width: 100%` and `min-width: 0`, and bounds the Vega embed to the host. Assert that same style still stacks the row to one column at `max-width: 640px`, with the chart column in grid row 1 and the scorecard column in grid row 2. Assert "Peer scorecard" and "Price and volume" are present. Do not assert pixel coordinates.

### Implementation for User Story 1

- [X] T005 [US1] In `src/market_leadership/ui/components/stock_detail.py`, update `_chart_layout_style` so the chart/score row horizontal block has `gap: 16px` at every width, the chart column and chart host stay at `min-width: 0` and `max-width: 100%`, and the host Vega embed cannot exceed the host. Keep the existing `max-width: 640px` stack, with the scorecard in grid row 2. Keep `width="stretch"` on `st.altair_chart`. Do not change `chart_range` session keys or the allowed periods `1m`, `3m`, `6m`, `12m`, `18m`, and `24m`.

**Checkpoint**: User Story 1 reserves the scorecard gap and stacks instead of covering the scorecard

---

## Phase 4: User Story 3 - Understand Company Size and Financial History (Priority: P1)

**Goal**: Company-size and quarterly text stay outside the chart host after the gap change and are not covered by the chart.

**Independent Test**: Open detail with a profile and at least one quarterly row. "Company size" and "Quarterly fundamentals — latest eight periods" render after "Peer scorecard" and are not inside the chart host. A chart-failure caption does not remove those headings.

### Tests for User Story 3

- [X] T006 [US3] Extend `test_financial_text_stays_outside_the_chart_host` in `tests/app/test_stock_detail.py` so "Company size" and "Quarterly fundamentals — latest eight periods" still appear after "Peer scorecard", neither string is nested in the chart host, and the 16px chart/score gap style does not move either heading into that host. A chart failure caption must not remove those financial headings.

### Implementation for User Story 3

- [X] T007 [US3] In `src/market_leadership/ui/components/stock_detail.py`, keep `_render_financial_evidence` and the market-capitalization lines after the chart/score row and outside the chart host. Do not move financial captions into `build_stock_price_chart`. Do not change feature 002 formulas or the observation fields already rendered for period, unit, source, and dated snapshots.

**Checkpoint**: Financial text remains below the chart and outside the chart host

---

## Phase 5: User Story 2 - Identify a Consolidation Interval (Priority: P2)

**Goal**: Consolidation status stays in normal page flow above the chart and is not covered by the chart or repeated as Altair text.

**Independent Test**: Open detail with a qualifying interval, with no interval, and with insufficient evidence. "Consolidation detection" and the matching warning or info text render before the chart host and outside it. The chart still has no text mark containing "Consolidation", "forecast", or "breakout".

### Tests for User Story 2

- [X] T008 [US2] Extend `test_consolidation_text_stays_above_and_outside_the_chart_host` in `tests/app/test_stock_detail.py` so "Consolidation detection" still renders before the chart host, and the insufficient-evidence warning and the no-interval info text stay outside that host after the 16px gap style is injected.
- [X] T009 [P] [US2] Extend `test_stock_price_chart_does_not_label_consolidation_on_the_price_pane` in `tests/unit/ui/test_sector_chart.py` so a consolidation interval still produces rect and rule marks and no text mark whose text contains "Consolidation", "forecast", or "breakout" after autosize contains padding.

### Implementation for User Story 2

- [X] T010 [US2] In `src/market_leadership/ui/components/stock_detail.py`, keep `_render_consolidation_evidence` before `st.altair_chart` and outside the chart host. In `src/market_leadership/ui/sector_chart.py`, do not add text marks for consolidation status. Continue to show at most the latest interval by default. Do not describe an interval as a forecast or breakout.

**Checkpoint**: Consolidation text and the chart annotation do not occupy the same visual slot

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Record the automated result and leave the painted-pixel check for a person

- [X] T011 Run `uv run pytest -q tests/unit/ui/test_sector_chart.py tests/app/test_stock_detail.py` and `uv run ruff check src/market_leadership/ui/sector_chart.py src/market_leadership/ui/components/stock_detail.py tests/unit/ui/test_sector_chart.py tests/app/test_stock_detail.py`, then record the results in `specs/017-stock-detail-analysis/quickstart.md`. If Altair required pane-level autosize, state that location in `specs/017-stock-detail-analysis/contracts/stock-detail-ui.md` without weakening the 16px gap. Do not claim the overlap is visually fixed unless those commands pass, and do not claim the browser check passed.
- [ ] T012 Human only: at 1440px and 390px, confirm the price chart and peer scorecard share no pixels. If they are side by side, confirm at least a 16px gap. Confirm the chart does not cover about 10% of the scorecard, "Price and volume", "Chart period", the period caption, "Consolidation detection", "Company size", or quarterly period text, and that the page does not scroll horizontally. Record the result in `specs/017-stock-detail-analysis/quickstart.md`. An agent must not mark this complete from unit tests.

---

## Phase 7: Path Isolation (User Stories 1 and 3)

**Goal**: A chart, score, profile, or quarterly failure stays explicit and does not hide a valid result from any of the other three.

**Independent Test**: Render one verified listing four times, failing one path each time. The failed path's status is visible, and the other three valid results remain visible. A missing value is not shown as zero.

Data-model constraint, quoted verbatim: "Chart, score, profile, and quarterly results have independent status. A failure in any one stays explicit and does not hide a valid result from any of the other three."

### Tests

- [X] T013 [US1] Add a failing parametrized test in `tests/app/test_stock_detail.py` that renders `render_stock_detail` once for each failed path. Chart failure uses an empty history and must show `Price: Unavailable` while the score metric `75.0`, `Market capitalization:`, and `Revenue:` remain. Score failure uses `score_state` `error` and reason `Score request failed.` while a Vega chart, `Market capitalization:`, and `Revenue:` remain. Profile failure shows `Company profile evidence is unavailable` while the chart, score metric `75.0`, and `Revenue:` remain. Quarterly failure shows `Quarterly history could not be loaded` while the chart, score metric `75.0`, and `Market capitalization:` remain, and `Revenue: 0` is absent. Assert `not app.exception` in every case.

### Implementation

- [X] T014 [US1] Make T013 pass from `src/market_leadership/ui/components/stock_detail.py` only if a failed path hides another valid result. Keep each section's status independent. Do not change feature 002 formulas, loaders, candle coloring, or the 16px gap style. If T013 already passes, do not change behavior.
- [X] T015 [US3] In `src/market_leadership/ui/workflows/discovery_page.py` and `src/market_leadership/ui/workflows/stock_lookup.py`, keep an `OSError`, `RuntimeError`, or `ValueError` from chart history, scoring, or company evidence as an explicit status that still reaches `render_stock_detail`. Do not add a provider or score formula. Change a caller only if its exception currently skips one of the other three results.

### Validation

- [X] T016 Run `uv run pytest -q tests/app/test_stock_detail.py -k "failures_stay_visible or chart_failure_does_not_hide or score_failure_does_not_hide or profile_failure_does_not_hide or quarterly_failure_does_not_hide"` and `uv run ruff check src/market_leadership/ui/components/stock_detail.py src/market_leadership/ui/workflows/discovery_page.py src/market_leadership/ui/workflows/stock_lookup.py tests/app/test_stock_detail.py`, then record the result in `specs/017-stock-detail-analysis/quickstart.md`. Do not mark T012 complete from this run.

---

## Phase 8: Industry Ticker Box (User Story 1)

**Goal**: A Discovery industry ticker box shows only the last title section and omits the trailing node id. Help text and breadcrumbs keep the full path.

**Independent Test**: For `Technology / Semiconductors / Semiconductor Equipment [semi]`, the display transform returns `Semiconductor Equipment`. In the reviewed catalog, the `test-cloud` industry button shows the leaf without `[test-cloud]`, while its help and the breadcrumb still show `test-sector / test-cloud [test-cloud]`. The sector button is unchanged.

Data-model constraint, quoted verbatim: "Visible box: text after the final ` / `, with one trailing ` [node_id]` omitted." "No slash: the whole title with that same trailing suffix omitted." "Blank result: if omission would leave the box empty and the title is non-blank, show the title with the node-id brackets removed. Do not substitute a parent section."

### Setup

- [X] T017 [US1] Confirm branch `017-stock-detail-analysis` and do not add a dependency to `pyproject.toml` or `uv.lock`. Limit this slice to `src/market_leadership/ui/catalog_labels.py`, `src/market_leadership/ui/components/progressive_tape.py`, `tests/unit/ui/test_catalog_labels.py`, `tests/app/test_discovery.py`, `tests/app/test_sector_stock_explorer.py`, and `specs/017-stock-detail-analysis/quickstart.md`. Do not edit `src/market_leadership/ui/workflows/discovery_page.py` or `src/market_leadership/ui/components/stock_detail.py`.

### Tests for User Story 1

- [X] T018 [P] [US1] Add a failing test in `tests/unit/ui/test_catalog_labels.py` for `industry_ticker_box_label`. Assert `Technology / Semiconductors / Semiconductor Equipment [semi]` returns `Semiconductor Equipment`. Assert `Semiconductors [semiconductors]` returns `Semiconductors`. Assert `[semi]` returns `semi`. Assert a trailing ` [node_id]` is the only bracketed suffix removed, so `Technology / Equipment [legacy] tools [semi]` returns `Equipment [legacy] tools`. Assert `industry_path_label` still returns the full path and node id. Do not substitute a parent section.

- [X] T019 [P] [US1] Add a failing Discovery AppTest in `tests/app/test_discovery.py`. After selecting `test-sector`, assert `market_leadership.progressive_discovery.industry_tape_select_test-cloud` has a second line `test\-cloud`, does not contain `test\-sector` or `\[test\-cloud\]`, and its `help` contains `test-sector / test-cloud [test-cloud]`. After clicking it, assert a caption or breadcrumb still shows that full path. Assert `sector_tape_select_test-sector` still contains `test\-sector`. In `tests/app/test_sector_stock_explorer.py`, update `test_reviewed_subindustry_remains_a_gap_row_with_exact_members` so `industry_tape_select_test-specialist` shows the escaped leaf `test\-specialist`, does not contain `\[test\-specialist\]` or the parent section in the button label, and its `help` still contains `test-cloud` and `[test-specialist]`. Keep the existing `Not covered` help assertion.

### Implementation for User Story 1

- [X] T020 [US1] Make T018 pass by adding `industry_ticker_box_label` beside `industry_path_label` in `src/market_leadership/ui/catalog_labels.py`. Take the text after the final ` / `, or the whole title when no ` / ` is present, then omit one trailing ` [node_id]`. If that result is blank and the title is non-blank, return the title with the node-id brackets removed. Do not change the `industry_path_label` return value.

- [X] T021 [US1] Make T019 pass in `src/market_leadership/ui/components/progressive_tape.py` by passing `industry_ticker_box_label(str(value))` to `_entity_button_label` only when `column == "Industry"`. Keep the Industry column value in `help_text`. Do not shorten sector buttons, stored names, peer labels, or the stock-detail `Industry:` line.

**Checkpoint**: Industry ticker boxes show the last section without the node id, and help plus breadcrumbs keep the full path

### Validation

- [X] T022 [US1] Run `uv run pytest -q tests/unit/ui/test_catalog_labels.py tests/app/test_discovery.py tests/app/test_sector_stock_explorer.py -k "industry_ticker or industry_tape or reviewed_subindustry"` and `uv run ruff check src/market_leadership/ui/catalog_labels.py src/market_leadership/ui/components/progressive_tape.py tests/unit/ui/test_catalog_labels.py tests/app/test_discovery.py tests/app/test_sector_stock_explorer.py`, then record the result in `specs/017-stock-detail-analysis/quickstart.md`. Do not mark T012 complete from this run, and do not claim a stored classification was renamed.

---

## Phase 9: User Story 2 - Identify a Consolidation Interval (Priority: P2)

**Goal**: Replace `quiet-sideways-v1` with `industry-range-windows-v1` for screening and the stock-detail chart.

**Independent Test**: Use controlled stock and verified-industry history and verify each of the six window results, including length, dates, bounds, and evidence status, against the one new versioned detector used by both screening and the chart.

### Tests for User Story 2

- [X] T023 [P] [US2] Add failing tests in `tests/unit/domain/test_consolidation.py` for `industry-range-windows-v1` before changing `packages/market-data/src/market_data/domain/consolidation.py`. Assert `length` is one of `1w`, `1m`, `3m`, `6m`, `1y`, `1.5y`; `state` is `qualifies`, `does_not_qualify`, or `insufficient`; and a window qualifies only when both `range_pct` and `drift_pct` are at or below that window's `industry_median_range_pct`. Assert fewer than `MIN_VALID_PEERS` of 5 computable member windows leaves the median absent and the state `insufficient`, with no sector, stock-only, or fixed-percent fallback. Assert the screening flag is true only when the longest window whose state is not `insufficient` has state `qualifies`; a shorter qualifying window does not set it. Replace the retired ADX, BandWidth, volume, and 271-session assertions rather than keeping them as a second passing path. Keep cutoff isolation, no inferred OHLC, and no filled gaps.
- [X] T024 [P] [US2] Add a failing test in `tests/unit/ui/test_sector_chart.py` that `build_stock_price_chart` in `src/market_leadership/ui/sector_chart.py` draws every qualifying window, labeled by length, with overlap allowed and no breakout duration. Do not add `1w` to `STOCK_CHART_PERIODS` in `packages/market-data/src/market_data/domain/stock_chart.py`. Do not restyle `build_sector_chart`, and do not put the words "consolidation", "forecast", or "breakout" on the price pane.
- [X] T025 [P] [US2] Add a failing AppTest in `tests/app/test_stock_detail.py` that text near the chart shows each window's dates, range, drift, industry median, and screening result without hover-only help. A failed 1.5-year window must leave a qualifying shorter window visible, and "none detected" must stay distinct from "insufficient evidence".

### Implementation for User Story 2

- [X] T026 [US2] Make T023 pass by replacing the detector in `packages/market-data/src/market_data/domain/consolidation.py` with `industry-range-windows-v1`. Delete the ADX, BandWidth, and volume calculation rather than keeping it selectable. Windows end at the latest completed session on or before cutoff. The `1w` start is seven calendar days before cutoff; month, 12-month, and 18-month starts use `stock_chart_visible_start` in `packages/market-data/src/market_data/domain/stock_chart.py`. Sessions on the start date are included. Midpoint is `(highest adjusted high + lowest adjusted low) / 2`. The pure function receives medians and does not fetch history.
- [X] T027 [P] [US2] Add `src/market_leadership/application/consolidation_windows.py` to load verified industry-member history through the existing `fetch_daily_history` cache, once per industry node, membership revision, cutoff, and `industry-range-windows-v1`. Request the 1.5-year span, not the retired 271-session warm-up and not 24 months. Include the selected stock when its window is computable. Use `MIN_VALID_PEERS` of 5 from `packages/market-data/src/market_data/domain/peer_scores.py`. Do not fall back to the sector.
- [X] T028 [P] [US2] Make `build_stock_chart_evidence` in `packages/market-data/src/market_data/domain/stock_chart.py` consume the six-window result instead of calling the retired one-stock detector. Stop adding `CONSOLIDATION_HISTORY_WARMUP_SESSIONS` to `stock_chart_lookback_days`, while keeping the 150-session moving-average warm-up. Update the retired warm-up assertion in `tests/unit/domain/test_stock_chart.py` only after T023 has failed for the new rule.
- [X] T029 [US2] Make T024 and T025 pass from `src/market_leadership/ui/sector_chart.py`, `src/market_leadership/ui/components/stock_detail.py`, `src/market_leadership/ui/workflows/discovery_page.py`, and `src/market_leadership/ui/workflows/stock_lookup.py`. Supply the T027 medians before detection. Draw every qualifying window on the stock-detail chart only. Show the shared screening flag in text beside the chart. Do not restyle sector or industry tapes and do not add a chart period.

**Checkpoint**: Controlled history proves all six window results, and screening follows only the longest checked window.

---

## Phase 10: User Story 4 - Read the Peer Score and Fundamental Pillars Together (Priority: P1)

**Goal**: Show a separate 1–10 pillar card beside the unchanged peer Total Score.

**Independent Test**: Open a stock with a valid peer Total Score and partial reported facts. Confirm both cards are visible, the peer score is unchanged, and the pillar card shows only the six named pillars with missing facts excluded.

### Tests for User Story 4

- [X] T030 [P] [US4] Add failing tests in `tests/unit/domain/test_fundamental_pillars.py` for `packages/market-data/src/market_data/domain/fundamental_pillars.py`. Assert the six pillars are Quality, Growth, Cash flow, Stability, Valuation, and Dividends. Assert these ends score 1 and 10: gross margin 0% and 70%; operating margin 0% and 30%; net margin 0% and 20%; return on equity or invested capital 0% and 30%; revenue growth and EPS growth −10% and 35%; free-cash-flow margin −10% and 25%; current ratio 0.6 and 2.5; FCF yield 0% and 8%; dividend yield 0% and 6%. Assert the reversed ends: debt-to-equity 2.0 scores 1 and 0.2 scores 10; P/E 55 scores 1 and 8 scores 10; P/S 10 scores 1 and 1 scores 10; EV/EBITDA 30 scores 1 and 8 scores 10; payout ratio 90% scores 1 and 25% scores 10. Positive free or operating cash flow scores 10, and a non-positive reported value scores 1. A missing fact is excluded and counted in completeness. No pillar available produces an explicit unavailable state and no invented score.
- [X] T031 [US4] Add a failing AppTest in `tests/app/test_stock_detail.py` that the pillar card appears in the score area with the peer Total Score, each displayed score has its explanation and both threshold ends in secondary text rather than `help`, and no market-regime card is rendered. A pillar failure must not hide a valid chart, peer score, profile, or quarterly result, and a quarterly failure must not hide a usable pillar card. The Discovery contained-stock list must not render the card.

### Implementation for User Story 4

- [X] T032 [US4] Make T030 pass by adding the pure scorer in `packages/market-data/src/market_data/domain/fundamental_pillars.py`. Use equal-weight averages of available components and available pillars. Convert ratio facts to percent before comparing with the published percent ends. Compare debt-to-equity as a ratio with 2.0 and 0.2. If FCF yield is already `100 * free cash flow / market cap`, compare that percent-point value with 0 and 8 and do not multiply by 100 again. Use ROE when available, otherwise one invested-capital return, not both. Do not add a dividend fetch; omit dividend yield and payout when the selected source does not already provide them. Do not change `calculate_peer_scores` or `rules_revision` in `packages/market-data/src/market_data/domain/peer_scores.py`.
- [X] T033 [US4] Make T031 pass from `src/market_leadership/ui/components/stock_detail.py`. Render the card in the existing score area, under or beside the peer card, without reducing the 16px chart gap or covering either card. Use secondary text, not Streamlit `help`, and keep that text no larger than the score. Keep the card out of `src/market_leadership/ui/workflows/discovery_page.py` list rows.

**Checkpoint**: Both cards are visible, the peer score is unchanged, and missing facts stay visible in completeness.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T034 [P] Run `uv run pytest -q tests/unit/domain/test_consolidation.py tests/unit/domain/test_stock_chart.py tests/unit/domain/test_fundamental_pillars.py tests/unit/ui/test_sector_chart.py tests/app/test_stock_detail.py` and `uv run ruff check packages/market-data/src/market_data/domain/consolidation.py packages/market-data/src/market_data/domain/stock_chart.py packages/market-data/src/market_data/domain/fundamental_pillars.py src/market_leadership/application/consolidation_windows.py src/market_leadership/ui/sector_chart.py src/market_leadership/ui/components/stock_detail.py`, then record the result in `specs/017-stock-detail-analysis/quickstart.md`. Do not mark T012 complete from this run.
- [X] T035 Confirm `specs/001-market-leadership-screener/contracts/consolidation.md` still identifies `quiet-sideways-v1` as retired and points to `specs/017-stock-detail-analysis/contracts/consolidation-windows.md`. Do not reimplement the retired rule.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Start immediately
- **Foundational (Phase 2)**: Depends on T001. T003 blocks T005
- **User Story 1 (Phase 3)**: Depends on T003. T005 depends on T004
- **User Story 3 (Phase 4)**: Depends on T005 because it shares `src/market_leadership/ui/components/stock_detail.py` and `tests/app/test_stock_detail.py`
- **User Story 2 (Phase 5)**: T009 may run after T003 beside T006 because it edits only `tests/unit/ui/test_sector_chart.py`. T008 depends on T006. T010 depends on T005, T008, and T009
- **Polish (Phase 6)**: Depends on T005, T007, and T010. T012 stays human-owned
- **Path isolation (Phase 7)**: T014 depends on T013. T015 may run after T013 because it edits workflow files, not the chart-gap tests. T016 depends on T014 and T015. Do not edit `src/market_leadership/ui/components/stock_detail.py` from Phase 7 while T005 or T007 is in progress
- **Industry ticker box (Phase 8)**: T018 and T019 depend on T017 and can run together. T020 depends on T018. T021 depends on T019 and T020. T022 depends on T021. Phase 8 does not depend on T012
- **Consolidation windows (Phase 9)**: T023, T024, and T025 can start together after T022. T026 depends on T023. T027 and T028 depend on T026 and can run together. T029 depends on T024, T025, T027, and T028
- **Pillar card (Phase 10)**: T030 can start after T022. T031 depends on T025 because both edit `tests/app/test_stock_detail.py`. T032 depends on T030. T033 depends on T029, T031, and T032 because it edits `src/market_leadership/ui/components/stock_detail.py` after the window text lands
- **Polish (Phase 11)**: T034 and T035 depend on T029 and T033. Neither closes T012

### User Story Dependencies

- **User Story 1 (P1)**: First layout story. No dependency on financial or consolidation copy changes. The industry ticker-box slice is also User Story 1 and does not depend on the chart-gap tasks
- **User Story 3 (P1)**: Uses the chart host and gap from User Story 1. Independently testable by reading company-size and quarterly headings after the scorecard
- **User Story 2 (P2)**: Uses the same chart host. Independently testable by controlled six-window history without changing the peer score
- **User Story 4 (P1)**: Can start its pure scorer after T022. Its detail rendering waits for the User Story 2 chart text because both edit `src/market_leadership/ui/components/stock_detail.py`. Independently testable by partial facts and an unchanged peer Total Score

### Within Each User Story

- Tests must be written and fail before implementation for the new gap and autosize behavior
- Do not edit `src/market_leadership/ui/components/stock_detail.py` from two tasks at once
- Story behavior must stay testable without reopening loaders or score formulas

### Parallel Opportunities

- T009 can run beside T006 after T003 because those tasks edit different test files
- T011 waits until T010 so the quickstart records one completed automated run
- Do not mark T012 complete from T011
- T015 can run beside T013 only until T014 starts, because T014 and the 16px tasks share `src/market_leadership/ui/components/stock_detail.py`
- T018 and T019 can run together after T017 because they edit different test files
- T020 can start after T018 while T019 is still open, because it edits only `src/market_leadership/ui/catalog_labels.py`
- T023, T024, and T025 can run together because they edit three different test files
- T027 can run beside T028 after T026 because one adds an application loader and the other changes chart evidence
- T030 can run beside Phase 9 until T031, because the pillar unit test is a new file
- T033 must wait until T029 finishes editing `src/market_leadership/ui/components/stock_detail.py`

---

## Parallel Example: User Story 1

```text
After T003:
Task T004 failing 16px gap assertions in tests/app/test_stock_detail.py
Then T005 gap and embed bound in src/market_leadership/ui/components/stock_detail.py

After T017:
Task T018 failing industry_ticker_box_label cases in tests/unit/ui/test_catalog_labels.py
Task T019 failing industry button, help, and breadcrumb assertions in tests/app/test_discovery.py and tests/app/test_sector_stock_explorer.py
Then T020 display transform in src/market_leadership/ui/catalog_labels.py
Then T021 industry-only button text in src/market_leadership/ui/components/progressive_tape.py
```

---

## Parallel Example: User Story 2

```text
After T022:
Task T023 failing six-window tests in tests/unit/domain/test_consolidation.py
Task T024 failing multi-window chart assertions in tests/unit/ui/test_sector_chart.py
Task T025 failing screening text assertions in tests/app/test_stock_detail.py
Then T026 detector replacement in packages/market-data/src/market_data/domain/consolidation.py
Then T027 industry median loader and T028 chart evidence together
Then T029 stock-detail windows and screening text
```

---

## Parallel Example: User Story 4

```text
After T022:
Task T030 failing pillar-scale tests in tests/unit/domain/test_fundamental_pillars.py
Then T032 pure scorer in packages/market-data/src/market_data/domain/fundamental_pillars.py

After T025 and T029:
Task T031 failing pillar-card AppTest in tests/app/test_stock_detail.py
Then T033 score-area rendering in src/market_leadership/ui/components/stock_detail.py
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational chart autosize
3. Complete Phase 3: User Story 1 gap and stacking
4. **STOP and VALIDATE**: Run the focused chart and stock-detail tests
5. Leave T012 for a person before calling the overlap fixed
6. Complete Phase 7 before calling the four-way failure rule proven
7. Complete Phase 8 before calling the industry ticker-box rule proven

### Incremental Delivery

1. Setup plus contained chart padding
2. User Story 1 reserves the scorecard gap
3. User Story 3 confirms financial headings stay outside the host
4. User Story 2 confirms consolidation text stays above the host
5. Polish records automated results without closing the browser gate
6. Phase 8 shortens only the visible industry ticker box
7. Phase 9 replaces the shared detector and proves the longest-checked screening flag
8. Phase 10 adds the pillar card without changing the peer Total Score

### Parallel Team Strategy

After T003, one person can extend the consolidation chart test in `tests/unit/ui/test_sector_chart.py` while another writes the financial and layout assertions in `tests/app/test_stock_detail.py`. Do not let both edit `src/market_leadership/ui/components/stock_detail.py`.

---

## Notes

- [P] tasks use different files and do not depend on an incomplete task
- [US1], [US3], and [US2] map to the spec stories in priority order
- Verify T002 and T004 fail before T003 and T005
- Do not weaken an existing candle, period, or tape-chart assertion to make the gap test pass
- T013 must fail before T014 changes rendering. A missing financial value must not be asserted as zero
- T018 and T019 must fail before T020 and T021 change the industry label
- Do not shorten the stored Industry column to make the button test pass
- T023, T024, and T025 must fail before T026 through T029 change detection or rendering
- T030 and T031 must fail before T032 and T033 add the pillar card
- Do not keep `quiet-sideways-v1` selectable to make an old test pass
- Do not change `calculate_peer_scores` or add a dividend fetch to make the pillar test pass
- [US4] maps to the fundamental pillar card. T012 remains human-owned
