# Stock Detail UI Contract

This contract retains the chart requirements of [017](../spec.md).
[019](../../019-detail-score-reading/contracts/stock-detail-reading.md) supersedes detail
consolidation annotations, while [021](../../021-company-evidence-reset/contracts/company-evidence-ui.md)
supersedes financial scores and broad financial history. The
[historical contract](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/017-stock-detail-analysis/contracts/stock-detail-ui.md)
preserves the former requirements.

## Detail Context and Loading

- Bind detail to one explicitly selected, verified stock listing. Chart history uses that
  listing and does not require an issuer association. Company evidence requires verified
  identity under 021; a failure in either path does not hide a valid result from the other.
- Opening from Discovery or Find a stock automatically requests or reuses the selected
  listing's chart history and starts company evidence under 021. Rendering, ordinary reruns,
  list paging/sorting and viewport changes do not initiate duplicate requests.
- Keep the selected chart range session-local and namespaced. Initial range is `6m`;
  ordinary reruns preserve a valid selection for the current listing.
- A range change reuses loaded history covering the range and required warm-up, or requests
  only missing coverage through the verified history boundary and cache. Use the selected
  provider and show source, dates, freshness and actionable failure/coverage details.
- Retain verified listing identity, available company size and its applicable provenance;
  unsupported or unverified values are explicit. Do not infer identity or capitalization.

## Chart Controls

Show exactly `1m`, `3m`, `6m`, `12m`, `18m`, `24m`, in that order. Each ends at the latest
completed available session and covers its requested month-based interval; gaps and a
listing's actual start remain visible. Changing range does not change listing or company
evidence.

Place the control beside "Price and volume" using the existing session key. At 1440px it
shares the heading row; at 390px it remains fully visible and touch-operable, stacking
under the heading rather than clipping or overlapping.

## Chart Rendering

- Align adjusted price history, its 50-session and 150-session simple moving averages,
  and daily volume by trading-session date in one chart view.
- Size each pane to its parent with container width, not fixed pixel width. Keep moving
  average and volume legends horizontal below their panes, clear of axis titles. Constrain
  the chart host to `max-width: 100%`, `min-width: 0`, and `overflow: hidden`, including
  chart padding, so it does not cover adjacent headings, controls or evidence.
- When adjusted open, high and low are present, draw a candlestick: green when close is at
  or above open, red otherwise. Use the same color for that session's volume without
  labeling it as buy or sell activity.
- Do not infer absent open, high or low from close. Without open, omit the candle; color
  volume green when close is at or above the prior close, red when lower, and green for
  the first or unchanged session. When no visible session has complete OHLC, use a close
  line with the same averages and directional volume.
- Identify the selected listing and visible date range. Changing stocks replaces chart,
  averages and volume before display; any chart widget key includes listing identity.
  Do not apply this detail presentation to sector or industry tape charts.
- Keep volume visually distinct without implying it uses the price-value scale. Averages
  use completed adjusted daily closes and may use pre-range warm-up without displaying it.
  Draw an average only with sufficient observations; otherwise show its explicit status.
- Missing volume does not hide valid prices. Invalid, incomplete or gapped history is
  disclosed rather than fabricated. Labels, period, volume and essential explanations
  remain readable without hover at phone width.
- Detail does not display consolidation annotations under 019. The separate
  [screening contract](consolidation-windows.md) remains in force.

## Acceptance and Accessibility

At 1440px and 390px, detail controls, chart and company evidence remain readable and
operable without overlap, clipping, page-wide horizontal scrolling or hover-only disclosure.
Use browser acceptance, not AppTest alone. Test both entry points, all six period controls,
default range, history reuse and missing coverage, stock switching, short/gapped history,
missing volume, moving-average sufficiency, independent failures and 021 evidence states.
The former financial-score and broad-history acceptance cases are superseded by 021.
