# Stock Detail UI Contract

**Authority**: [Feature 017 specification](../spec.md). This contract extends the existing
[stock-detail workflow](../../015-dedicated-stock-lookup/spec.md) and preserves
[feature 001 consolidation semantics](../../001-market-leadership-screener/contracts/consolidation.md),
[feature 002 financial metric definitions](../../002-fundamental-grading-layout/contracts/fundamental-data.md),
and [feature 011 company-evidence safeguards](../../011-company-risk-evidence/contracts/company-evidence-acquisition.md).

This is a user-interface contract, not a new HTTP API, root tab, data provider, or persistence
format. Data shapes and state invariants are in [data-model.md](../data-model.md).

## Detail Context and Loading

- The detail remains bound to one explicitly selected, verified stock listing. Chart history uses
  that listing and does not require an issuer association. Company profile and quarterly facts
  still require a reviewed association before they are attached. Changing listing
  clears/revalidates all listing-dependent detail state.
- Opening the detail from either Discovery or Stock Lookup automatically requests or reuses
  selected-listing chart history, the applicable peer scorecard, company profile, and latest
  quarterly history. Rendering, ordinary reruns, list paging/sorting, and viewport changes do not
  initiate duplicate requests.
- Keep chart, score, profile, and quarterly status independent. A failure in any one of those four
  paths stays explicit and does not hide a valid result from any of the other three. Preserve
  targeted refresh, risk warnings,
  and evidence controls. Do not require a separate financial-evidence action before showing an
  available profile or quarterly history.
- Keep the selected chart range session-local and namespaced. Initial range is `6m`; ordinary
  reruns preserve a valid selection for the current listing.
- The selected time range is a user action. Reuse any loaded history that covers the new range
  and required warm-up; otherwise request only the missing range and warm-up through the existing
  verified history boundary and cache.
- Use the verified industry cohort when its complete Total Score is available. If no verified
  industry cohort exists, or the result is insufficient because the existing valid-peer evidence
  rules are not met, try its verified containing sector cohort. Do not use sector fallback to
  mask acquisition/processing errors or source/provenance unavailability. Identify the selected
  verified comparison level and node. Keep one cohort context for the scorecard; preserve
  existing metric/block states and do not combine industry and sector percentiles. If the
  selected cohort cannot support a complete score, show its state and reason without a numeric
  substitute.
- Preserve feature 014's formulas and rules revision for both cohorts. Comparison level, verified
  node, complete eligible cohort, cutoff, and evidence basis are part of score context and cache
  identity; results from different cohort contexts are not directly comparable or reusable.
- A detail opened from the contained-stock list reuses that list's cohort result and the selected
  row's chart history when the listing, cohort, cutoff, and rules revision match. See
  [contained-stock-list.md](contained-stock-list.md). Stock Lookup calculates or reuses one cohort
  for the selected listing only.
- Automatically acquired peer facts are limited to the inputs needed by the existing scorecard.
  Profile and quarterly history load with detail, but only verified issuer facts are attached.
- Use the current selected provider only. Show source, requested/observed dates, freshness, and
  safe actionable failure/coverage details through the existing evidence disclosure.

## Chart

### Controls

Show exactly six selectable period labels in this order:

`1m` | `3m` | `6m` | `12m` | `18m` | `24m`

Changing the selection updates the visible date range but not the selected listing or any
financial/scorecard result. Each range ends at the latest completed available session and covers
the requested month-based interval; gaps and a listing's actual start remain visible.

Place the period control next to the "Price and volume" heading, using the existing namespaced
session key. At 1440px it shares that heading row. At 390px it remains fully visible and
touch-operable; stack it under the heading rather than clipping or overlapping it.

### Plot and Overlay

- Keep price history, its 50-session and 150-session simple moving averages, and daily volume in
  one chart view, aligned by trading-session date.
- Size each stock-detail price and volume pane to its parent with container width. Do not set a
  fixed pixel width. Keep the moving-average and volume legends below their panes, horizontal, so
  they do not cover the Price or Volume axis titles.
- Render the chart inside a host constrained to `max-width: 100%`, `min-width: 0`, and
  `overflow: hidden`. Contain chart padding inside that width so axis labels and legends do not
  extend the drawn chart. The chart and score area share no pixels. The score area contains the
  peer scorecard and the pillar card. A side-by-side row keeps at least a 16px gap. If that
  separation cannot be kept, stack the whole score area under the chart. Coverage of either card
  fails. The chart must also not cover "Price and volume", "Chart period", the period caption,
  "Consolidation detection", consolidation warning or info text, "Company size", or quarterly
  period text. At 390px, stack the score area under the chart.
- When adjusted open, high, and low are present, draw each session as a candlestick. Green means
  close is greater than or equal to open; red means close is below open. Use the same green and
  red for that session's volume. Do not label volume as buy or sell activity.
- Do not infer missing open, high, or low from close. A session without open has no candle. Its
  volume is green when close is greater than or equal to the prior close, red when close is lower,
  and green for the first or unchanged session.
- A visible range with no complete OHLC session remains a close line with the same averages and
  that red/green volume direction.
- Identify the selected listing on the chart. Changing the selected stock replaces the chart,
  averages, volume, and consolidation interval before display. Do not leave the previous stock's
  chart or interval visible. If a chart widget key is required, include the listing identity.
- Do not apply this stock-detail presentation to sector or industry tape charts.
- Keep volume visually distinct and legible without implying that it shares the price-value
  scale.
- Moving averages use completed adjusted daily closes. Include warm-up observations before the
  visible start without showing those dates as part of the selected range.
- Draw an average only when its required observations are available. Otherwise identify its
  insufficient/unavailable state; do not draw zeros or substitute another period.
- Identify the selected listing and visible date range. Missing volume does not hide valid prices;
  invalid or incomplete data shows its status and does not masquerade as a complete series.
- Chart labels, selected period, volume, and essential evidence explanations remain accessible
  without hover and readable at phone width.

### Consolidation Annotation

- Use `industry-range-windows-v1` from
  [consolidation-windows.md](consolidation-windows.md). Do not calculate or import the retired
  `quiet-sideways-v1` rule.
- Draw every qualifying window with the established subtle shading and its observed high/low
  corridor. Label each window by its length. Allow overlaps, but do not draw a predicted breakout.
- Keep each window's dates, range, drift, industry median, and screening result in text near the
  chart. Hover may add detail, but it must not be the only place that explains the shading.
- A failed long window does not remove a shorter qualifying window from the chart. Insufficient
  evidence remains distinct from no qualifying window.

### Fundamental Pillar Card

- Render the card in the score area beside or under the peer Total Score. It is not a market-regime
  card and does not change the peer score.
- Show 1–10 pillar and total scores only from available facts. Missing facts remain visible in
  completeness and are excluded from the average.
- Place the score explanation and both threshold ends in secondary text beside each displayed
  score. The text is visible without hover and is not larger than the score.
- Keep both cards out of the chart pane. The chart/score separation remains at least 16px, including
  at 390px where the score area stacks below the chart.

## Company Profile and Financial History

- Keep verified listing identity visible. On detail open, show company name, listing symbol,
  exchange, verified sector/industry where available, and market capitalization with currency and
  observation date when that profile evidence is available. Unsupported or unverified profile
  values are explicit.
- Show the latest eight comparable fiscal quarters when available, without a separate quarterly
  action. Preserve the reporting date and actual fiscal-quarter order. A quarterly failure remains
  visible and does not hide the profile, chart, or score.
- Show supported quarterly revenue, net income, diluted EPS, operating cash flow, capital
  expenditures, free cash flow, cash and equivalents, total debt, shareholders' equity, and
  shares outstanding. Do not hide supported facts because a neighboring metric is missing.
- Make supported derived metric definitions, values, units, periods, and status inspectable.
  Reuse established feature 002 formulas for overlapping scorecard metrics; additional ratios are
  descriptive history only and do not enter the score.
- Keep P/E, P/S, EV/EBITDA, and FCF yield optional, dated valuation snapshots; do not place them
  in the quarterly operating series.
- Identify source, reporting currency/scale, fiscal period, reported/derived origin, and
  publication/observation date when known. Distinguish zero, negative, missing, insufficient,
  stale, partial, unresolved identity, and failed acquisition.
- Do not claim that a missing row means the company reported zero. Do not relabel cumulative
  year-to-date cash flow as standalone quarterly cash flow, combine incompatible currencies, or
  present current market value as a historical valuation.

### Enumerated facts and availability

Use one condition for every fact below. `available` requires a verified issuer association, a
finite comparable value, and the context named in [data-model.md](../data-model.md). The other
conditions are `not reported`, `insufficient`, `unavailable`, `unresolved`, `failed`, `stale`,
and `not comparable`. A missing value is never shown as zero. A failure in one fact does not hide
a valid chart, score, profile, or quarterly result from another path.

| Group | Fact | Available only when |
|---|---|---|
| Profile | Company name | Verified association supplies the name. |
| Profile | Listing symbol | Selected verified listing supplies it. |
| Profile | Exchange | Selected verified listing supplies it. |
| Profile | Verified sector | Catalog membership supplies it. Profile sector is not authority. |
| Profile | Verified industry | Catalog membership supplies it. Profile industry is not authority. |
| Profile | Market capitalization | Source supplies value, currency, and observation date. |
| Quarterly | Revenue, net income, diluted EPS | Comparable fiscal-quarter income row exists. |
| Quarterly | Operating cash flow, capital expenditures, free cash flow | Comparable fiscal-quarter cash-flow row exists, or feature 002 derives free cash flow from aligned inputs. |
| Quarterly | Cash and equivalents, total debt, shareholders' equity, shares outstanding | Comparable quarter-end balance-sheet or share-count row exists. |
| Derived | Revenue YoY, diluted EPS YoY | Same fiscal quarter one year earlier exists and the prior value is positive. |
| Derived | Gross, operating, net, and FCF margins | Same-period numerator exists and revenue is positive. |
| Derived | Current ratio, debt-to-equity | Same quarter-end inputs exist and the denominator is positive. |
| Derived | ROCE | Feature 002 has four consecutive EBIT quarters and positive capital employed. |
| Derived | ROE | Existing feature 002/014 evidence supplies it. Do not derive a second ROE. |
| Valuation | P/E, P/S, EV/EBITDA, FCF yield | Optional latest snapshot has compatible source date, currency, and inputs. Not a quarterly series. |

## Responsive and Accessible Behavior

- Preserve the current detail layout and page navigation; do not add a root tab or duplicate
  desktop/mobile controls.
- At 1440 CSS pixels, keep the chart, both scorecards, controls, and financial evidence readable
  without clipping. The chart and score area share no pixels and keep at least a 16px gap, or the
  score area is stacked fully under the chart.
- At 390 CSS pixels, controls remain touch-operable, chart content remains readable, and company
  evidence reflows or stacks without overlapping or page-wide horizontal scrolling. Both scorecards
  are stacked under the chart.
- A wide financial table may scroll inside its own clearly discoverable container. Important
  evidence and statuses must not depend solely on hover or color.
- Browser acceptance covers the affected detail at 1440px and 390px. Automated rendering or
  AppTest assertions alone do not prove responsive usability.
- SC-004 is measured separately with 10 target users unfamiliar with this detail view. Give each
  participant the same scripted task and fixture; pass only if at least 9 complete it correctly
  within 60 seconds without hints.

## Acceptance Cases

| State/action | Expected result |
|---|---|
| Open verified listing from Discovery or Stock Lookup | Selected-range history and the existing peer scorecard are requested/reused without separate chart/score load actions; selected listing and cutoff remain identical. |
| Change the selected stock | The new listing's chart and interval replace the previous stock's chart and interval before display. |
| Verified listing, complete daily history, default range | `6m` selected; price, 50/150-session averages, and aligned volume appear for the same listing/date context. |
| Industry cohort supports the scorecard | Existing scorecard uses the verified industry context and existing formulas. |
| Industry cannot support a score; verified sector can | Scorecard uses and identifies the verified sector context without blending cohorts. |
| Neither peer cohort can support a score | The score failure stays explicit and no score is fabricated. A valid chart, profile, or quarterly result remains visible. |
| Chart, score, profile, or quarterly failure | That failure stays explicit and does not hide a valid result from any of the other three. |
| Rerun, resize, or chart-only range change | Valid chart and score results are reused; a range change requests only missing history and does not reload company research. |
| Each of the six period controls | Visible range updates to the selected period; existing sufficient history is reused and unrelated financial/score results remain unchanged. |
| Short/gapped daily history | Valid series remain visible; only unsupported overlays or evidence are marked insufficient/unavailable. |
| Qualifying consolidation windows | Every qualifying window is labeled by length with its observed bounds and dates; screening uses only the longest checked window. No breakout prediction is made. |
| No qualifying interval versus insufficient history | Distinct visible statuses. |
| Verified company with partial quarterly facts | Available values appear with period, units, source/origin, and status; missing metrics are not zero-filled. |
| Current valuation without a historical point-in-time match | No historical valuation series is shown; the limitation is explicit. |
| Failed or unresolved source/identity check | Actionable failure or identity status appears; no unverified company facts attach to the listing. |
| 390px phone and 1440px desktop | Detail controls and evidence remain accessible without clipping/overlap/page-wide horizontal scroll; any wide table scroll remains local. The chart and both scorecards share no pixels. Side by side requires at least a 16px gap; otherwise the score area stacks fully under the chart. Coverage of either card fails. |
