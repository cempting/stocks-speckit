# Feature Specification: Stock Detail Analysis

**Feature**: `017-stock-detail-analysis`
**Status**: Draft; chart and technical requirements remain in scope.

[019](../019-detail-score-reading/spec.md) supersedes detail-chart consolidation
annotations. [021](../021-company-evidence-reset/spec.md) supersedes financial scores,
company permission gates and the broad financial-history display. The
[original specification](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/017-stock-detail-analysis/spec.md)
preserves former stories, clarifications and requirements as historical evidence.
This reconciliation does not claim implementation or validation of 021.

## Scope and User Scenarios

An investor opens a verified stock from Discovery or Find a stock, views its price,
volume and moving averages, and changes the visible period. The chart remains available
when company evidence cannot be verified or loaded. Company information is governed by
021; the retained company-size and other list-column behaviors are not redesigned here.

Technical screening continues to evaluate consolidation with the versioned
[industry-range window contract](contracts/consolidation-windows.md). Under 019 the
results are not drawn or described as consolidation annotations on the detail chart.
Discovery industry ticker labels and detail chrome retain the behavior below.

The former financial-history and dual-scorecard stories are superseded by 021.

## Functional Requirements

- **FR-001**: Show stock price, aligned daily volume, 50-session and 150-session simple
  moving averages when available. With adjusted open, high and low, use green/red candles
  and matching volume colors based on close versus open. With no open, omit the candle and
  color volume by close versus prior close; first or unchanged is green. Do not invent
  OHLC or label volume as buying/selling. Preserve sector/industry tape line presentation.
- **FR-002**: Offer exactly `1m`, `3m`, `6m`, `12m`, `18m`, `24m`, default `6m`. Place
  the control next to "Price and volume"; stack it under the heading when needed on phones.
- **FR-002a**: While a Discovery stock detail is open, retain breadcrumbs, history load
  errors and continuity warnings. Hide the contained-stocks heading, thumbnail period,
  industry caption, captions beginning with "SOURCE" or "Peer comparison", and the list
  refresh button. Returning to the list restores its controls. Retain the page-level refresh
  action and Find a stock's own refresh control.
- **FR-002b**: A Discovery industry ticker box shows only the final ` / `-separated title
  segment without a trailing bracketed node ID; a title with no separator retains its text
  without that ID. Do not render a blank label. Button help and breadcrumbs retain the full
  path and node ID. Do not alter sector ticker boxes, the detail Industry line, stored
  classification names or the FR-002a caption rule.
- **FR-003**: Averages use completed daily observations on the displayed adjusted-price
  basis. Use sufficient pre-range warm-up without expanding the visible range.
- **FR-004**: Distinguish unavailable or insufficient price, moving-average and volume data
  from valid zero, no observations and request failure.
- **FR-005**: Screening uses `industry-range-windows-v1`, not `quiet-sideways-v1`, a fixed
  percentage, stock-only volatility or a separate rule. Evaluate one week, one month,
  three months, six months, one year and 1.5 years ending at the latest completed session,
  using available trading sessions in each calendar span. A window qualifies only when both
  its high-low range and absolute net close change, each as a percentage of its midpoint,
  are at or below the verified industry's median range for the same window and cutoff.
  Without a verified industry or enough valid peer windows, it is insufficient; no sector,
  stock-only or fixed-percent fallback is permitted. The screening flag is true only when the
  longest checkable window qualifies; if none is checkable, it is insufficient. A shorter
  qualifying window alone does not set the flag. Keep "none detected" distinct from
  "insufficient" in screening. See the [technical contract](contracts/consolidation-windows.md)
  for exact boundaries and minimum evidence.
- **FR-006**: Detail-chart interval annotation is superseded by 019; no predicted breakout
  or consolidation shading is shown there.
- **FR-007**: Identify the selected stock, range, observation dates and available coverage;
  changing stocks must not leave the previous listing's chart visible.
- **FR-008**: Company profile and evidence loading follow 021. Preserve verified listing
  identity, available company size and explicit missing/failure states.
- **FR-009–FR-013**: Broad quarterly financial history, derived metrics and valuation
  displays are superseded by 021. Its cash-flow evidence retains the needed source, period,
  units and explicit missing/zero/negative/failure states.
- **FR-014**: Former peer-score and pillar-card requirements are superseded by 021. Preserve
  reviewed identity and stock-detail navigation.
- **FR-015**: Detail must be usable at 1440px and 390px. Chart, evidence and controls must
  not overlap or clip; essential information is accessible without hover. Any wide table
  scrolls inside a discoverable local region rather than forcing page-wide scrolling.
- **FR-016**: Preserve selected price-source authorization and do not silently substitute
  a provider. Company evidence follows the separate 021 acquisition contract.
- **FR-017**: Both detail entry points request or reuse sufficient selected-listing daily
  history and warm-up without a separate chart action. An unresolved company association
  does not block the chart. Chart and company-evidence failures remain independent;
  valid cached history is reused on rerender and resize.
- **FR-018–FR-020**: Former peer-cohort, list-score and fundamental-pillar requirements
  are superseded by 021. Reuse matching list-row chart history where it covers detail.

## Measurable Outcomes

- **SC-001–SC-002**: Controlled cases cover all six ranges; price, averages and volume use
  the same listing/date context, with explicit insufficient states.
- **SC-003–SC-004**: The former broad-financial-history and scorecard usability scenarios
  are superseded by 021; do not treat their historical results as reset acceptance.
- **SC-005**: Validate chart, controls and replacement evidence at 1440px and 390px without
  clipping, overlap, hover-only disclosure or page-wide horizontal scrolling.
- **SC-006–SC-007**: Both entry points preserve automatic chart loading and covered-history
  reuse; score behavior follows 021 and every list Total Score is unavailable.
- **SC-008**: Controlled industry-tape cases retain the exact ticker-box label and full-path
  help/breadcrumb behavior of FR-002b.
- **SC-009**: Controlled screening cases validate all six window results and the
  longest-checkable-window flag, including insufficient evidence and no fixed fallback.
  Detail annotations are superseded by 019.
- **SC-010**: Former dual-scorecard acceptance is superseded by 021.

## Related Contracts

The [detail UI contract](contracts/stock-detail-ui.md) defines chart rendering and browser
acceptance; the [contained-list contract](contracts/contained-stock-list.md) retains chart
history reuse and detail chrome. Price permissions, reviewed listing and issuer identity,
rate limits and existing catalog authority remain intact.
