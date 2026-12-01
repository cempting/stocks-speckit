# Implementation Plan: Stock Detail Analysis

**Branch**: `017-stock-detail-analysis` | **Date**: 2026-11-17 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/017-stock-detail-analysis/spec.md`

## Summary

Finish the existing stock-detail flow and simplify the chart path that currently diverges between
the Discovery list, Find a stock, and detail. All three use one verified-listing market-history
boundary. A missing company-evidence or issuer-continuity binding must not empty the chart.

When the Discovery contained-stock list opens, calculate one verified cohort under the existing
industry-first rule and show each row's Total Score from that result. Apply sector fallback once
to the whole list, never once per row, and never to hide an acquisition, source/provenance, or
processing failure. Detail opened from that list reuses the list score and that row's chart
history. Stock Lookup has no multi-stock score list; its detail calculates or reuses one cohort
for the selected listing only. Sector and industry tapes are not score lists.

Opening a verified detail also loads or reuses the company profile, including market
capitalization, and the latest quarterly history. A failure in chart, score, profile, or quarterly
history stays explicit and must not hide a valid result from another path.

Reuse the current chart evidence, peer-score formulas, and quarterly bundle. Replace
`quiet-sideways-v1` with `industry-range-windows-v1` for screening and the stock-detail chart.
Add the separate fixed 1–10 pillar card required by FR-020. Do not add a provider, store, or page.

Implementation and the required refactoring are executed as small parallel slices by lightweight
agents. Do not assign the whole feature to one heavyweight model. No agent runtime is added to the
application.

The 2026-11-15 presentation follow-up keeps that boundary. Stock detail draws red and green
candlesticks when adjusted open, high, and low exist. Volume uses that candle direction. When open
is absent, volume is green if close is at or above the prior close, red if close is lower, and
green for the first or unchanged session. Missing open, high, or low are not invented. The period
control stays beside the "Price and volume" heading and stacks under it at phone width. While a
Discovery stock is open, hide the contained-stocks heading, thumbnail period, industry caption, any
caption beginning with "SOURCE" or "Peer comparison", and the contained-stock refresh button.
Breadcrumbs, history load errors, continuity warnings, and the page-level refresh action stay.
Changing the selected stock replaces that stock's chart and consolidation interval before display.
Sector and industry tapes are not restyled. No new provider, store, page, or dependency is added.

The 2026-11-16 layout follow-up does not reopen loading, scoring, or candle coloring. Visual review
found the price chart covering about 10% of the peer scorecard. Side-by-side placement is allowed
only when the chart and scorecard share no pixels and keep at least a 16px gap. If that separation
cannot be kept, the scorecard stacks fully under the chart. Container width and a host
`overflow: hidden` rule are not sufficient by themselves.

The same date's evidence follow-up enumerates the company-profile facts, quarterly observations,
and derived metrics with the condition that makes each one available, not reported, insufficient,
unavailable, unresolved, stale, not comparable, or failed. It adds no metric, provider, or formula.

The 2026-11-17 clarification makes that isolation symmetric. A chart, score, profile, or quarterly
failure stays explicit and must not hide a valid result from any of the other three.

The 2026-11-17 industry-label follow-up is display-only. A Discovery industry ticker box shows the
text after the final ` / ` in the industry title and omits the trailing bracketed node id. A title
with no slash shows that title without the node id. If stripping the node id would blank the box,
show the title without the brackets rather than an empty label. Breadcrumbs and button help keep
the full path and node id. Sector ticker boxes, the stock-detail `Industry:` line, peer-comparison
labels, stored classification names, and the rule that hides the industry caption while stock
detail is open stay unchanged. No provider, store, page, dependency, or formula is added.

## Technical Context

**Language/Version**: Python 3.12.

**Primary Dependencies**: Existing Streamlit application, Altair, pandas, internal `market-data`
workspace package, and the selected yfinance market-data source. No new dependency is proposed.

**Storage**: No new durable store. Reuse `st.cache_data` for market and fundamental requests and
namespaced session state for the open list cohort, selected listing, chart range, and detail-load
context. Session state holds references to results already fetched for the active view; it is not
a second market-data cache and must not store credentials.

**Testing**: Existing pytest unit, integration, and AppTest suites; Ruff; strict Pyright; and
manual/browser responsive validation. Deterministic cases use injected fixtures. Live-provider
tests remain separately marked and are not required for normal validation.

**Target Platform**: Existing Streamlit web application, usable in desktop and phone browsers.

**Project Type**: Python/Streamlit application with a shared domain-data workspace package.

**Performance Goals**: No new provider-latency SLA. The contained-stock list makes one cohort
calculation and reuses each row's chart history in detail instead of prefetching a second copy.
Ordinary reruns and resizing reuse valid cached results. A longer chart range may acquire only
missing history plus warm-up. Profile and quarterly requests are separate from chart history and
must not be repeated on chart-only rerenders.

**Constraints**:

- Chart history for the Discovery list, Stock Lookup, and stock detail uses the same verified
  listing identity, cutoff, and provider request. It does not require a company-evidence binding.
  The existing continuity-gated loader remains the owner of continuity-aware company research, not
  ordinary chart history.
- The selected listing-history path currently defaults toward a 550-calendar-day lookback, and an
  older renderer cap of 260 sessions must not truncate a requested 24-month view. List thumbnails
  request only the coverage they display plus moving-average warm-up. Detail reuses that series
  when it covers the selected range and warm-up; it does not prefetch 24 months for every list row.
- The normalized daily-history contract must carry adjusted OHLC and comparable volume when the
  provider supplies them. Do not infer open, high, or low from close. The retired detector's
  271-session warm-up is not part of `industry-range-windows-v1`. Chart moving averages still use
  their 150-session warm-up. Industry medians use the verified cohort over the 1.5-year window.
- Company profile and quarterly history still require a reviewed issuer association before facts
  are attached. No binding, or a failed identity check, makes profile and quarterly evidence
  explicitly unavailable. It does not block the chart or justify attaching another issuer's facts.
- A verified identity with a partial statement stays partial. Profile-field failure does not hide
  valid quarters from that same verified issuer, and quarterly failure does not hide a valid profile.
  A chart, score, profile, or quarterly failure stays explicit and does not hide a valid result
  from any of the other three.
- Build cohorts only from the active verified catalog hierarchy. Preserve feature 014 formulas,
  thresholds, and `rules_revision`. Comparison level, verified node, complete cohort, cutoff, and
  observation basis are score identity. Do not blend percentiles or reuse an industry result as a
  sector result.
- The current yfinance scoring path may lack verified publication vintages or date-matched market
  capitalization. Preserve unavailable or insufficient results rather than relaxing that gate.
- Streamlit paints after the script run unless an existing fragment pattern is already used. Do
  not add an async UI framework. Isolate each of the chart, score, profile, and quarterly paths so
  an exception in one cannot skip rendering a valid result from another. Render from
  already-fetched history before depending on score or company-evidence calls.
- The stock-detail chart and the score area share no pixels. The score area holds the peer
  scorecard and the pillar card. A side-by-side row must keep at least a 16px gap. If the chart
  cannot stay inside its column with that gap, stack the whole score area under the chart. Do not
  accept coverage of either card. Do not set a fixed pixel chart width or add a chart dependency.
- Provider display and derived-data rights must be reviewed before results are published or hosted.
- Implementation agents are a development execution choice only. They are not a runtime
  dependency, configuration surface, or user-facing workflow.

**Scale/Scope**: One contained-stock list cohort at a time; one explicitly selected verified U.S.
listing in detail; six chart ranges from 1 to 24 months; 50- and 150-session simple moving
averages; six consolidation windows from 1 week through 1.5 years; one peer cohort for the list or
the single lookup listing; one detail-only pillar card; latest eight comparable fiscal quarters;
one display-only industry ticker-box label. No new root tab, multi-stock detail batch, peer-score
formula change, or persistent financial store.

## Constitution Check

### Initial Gate (before Phase 0)

| Principle or constraint | Status | Plan application |
|---|---|---|
| I. Keep It Simple | PASS | Replace the divergent chart loaders with the existing provider/cache boundary. Add no framework, provider, or agent runtime. |
| II. Lean Delivery | PASS | Limit the change to shared listing history, one list cohort, detail reuse, and automatic profile/quarterly display. |
| III. YAGNI | PASS | Do not prefetch every range or generalize tapes into score lists. The pillar scale is required by FR-020 and does not replace the peer-score formula. Enumerate the profile, quarterly, derived, and pillar facts already required by the spec. |
| IV. Avoid Waste | PASS | One cohort per list and one history request per listing/window; detail reuses both. |
| V. Separation of Concerns | PASS | Listing history, company evidence, scoring, and rendering keep separate inputs and failure states. |
| VI. High Cohesion, Low Coupling | PASS | Workflows call narrow loaders. Chart rendering does not own retrieval or issuer verification. |
| Python/Streamlit and navigation | PASS | Modify the existing detail, contained-list, and industry-tape surfaces. No new tab or router. The industry ticker box changes only visible button text. |
| Single provider, caching, permissions | PASS WITH RELEASE GATE | Reuse yfinance and `st.cache_data`. Confirm display and derived-data rights before public deployment. |
| Session state, data minimization, errors | PASS | Session state stores active-view results only. Missing bindings and failed requests stay explicit. |
| Responsive UI and validation | PASS | Keep 1440px and 390px browser acceptance. The period control stays with the price heading and stacks instead of clipping at phone width. The chart and both scorecards share no pixels and keep a 16px gap, or the score area stacks under the chart. |
| Test-first and documentation gates | PASS | Add failing tests per slice before that slice's implementation. Browser, rights, and usability gates stay human-owned. |

No unresolved product clarification blocks design. Source limitations remain explicit insufficiency,
not assumed coverage.

## Phase 0: Research Decisions

Research findings and rejected alternatives are recorded in [research.md](research.md). The design
reuses ownership boundaries from features 001, 002, 011, 014, and 015.

The 2026-11-16 decisions in [research.md](research.md) bound the stock-detail chart to its column
and enumerate each required financial fact with an availability condition. They do not change
history loading or scoring.

The 2026-11-17 industry-label decision is also closed. The visible industry ticker box shows the
text after the final ` / ` and omits the trailing bracketed node id. A title with no slash shows
that title without the node id. If stripping the node id would blank the box, show the title
without the brackets. Breadcrumbs and button help keep `industry_path_label`. Sector ticker boxes,
the stock-detail `Industry:` line, peer labels, and stored classification names stay unchanged.

The current code confirms the gap: Discovery list charts call `fetch_daily_history` directly,
while detail and Find a stock call `load_selected_stock_history`, which returns empty history
without an issuer-continuity binding. The contained list does not calculate a cohort when it
opens. Detail still waits on a separate "Load financial evidence" action. Those are defects
against the clarified spec, not reasons to add a new stack.

## Phase 1: Design & Contracts

- [Data model](data-model.md) defines shared listing history, list cohort reuse, detail context,
  chart overlays, consolidation evidence, company profile, and quarterly observations.
- [Stock detail UI contract](contracts/stock-detail-ui.md) defines detail loading, chart behavior,
  the 16px chart/score-area separation, both scorecards, profile, quarterly history, and responsive
  acceptance.
- [Consolidation windows contract](contracts/consolidation-windows.md) defines
  `industry-range-windows-v1`, the industry median, and the longest-checked screening flag. It
  retires feature 001's `quiet-sideways-v1` contract.
- [Contained-stock list contract](contracts/contained-stock-list.md) defines one-cohort scoring,
  list-wide fallback, and chart-history reuse.
- [Industry ticker-box contract](contracts/industry-ticker-box.md) defines the visible last-section
  label and the full path retained by help text and breadcrumbs.
- [Quickstart](quickstart.md) defines the validation that proves the clarified behavior. Earlier
  automated checkpoints do not prove it.
- No public HTTP API or new persistence format is introduced.

### Dependency and Implementation Boundaries

1. Add a verified-listing chart request beside the existing continuity-gated loader in
   `src/market_leadership/application/load_stock_history.py`. It accepts the catalog listing
   identity and provider symbol, cutoff, and requested window, then uses the current
   `fetch_daily_history` and cache identity. It must not call issuer-association lookup.
2. Point Discovery list charts, Discovery detail, and Stock Lookup detail at that listing request.
   Stop using `bootstrap.load_selected_stock_history` for ordinary chart history. Keep that loader
   for continuity-aware research only.
3. Keep moving averages in the domain chart-evidence boundary. Request warm-up outside the visible
   range. Reuse a cached series when it covers the selected range and warm-up.
4. Replace the shared detector with `industry-range-windows-v1`. Do not keep `quiet-sideways-v1`
   as a second detector. The application layer supplies industry medians; the domain function does
   not fetch them.
5. On contained-list open, call one cohort function in `score_industry.py` for the complete
   listing-bound member set. Apply the industry-first and sector-fallback rule once. Store the
   result under a session key that includes catalog and membership revision, comparison level and
   node, cohort fingerprint, cutoff, rules revision, and observation basis. Render each row's
   Total Score from that result. Detail selects the member score from the stored result when the
   identity matches; it does not call `score_selected_stock` again for that context.
6. Stock Lookup scores only the selected listing through the same orchestration rules. It must not
   build a list cohort.
7. On verified detail open, request or reuse company profile and the latest quarterly bundle
   through the existing company-evidence path when a reviewed association exists. Remove the
   separate load button as a prerequisite for that display. Keep identity checks: unverified
   issuer facts are not attached. Render chart evidence from the listing history even when profile
   or quarterly evidence is unavailable.
8. Do not let profile-field failure discard valid quarters for the same verified issuer, or let
   quarterly failure discard a valid profile. A failure in any one of the chart, score, profile,
   or quarterly paths stays explicit and must not skip a valid result from any of the other three.
9. Extend only missing explicit row mappings if a requested quarterly field is absent. Current
   yfinance row mappings already include the requested raw fields; missing provider rows stay
   absent rather than fabricated.
10. Preserve feature 002 metric semantics. History-only ratios never enter peer percentiles.
11. Shorten only the visible industry tape button. Add a pure display transform beside
    `industry_path_label` and call it from the industry button label in `progressive_tape.py`.
    Keep the Industry column, help text, and breadcrumbs as the full path with node id. Do not
    change sector buttons, stored names, peer labels, or the stock-detail `Industry:` line.

### Project Structure

```text
packages/market-data/src/market_data/
├── domain/stock_chart.py              # chart evidence and moving-average status
└── domain/fundamentals.py             # quarterly bundle and metric semantics

src/market_leadership/
├── application/load_stock_history.py  # listing chart history; continuity loader retained
├── application/load_company_evidence.py
├── application/score_industry.py      # one cohort calculation and fallback rule
├── bootstrap.py                       # continuity-aware research loader, not chart owner
└── ui/
    ├── components/stock_detail.py     # heading-adjacent period control
    ├── components/progressive_tape.py # industry button text only; help stays full path
    ├── sector_chart.py                # stock candlestick view; sector line chart unchanged
    ├── catalog_labels.py              # full industry path; ticker-box shortening is display-only
    ├── workflows/discovery_page.py    # hide list chrome only while detail is open
    └── workflows/stock_lookup.py

tests/
├── unit/ and integration/             # loader, cohort, and fundamental fixtures
└── app/                               # discovery, lookup, and detail flow tests
```

**Structure Decision**: Keep the existing multi-package layout. Listing-history and cohort
orchestration stay in the current application modules. Workflow files only select, cache in
session state, and render. Tests stay in the current suites.

### Execution Model

Functional implementation and the refactoring are split across lightweight agents. Prefer several
narrow agents over one heavyweight pass. Use a heavier model only after a lightweight slice fails
once on a real cross-file conflict. Agents do not edit the same file in the same wave.

**Wave 1 — parallel, disjoint files**

| Slice | Owns | Does not touch |
|---|---|---|
| Listing history | `load_stock_history.py` and its unit/integration tests | workflow or detail UI files |
| List cohort | `score_industry.py` and score tests | chart loaders and UI files |
| Evidence isolation | `load_company_evidence.py` and company-evidence tests | chart history and score formulas |

**Wave 2 — parallel by workflow file, after wave 1**

| Slice | Owns | Depends on |
|---|---|---|
| Discovery list and detail wiring | `discovery_page.py`, `tests/app/test_discovery.py` | listing history and list cohort |
| Find a stock wiring | `stock_lookup.py`, `tests/app/test_stock_lookup.py` | listing history and single-listing score rules |
| Detail presentation | `stock_detail.py`, detail rendering tests that do not edit workflow files | loaded profile, quarterly, chart, and score inputs |

**Wave 3 — one lightweight verification agent**

Run the focused non-live selectors, Ruff, and Pyright. Do not reimplement. Browser acceptance,
provider-rights review, and the 10-participant usability protocol remain human release gates.

Each implementation slice starts from a failing test for its owned behavior. A slice stops at its
file boundary even if a caller is still stale; the owning workflow slice updates that caller.

**Presentation follow-up — one lightweight slice**

Own `sector_chart.py`, `stock_detail.py`, `discovery_page.py`, and their focused chart and
Discovery AppTests. Do not restyle sector or industry tapes, change score formulas, or remove
breadcrumbs. Verify red/green candles only when open, high, and low exist; volume follows that
direction, or the prior close when open is absent. Verify the period control beside the price
heading, absence of "SOURCE" and "Peer comparison" captions while Discovery detail is open, and
restoration of contained-stock controls after returning to the list. A stock change must replace
the previous chart and interval.

### 2026-11-16 chart and scorecard separation

This follow-up owns only `src/market_leadership/ui/sector_chart.py`,
`src/market_leadership/ui/components/stock_detail.py`, their focused tests, this feature's UI
contract, and the quickstart. It does not change loaders, score formulas, Discovery chrome, or
tape charts.

1. Add a failing chart-spec assertion that the stock-detail vconcat keeps container width and uses
   autosize that contains padding, so axis and legend space is inside the parent width.
2. Add a failing layout assertion that the chart/score row style reserves at least a 16px gap and
   still stacks the scorecard under the chart at `max-width: 640px`.
3. Implement only enough CSS and Altair autosize to satisfy those assertions. If a side-by-side row
   cannot keep the chart inside its column, stack the scorecard. Do not set a fixed pixel width.
4. Leave the 1440px and 390px browser check human-owned. Automated style assertions do not close it.

### 2026-11-16 financial-fact enumeration

This follow-up records the closed fact list. It does not add a loader, mapping, or formula.

1. Company-profile facts are company name, selected listing symbol, exchange, verified sector,
   verified industry, and market capitalization with currency and observation date.
2. Quarterly observations are revenue, net income, diluted EPS, operating cash flow, capital
   expenditures, free cash flow, cash and equivalents, total debt, shareholders' equity, and
   shares outstanding, for the latest eight comparable fiscal quarters.
3. Derived history is revenue YoY, diluted-EPS YoY, gross margin, operating margin, net margin,
   FCF margin, current ratio, debt-to-equity, and feature 002 ROCE. Existing peer-score ROE stays
   on its feature 002/014 path and is not given a second formula.
4. Optional latest snapshots are P/E, P/S, EV/EBITDA, and FCF yield. They are not quarterly facts.
5. Each fact uses one availability condition from [stock-detail-ui.md](contracts/stock-detail-ui.md).
   A missing value is not zero. A failure in one fact does not hide a valid chart, score, profile,
   or quarterly result from another path.

### 2026-11-17 path isolation

This follow-up records the accepted four-way rule. It does not add a loader, score formula, or
layout change.

1. Chart, score, profile, and quarterly results keep independent status.
2. A failure in any one path remains explicit.
3. That failure must not hide a valid result from any of the other three.
4. A missing company binding still does not empty listing chart history, and a failed identity
   check still does not attach another issuer's facts.

### 2026-11-17 industry ticker-box label

This follow-up owns `catalog_labels.py`, the industry button text in `progressive_tape.py`, and
their focused tests. It does not change loaders, scores, sector tapes, or stock-detail rendering.

1. Add a failing unit test for the last ` / ` section, the omitted trailing node id, a title with
   no slash, and a title that would become blank after stripping the node id.
2. Add a failing Discovery AppTest that the industry button label is the short text while its
   `help` and the breadcrumb keep the full path and node id. Sector button labels stay unchanged.
3. Implement the pure display transform and use it only as the industry button's visible text.
4. Do not shorten the stored Industry column. Help text already reads that column, so it stays
   full without a second field.

### 2026-11-17 consolidation windows and pillar card

This follow-up replaces the earlier instruction to consume `quiet-sideways-v1` and adds the
scorecard required by FR-020. It does not add a provider, store, page, or chart dependency.

1. Add failing domain tests for the six windows, industry median, five-peer minimum, and the
   longest-checked screening flag before changing the detector.
2. Replace the shared detector with `industry-range-windows-v1`. Delete the ADX, BandWidth, and
   volume calculation rather than keeping it selectable. Point the feature 001 contract at the
   new contract as the current rule.
3. Load verified industry history through the existing cached daily-history function. Pass medians
   into the pure detector. Do not calculate them from the selected stock alone or from the parent
   sector.
4. Draw every qualifying window on the stock-detail chart. Leave sector and industry tape styling
   unchanged, and do not add 1 week to the period control.
5. Add a pure pillar-card function and render it in the score area. Keep feature 002 peer formulas
   and Discovery list scores unchanged. Show each score's explanation and both threshold ends in
   secondary text, not hover-only help.
6. Treat pillar-card failure as its own explicit result. It must not hide a valid chart, peer
   score, profile, or quarterly result, and those failures must not hide a usable pillar card.

## Post-Design Constitution Check

| Gate | Status | Evidence |
|---|---|---|
| Minimal change and reuse | PASS | No new app surface, provider, store, or agent runtime. The new pillar scale is required by FR-020 and stays isolated from the peer-score formula. |
| Data minimization and caching | PASS | One list cohort, shared listing-history cache identity, no 24-month prefetch for every row. |
| Separation and typed boundaries | PASS | Chart history, company evidence, scoring, and rendering fail independently. |
| Financial correctness and provenance | PASS | Issuer checks still gate attached financial facts. Feature 014 point-in-time limits remain. The pillar card uses only already permitted facts and fixed ends; dividend facts stay unavailable until the selected source provides them. |
| UI responsiveness and access | PASS | Detail and list contracts keep 1440px/390px acceptance, non-hover evidence, a non-clipping period control, and named Discovery captions that stay or disappear. The chart/scorecard contract now requires zero shared pixels and a 16px gap, with stacking when that gap cannot be kept. The industry ticker box shows the last title section without the node id, while help and breadcrumbs keep the full path. The 2026-11-15 host did not meet visual review, so T013 stays open until a person records 1440px and 390px. Automated label tests do not close that gate. |
| Verification quality | PASS | Quickstart covers shared history, one cohort, reuse, the four-way failure rule, six-window detection, the screening flag, and the pillar scale. Browser acceptance remains human-owned. |
| Rights and deployment | RELEASE GATE | Provider terms remain unreviewed. This plan grants no publication permission. |
