# Validation Guide: Stock Detail Analysis

**Status**: Earlier automated checkpoints cover the previous detail implementation. They do not
prove the clarified shared listing-history path, one contained-list cohort, detail reuse, or
automatic profile and quarterly loading. Those behaviors are the required validation target.
Browser acceptance, provider-rights review, and the 10-participant usability protocol remain
release gates. This guide does not authorize live tests or public data publication.

See the [implementation plan](plan.md), [data model](data-model.md), and
[stock-detail UI contract](contracts/stock-detail-ui.md).

## Prerequisites

- Run from the repository root with Python 3.12 and the existing `uv` environment.
- If the environment is unavailable, restore the checked-in dependency set with
  `uv sync --all-packages`; do not add dependencies for this feature.
- Preserve the selected catalog, active source configuration, local caches, and unrelated work.
- Use injected, deterministic histories and quarterly bundles for automated tests. Do not mark
  external-provider tests as part of the default offline suite.
- Detail-open history, peer score, company profile, and latest quarterly history load or reuse
  automatically for a verified listing. Chart history does not require an issuer binding. Range
  expansion reuses or extends cached coverage, and targeted refresh remains explicit. Never use a
  synthetic catalog to request live company or market data.
- Provider display and derived-use permissions must be reviewed before any public deployment.

## Focused Automated Checks

The following selectors cover chart history, the feature-001 detector contract, stock-detail
annotation behavior, and quarterly fundamentals.

```bash
uv run pytest -m "not live" -q \
  tests/unit/domain/test_stock_chart.py \
  tests/unit/domain/test_consolidation.py \
  tests/unit/test_fundamentals.py \
  tests/integration/test_yfinance_fundamentals.py \
  tests/app/test_stock_detail.py
```

### US1 Implementation Checkpoint — 2026-11-12

- `uv run pytest -q tests/unit/domain/test_stock_chart.py tests/unit/infrastructure/test_market_data_providers.py tests/unit/infrastructure/test_market_data_cache.py tests/unit/ui/test_sector_chart.py tests/app/test_stock_detail.py tests/app/test_stock_lookup.py tests/integration/test_stock_evidence.py`
  — **86 passed**.
- Focused `uv run ruff check` over the changed chart/history modules and selectors — **passed**.
- Coverage includes all six month ranges, pre-range 50/150-session averages, cutoff and gap
  handling, selected-provider/date-window cache identity, explicit range-based history loading,
  period-state reset for a changed listing, and detail rendering beyond the 260-row thumbnail cap.
- No pre-existing failures occurred in these selectors. The run emitted 12 dependency
  deprecation warnings from `exchange_calendars` concerning NumPy's generic timedelta unit.
- The yfinance adapter already applies its explicit `start`/`end` request bounds and adjusted
  daily close mapping; the change now supplies a range-specific verified request window through
  that existing adapter and cache boundary.

### US3 Implementation Checkpoint — 2026-11-12

- Added history-only net margin, current ratio, and debt-to-equity alongside the established
  feature-002 history formulas. Derived observations retain their input observation IDs and
  explicit insufficient states; the eight-metric peer scorecard is unchanged.
- Added explicit quarterly yfinance mappings for cash and equivalents, total debt, shareholders'
  equity, and ordinary shares. Missing rows remain absent. Current market capitalization is
  attached only with its current observation date and currency.
- The detail view shows the latest eight quarters, source/observation context, reported versus
  derived origin, and missing/zero/negative/insufficient values without backdating current
  market capitalization.
- `uv run pytest -q tests/unit/test_fundamentals.py tests/integration/test_yfinance_fundamentals.py tests/integration/test_company_evidence.py tests/app/test_stock_detail.py`
  — **74 passed**.
- Focused `uv run ruff check` over the changed fundamentals, company-evidence, adapter, UI, and
  test files — **passed**. `uv run pyright` — **0 errors, 0 warnings, 0 informations**.
- Existing tests emitted four NumPy timedelta deprecation warnings from `exchange_calendars`;
  no feature-specific failures occurred.

### US2 Implementation Checkpoint — 2026-11-12

Superseded for detection on 2026-11-17 by
[consolidation-windows.md](contracts/consolidation-windows.md). The notes below record the retired
implementation, not the current rule.

- Feature 001's `quiet-sideways-v1` detector and reference tests were implemented. The stock-detail
  view consumed its typed result and did not duplicate its detection algorithm.
- Selected history retains provider-verified adjusted OHLC and split evidence. Consolidation
  remains explicitly insufficient when adjusted prices, comparable volume, source provenance,
  or complete history evidence is unavailable; OHLC is never inferred from close.
- History requests include 271 pre-range sessions for the preceding 252 valid 20-session
  BandWidth observations. Cutoff and gap behavior remain covered by the detector and provider
  selectors.
- The detail view defaults to the latest interval, permits inspection of older intervals, and
  displays observed dates, duration, corridor, volume context, cutoff, and truncation status.
  An interval outside the visible range is described without changing the selected chart period.
  Sufficient history with no interval is distinct from insufficient evidence; no forecast language
  is used.
- `uv run pytest -m "not live" -q tests/unit/domain/test_stock_chart.py tests/unit/domain/test_consolidation.py tests/unit/infrastructure/test_market_data_providers.py tests/contract/test_market_data_provider.py tests/contract/test_runtime_market_data_providers.py tests/unit/ui/test_sector_chart.py tests/app/test_stock_detail.py`
  — **110 passed**.
- Focused Ruff and repository-wide `uv run pyright` checks passed; Pyright reported **0 errors,
  0 warnings, 0 informations**. Test output contained 12 dependency deprecation warnings from
  `exchange_calendars` for NumPy's generic timedelta unit.

### Feature 017 Auto-Load Baseline — 2026-11-12

- T001 baseline: `uv run pytest -q tests/app/test_discovery.py tests/app/test_stock_lookup.py tests/app/test_stock_detail.py tests/integration/test_stock_evidence.py` — **48 passed** with 12 `exchange_calendars` NumPy timedelta deprecation warnings; no pre-existing test failures.

### Feature 017 Auto-Load and Peer Fallback — 2026-11-12

- Discovery and Stock Lookup now acquire selected-listing history and peer-score evidence on detail
  open. Ordinary reruns reuse session-local results; a longer selected chart period extends
  history coverage, and an explicit refresh remains available.
- The peer comparison uses the active reviewed hierarchy and listing-bound members. It prefers a
  verified industry cohort, then uses a verified sector cohort only when no verified industry
  cohort exists or industry score evidence is insufficient under the existing five-valid-peer
  metric minimum. Acquisition errors and source/publication-provenance unavailability are kept
  explicit and do not trigger sector fallback.
- Available/insufficient/unavailable/error states are derived from component facts. Comparison
  level, node, selected listing, complete cohort identities, cutoff, rules revision, and evidence
  basis participate in result identity. The existing peer-score formulas and revision remain
  unchanged. Company-profile, quarterly, and company-research loaders are not triggered by the
  automatic peer-score path.
- Focused selectors for `tests/app/test_discovery.py`, `tests/app/test_stock_lookup.py`,
  `tests/app/test_stock_detail.py`, `tests/app/test_score_industry.py`, and
  `tests/integration/test_stock_evidence.py` — **60 passed**.

### Feature 017 Final Automated Validation — 2026-11-12

- The required combined non-live regression selectors for Discovery, Stock Lookup, stock detail,
  peer scoring, stock evidence, chart history, and market-data providers — **84 passed**.
- Consolidation and chart integration selectors
  (`test_stock_chart.py`, `test_consolidation.py`, `test_sector_chart.py`, and
  `test_stock_detail.py`) — **64 passed**. Coverage includes automatic-history detector
  integration, latest/older interval presentation, no-detection versus insufficient evidence,
  cutoff, warm-up, and chart overlay behavior.
- `uv run ruff check` over the changed application, provider, domain, and test files — **passed**.
  Repository-wide `uv run pyright` — **0 errors, 0 warnings, 0 informations**.
- `uv run pytest -m "not live" -q` — **1,130 passed, 1 failed, 1 deselected**. The sole failure is
  the existing `test_app_starts_with_default_catalog_without_live_provider` assertion in
  `tests/unit/test_default_market_catalog.py`: it expects three tabs, while the app also exposes
  the existing `Find a stock` tab. This failure is unrelated to Feature 017.
- The focused run emitted 12 `exchange_calendars` NumPy timedelta deprecation warnings. A direct
  detail-opening test initially attempted real peer acquisition; it now injects a controlled score
  result, and the affected regression selectors pass.

### Clarified integration validation — 2026-11-13

Prior checkpoints above remain historical evidence only. The shared listing history and one-cohort
list wiring were revalidated with these commands:

```bash
uv run pytest -q \
  tests/app/test_discovery.py \
  tests/app/test_stock_lookup.py \
  tests/app/test_stock_detail.py \
  tests/app/test_score_industry.py \
  tests/unit/domain/test_stock_chart.py \
  tests/unit/domain/test_consolidation.py \
  tests/unit/test_load_stock_history.py \
  tests/integration/test_company_evidence.py \
  tests/integration/test_company_evidence_composition.py \
  tests/integration/test_stock_evidence.py
uv run ruff check \
  src/market_leadership/application/load_stock_history.py \
  src/market_leadership/application/score_industry.py \
  src/market_leadership/application/load_company_evidence.py \
  src/market_leadership/ui/workflows/discovery_page.py \
  src/market_leadership/ui/workflows/stock_lookup.py \
  src/market_leadership/ui/components/stock_detail.py \
  src/market_leadership/ui/components/company_evidence.py \
  tests/app/test_discovery.py \
  tests/app/test_stock_lookup.py \
  tests/app/test_stock_detail.py \
  tests/unit/domain/test_stock_chart.py \
  tests/unit/domain/test_consolidation.py
uv run pyright
```

- Focused selectors — **149 passed**, with 12 `exchange_calendars` NumPy timedelta deprecation warnings.
- Focused `uv run ruff check` — **passed**.
- Repository-wide `uv run pyright` — **0 errors, 0 warnings, 0 informations**.
- Discovery contained-list open calculates one cohort and row charts use `load_verified_listing_history`. Opening a listed stock reuses that score and covered history. Find a stock uses the same listing loader for the selected listing only.
- T020–T022 remain human release gates and were not executed.

### Implement revalidation — 2026-11-15

Agent-owned tasks T001–T019 and T023–T033 were already implemented. Revalidation after converting
stock-detail Altair marks to `MarkDef` (so `pyright` no longer reports partially unknown
`mark_*` members):

```bash
uv run pytest -q \
  tests/app/test_discovery.py \
  tests/app/test_stock_lookup.py \
  tests/app/test_stock_detail.py \
  tests/app/test_score_industry.py \
  tests/unit/domain/test_stock_chart.py \
  tests/unit/domain/test_consolidation.py \
  tests/unit/test_load_stock_history.py \
  tests/unit/ui/test_sector_chart.py \
  tests/integration/test_company_evidence.py \
  tests/integration/test_company_evidence_composition.py \
  tests/integration/test_stock_evidence.py
uv run ruff check src/market_leadership/ui/sector_chart.py
uv run pyright
```

- Focused selectors — **159 passed**, with 12 `exchange_calendars` NumPy timedelta deprecation warnings.
- `uv run ruff check src/market_leadership/ui/sector_chart.py` — **passed**.
- Repository-wide `uv run pyright` — **0 errors, 0 warnings, 0 informations**.
- T020–T022 stay unchecked. An agent must not mark those human gates complete.

### Remaining release gates

- Browser acceptance at 1440px/390px, provider-rights review, and the 10-participant
  usability protocol have not been performed.
- The 1440px/390px browser acceptance has not been run.
- Provider display and derived-use permissions remain unreviewed for public deployment. Do not
  publish or host results until this release gate is resolved.

Verify at least these controlled cases:

1. Open the same verified listing from the Discovery list and from Find a stock. Both charts use
   the same verified-listing history and cutoff without a company-evidence binding. Neither route
   requires a separate chart, score, profile, or quarterly action.
2. Open a contained-stock list and verify one cohort calculation. Every row shows that result's
   Total Score, or every row shows the same explicit non-score state. Opening a listed stock does
   not repeat the cohort calculation or a covered chart-history request. A chart, score, profile,
   or quarterly failure stays explicit and does not hide another valid result.
3. Use controlled, complete industry facts and verify the existing scorecard is populated with
   verified industry context. Verify sector fallback occurs only when no verified industry cohort
   exists or industry evidence is insufficient under the existing valid-peer rules, and the
   verified sector can produce a complete score. Verify the comparison level/node and distinct
   cohort/cache identity are visible; no percentile is mixed across cohorts. For industry
   acquisition/processing errors and source/provenance unavailability, verify no sector fallback
   masks the state. When the selected cohort cannot support a complete score, verify the reason
   is visible and no score is fabricated.
4. All six period choices are present in order, default to `6m`, and crop the same selected
   listing's aligned price, moving-average, and volume history.
5. The 50/150-session averages use completed adjusted closes, include pre-range warm-up, respect
   the as-of cutoff, and distinguish short history, gaps, non-finite data, and failed requests.
6. A 24-month visible range is not truncated by the old 260-session renderer cap or 550-calendar-
   day request limit; the required warm-up remains outside the visible range.
7. Consolidation uses the selected stock's adjusted OHLC and comparable volume, the 001 detector,
   prior-only bandwidth history, its 271-session pre-range warm-up, and explicit cutoff/gap/
   insufficiency states. There is no inferred OHLC or breakout claim.
8. Quarterly income, cash-flow, and balance-sheet rows retain fiscal period, currency, basis,
   origin, and source. Test zero, negative, missing, partial, restated, cumulative-YTD, stale,
   incompatible, and failed evidence.
9. Additional cash, debt, equity, and share-count mappings remain unavailable when the provider
   does not return the row. Ratio denominators and period/currency compatibility are validated.
10. Identity mismatch blocks evidence attachment; market capitalization has a dated current value
   and is not backdated to manufacture historical valuation multiples.
11. A rerun, resize, or chart-only selection does not repeat unrelated fundamental acquisition;
   refresh targets only the relevant cache request and failures do not become successful cached
   results.

Run focused formatting and strict type checking after implementation:

```bash
uv run ruff check \
  packages/market-data/src/market_data/domain/stock_chart.py \
  packages/market-data/src/market_data/domain/fundamentals.py \
  src/market_leadership/application/load_stock_history.py \
  src/market_leadership/ui/components/stock_detail.py \
  src/market_leadership/ui/sector_chart.py \
  tests/unit/domain/test_stock_chart.py \
  tests/unit/test_fundamentals.py \
  tests/app/test_stock_detail.py
uv run pyright
```

If feature 001's detector or provider mappings change additional files, include their focused
tests and source paths in the same checks. Escalate to `uv run pytest -m "not live" -q` when
focused failures indicate coupling or when preparing a release.

### Chart presentation — 2026-11-15

Confirm the stock-detail chart and Discovery chrome against
[stock-detail-ui.md](contracts/stock-detail-ui.md) and
[contained-stock-list.md](contracts/contained-stock-list.md):

```bash
uv run pytest tests/unit/ui/test_sector_chart.py tests/app/test_stock_detail.py tests/app/test_discovery.py -q
uv run ruff check \
  src/market_leadership/ui/sector_chart.py \
  src/market_leadership/ui/components/stock_detail.py \
  src/market_leadership/ui/workflows/discovery_page.py \
  tests/unit/ui/test_sector_chart.py
```

Expected automated outcome: stock-detail OHLC renders red/green candles and Up/Down volume; a
session without open has no invented candle and colors volume by the prior close, with the first
or unchanged session green; close-only history does not invent candles; sector line charts keep
their existing volume-signal vocabulary; an open Discovery detail keeps breadcrumbs and does not
show the contained-stocks heading, thumbnail period, contained-stock refresh button, or a caption
beginning with "SOURCE" or "Peer comparison". Changing stocks does not leave the previous chart or
interval visible. Browser acceptance below is still required before calling the phone layout
verified.

### Chart overlap fix — 2026-11-15

The stock-detail chart now sizes each pane to its container, keeps legends below the panes, and
renders inside a host that cannot cover the period control, consolidation text, peer scorecard, or
financial headings. Consolidation status stays in page flow above the chart and is not repeated as
an Altair text mark.

```bash
uv run pytest -q tests/unit/ui/test_sector_chart.py tests/app/test_stock_detail.py
uv run ruff check \
  src/market_leadership/ui/sector_chart.py \
  src/market_leadership/ui/components/stock_detail.py \
  tests/unit/ui/test_sector_chart.py \
  tests/app/test_stock_detail.py
```

Result: 38 passed. Ruff passed on the four paths above. Visual review on 2026-11-16 rejected this
result: the chart still covered about 10% of the peer scorecard. Do not treat that run as
acceptance.

### Chart and scorecard separation — 2026-11-16

Prove the clarified separation before browser acceptance. The chart spec must keep container width
and contain padding. The chart/score row style must reserve at least a 16px gap and stack the
scorecard under the chart at `max-width: 640px`. See
[stock-detail-ui.md](contracts/stock-detail-ui.md).

```bash
uv run pytest -q tests/unit/ui/test_sector_chart.py tests/app/test_stock_detail.py
uv run ruff check \
  src/market_leadership/ui/sector_chart.py \
  src/market_leadership/ui/components/stock_detail.py \
  tests/unit/ui/test_sector_chart.py \
  tests/app/test_stock_detail.py
```

Expected automated outcome: those commands pass, and the assertions above fail if the gap or
contained padding is removed. Passing them does not close the 1440px/390px browser check. That
check fails if the chart covers any part of the peer scorecard.

### Financial fact enumeration — 2026-11-16

Prove the closed fact list in [stock-detail-ui.md](contracts/stock-detail-ui.md) and
[data-model.md](data-model.md) without adding a provider or formula. For one verified listing,
each profile fact, quarterly observation, and derived metric is either shown with its period and
unit or marked with its availability condition. A missing row must not render as zero. An
insufficient derived metric must not hide its available reported input. A quarterly failure must
not hide an available profile, chart, or score.

```bash
uv run pytest -q tests/unit/test_fundamentals.py tests/app/test_stock_detail.py -k "derived or financial or capitalization or margin"
uv run ruff check packages/market-data/src/market_data/domain/fundamentals.py src/market_leadership/ui/components/stock_detail.py
```

Expected automated outcome: existing availability assertions still distinguish available,
insufficient, and not reported. This check does not authorize a new ROE formula or a change to
feature 002 ROCE. It also does not close the human browser check.

### Path isolation — 2026-11-17

Prove the accepted four-way rule in [stock-detail-ui.md](contracts/stock-detail-ui.md). For one
verified listing, fail the chart, score, profile, and quarterly paths one at a time. Each failure
stays explicit, and a valid result from each of the other three remains visible. A missing company
binding still does not empty listing chart history.

```bash
uv run pytest -q tests/app/test_stock_detail.py -k "failures_stay_visible or financial_text_stays_outside"
```

Expected automated outcome: `test_profile_quarterly_chart_and_score_failures_stay_visible` still
passes, and a chart-failure caption still does not remove the financial headings. This check does
not close the 1440px or 390px browser gate.

### Chart separation and path isolation — 2026-11-17

Altair rejected pane-level `autosize` inside `VConcatChart`, so `build_stock_price_chart` sets
`autosize.contains = "padding"` on the top-level vconcat. Pane widths stay `"container"`.
`build_sector_chart` does not use that autosize. The chart/score row style reserves `gap: 16px`
outside and inside the `max-width: 640px` stack. T013 already passed, so stock-detail rendering
was not changed for path isolation. Discovery and stock-lookup callers already keep history,
score, and company-evidence `OSError`, `RuntimeError`, and `ValueError` results explicit and still
call `render_stock_detail`.

```bash
uv run pytest -q tests/unit/ui/test_sector_chart.py tests/app/test_stock_detail.py
uv run ruff check \
  src/market_leadership/ui/sector_chart.py \
  src/market_leadership/ui/components/stock_detail.py \
  tests/unit/ui/test_sector_chart.py \
  tests/app/test_stock_detail.py
uv run pytest -q tests/app/test_stock_detail.py -k "failures_stay_visible or chart_failure_does_not_hide or score_failure_does_not_hide or profile_failure_does_not_hide or quarterly_failure_does_not_hide"
uv run ruff check \
  src/market_leadership/ui/components/stock_detail.py \
  src/market_leadership/ui/workflows/discovery_page.py \
  src/market_leadership/ui/workflows/stock_lookup.py \
  tests/app/test_stock_detail.py
```

Result: the chart and stock-detail file passed **42 tests**; ruff passed on those four paths.
The path-isolation selector passed **5 tests**, with 27 deselected, and ruff passed on the five
paths above. These runs do not close T012. The 1440px and 390px browser check remains human-owned.

### Industry ticker box — 2026-11-17

Prove [industry-ticker-box.md](contracts/industry-ticker-box.md). For
`Technology / Semiconductors / Semiconductor Equipment [semi]`, the industry button shows
`Semiconductor Equipment`. Its help text and the breadcrumb still show the full path and
`[semi]`. A title with no slash drops only the trailing node id. A title that would become blank
shows the title without the node-id brackets. Sector button labels stay unchanged.

```bash
uv run pytest -q tests/unit/ui/test_catalog_labels.py tests/app/test_discovery.py tests/app/test_sector_stock_explorer.py -k "industry_ticker or industry_tape or reviewed_subindustry"
uv run ruff check \
  src/market_leadership/ui/catalog_labels.py \
  src/market_leadership/ui/components/progressive_tape.py \
  tests/unit/ui/test_catalog_labels.py \
  tests/app/test_discovery.py \
  tests/app/test_sector_stock_explorer.py
```

Result: the selector passed **6 tests**, with 99 deselected. Ruff passed on the five paths above.
The industry button label is the last section without the node id, and help plus breadcrumbs keep
the full path. This run does not close T012 or authorize a stored-name change.

## Browser Acceptance

Start with `uv run streamlit run streamlit_app.py` only in an environment configured for the
existing reviewed catalog and selected permitted provider. For deterministic browser acceptance,
use a test harness with injected fixture evidence; it must not add a production fixture-provider
switch. Do not call live endpoints solely to create a visual test dataset.

At actual CSS viewport widths **1440px** and **390px**, verify the stock-detail journey from both
Discovery and Stock Lookup:

1. Open the same verified listing in each route and confirm chart history, peer score, company
   profile, and quarterly history appear without separate load actions. Exercise `1m`, `3m`, `6m`,
   `12m`, `18m`, and `24m`. Record that each visible window is correct and moving-average warm-up
   is not displayed as part of the selected range.
2. Confirm red and green candlesticks and matching volume remain readable in one chart view, with
   50/150-session overlays, the period control beside or stacked under "Price and volume", stock
   identity, and requested/observed data context. From Discovery, confirm breadcrumbs remain and
   the contained-stocks heading, thumbnail period, industry caption, contained-stock refresh
   button, and any caption beginning with "SOURCE" or "Peer comparison" do not appear until the
   user returns to the list. Open a second stock and confirm the first stock's chart and interval
   are gone.
3. Exercise sufficient, short, gapped, and failed history. Valid series remain visible and
   insufficiency/failure states are not obscured by a zero line or stale result.
4. Inspect qualifying windows of more than one length, including a short window that qualifies
   while the longest checked window fails. Verify every qualifying window is labeled on the chart,
   screening follows only the longest checked window, and insufficient evidence is distinct from no
   detection. No annotation predicts a breakout.
5. Read company size and quarterly metrics, including missing/zero/negative and partially
   available values. Verify fiscal period, units/currency, source, derived status, and explanations
   are accessible without hover.
6. On the phone-width view, verify touch/keyboard-operable controls, readable charts, stacked or
   reflowed evidence, and any table-local scrolling. Ordinary page content must not scroll
   horizontally; no controls or disclosures overlap or clip.
7. Verify industry and sector context labels, the fallback reason, per-metric insufficiency, and
   score-load failure are readable without hiding the valid chart or relying on hover.

Automated DOM/AppTest assertions do not establish phone usability. Record viewport dimensions,
exercised flows, request/cache observations, outcomes, and remaining gaps. Live-provider output
is supplementary only and must not replace deterministic results.

## SC-004 Usability Acceptance

Recruit 10 participants who self-report reviewing stock charts or fundamentals in the past year
and have not used this detail view. Use the same fixture and script for each participant, with no
hints: within 60 seconds, locate the displayed market capitalization, revenue and operating cash
flow for a specified quarter, and consolidation status; correctly distinguish an explicitly
missing value from zero and a historical consolidation annotation from a forecast. SC-004 passes
only when at least 9 of 10 participants complete the task correctly within the time limit. Record
the anonymized participant count, completion time, errors, and pass/fail outcome; do not record
personal identifying information.

## Consolidation Windows And Pillar Card

These checks prove the accepted 2026-11-17 clarification. They should fail before the detector and
pillar card are changed, and they do not close the browser release gate.

- A six-month window whose range and drift are both within the verified industry median qualifies,
  while either percent above that median fails.
- Fewer than five computable industry windows is insufficient, not a pass, and does not use the
  parent sector or the stock's own history as a substitute.
- When the 1.5-year window fails and the 1-month window passes, screening is false and the chart
  still shows the 1-month window.
- When the 1.5-year window cannot be checked and the next longest checked window passes, screening
  is true.
- A pillar component below its low end scores 1, above its high end scores 10, and a reversed fact
  such as debt-to-equity scores in the opposite direction. Missing facts change completeness but
  not the equal-weight average of the facts that remain.
- Rendered score text includes the explanation and both threshold ends without hover-only help.
- A failed pillar card does not remove a valid chart or peer score, and a failed quarterly bundle
  does not remove a pillar card that has enough valid facts.

The contract is [consolidation-windows.md](contracts/consolidation-windows.md). The pillar fields
are in [data-model.md](data-model.md).

### T034 Automated Checkpoint — 2026-11-17

- `uv run pytest -q tests/unit/domain/test_consolidation.py tests/unit/domain/test_stock_chart.py tests/unit/domain/test_fundamental_pillars.py tests/unit/ui/test_sector_chart.py tests/app/test_stock_detail.py`
  — **72 passed**. The run emitted NumPy generic-timedelta deprecation warnings from
  `exchange_calendars`; no feature-specific failures occurred.
- `uv run ruff check packages/market-data/src/market_data/domain/consolidation.py packages/market-data/src/market_data/domain/stock_chart.py packages/market-data/src/market_data/domain/fundamental_pillars.py src/market_leadership/application/consolidation_windows.py src/market_leadership/ui/sector_chart.py src/market_leadership/ui/components/stock_detail.py`
  — **passed**.
- This run does not mark T012 complete. Feature 001's
  `specs/001-market-leadership-screener/contracts/consolidation.md` still identifies
  `quiet-sideways-v1` as retired and points to
  [consolidation-windows.md](contracts/consolidation-windows.md).
