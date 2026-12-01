# Feature Specification: Stock Detail Analysis

**Feature Branch**: `017-stock-detail-analysis`

**Created**: 2026-11-12

**Status**: Draft

**Input**: User description: "The stock detail view shall display the stock chart, the 50 MA and the 150 MA. The volume shall be displayed in the same chart as well. Research whether consolidation phases may be detected and highlighted in the chart. The time period of the chart shall be adjustable: 1m, 3m, 6m, 12m, 18m, 24m. The stock detail shall also provide company information (size) and historical data, preferably quarterly (earnings, revenue, cash flow, and further measurable metrics). Research which other metrics are important fundamentals."

## Scope and Existing Feature Ownership

This feature enriches the existing stock detail with a time-adjustable price/volume chart,
consolidation context, company profile, and quarterly financial history. It does not change stock
identity, listing verification, lookup navigation, industry membership, existing score formulas,
or the financial-risk assessment. [015](../015-dedicated-stock-lookup/spec.md) owns lookup and
listing selection; [001](../001-market-leadership-screener/spec.md) owns technical screening, but
its quiet-sideways-v1 consolidation heuristic is retired and replaced by the one new versioned
rule defined by this feature. Screening and the stock-detail chart MUST use that same rule and
MUST NOT keep quiet-sideways-v1 as an alternative. [002](../002-fundamental-grading-layout/spec.md)
owns its eight-metric peer scorecard; [011](../011-company-risk-evidence/spec.md) owns cash-flow
risk warnings and company enrichment; and [014](../014-fundamental-score-evaluation/spec.md) owns
peer-score interpretation. This feature does not replace or recalculate that peer Total Score.
It adds a separate fundamental pillar card on the stock detail and does not add a market-regime
card. It does not redefine the remaining contracts.

### Research Findings

- **Consolidation is detectable as historical evidence, not as a universal fact or forecast.**
  quiet-sideways-v1 is retired. Screening and the stock-detail chart share one new versioned
  rule. It checks six windows ending at the latest completed session: 1 week, 1 month, 3 months,
  6 months, 1 year, and 1.5 years. Month and year windows use the same calendar-span convention
  as the chart ranges; 1 year is 12 months and 1.5 years is 18 months. The 1-week window is the
  available trading sessions in the last 7 calendar days. A window qualifies only when both its
  high-low range and its absolute net close change, each as a percent of that window's midpoint,
  are at or below the verified industry's median high-low range percent for the same length.
  That median is the industry typical range. It is always the limit, even when the stock's own
  history is long. The stock's own volatility and any fixed percent are not used. Every
  qualifying window is shown as a subtle shaded historical interval with its length and observed
  price boundaries. No window is presented as a predicted breakout or as a forecast of how long
  a later move may last. The retired rule remains documented in
  [feature 001](../001-market-leadership-screener/spec.md) and its
  [consolidation contract](../001-market-leadership-screener/contracts/consolidation.md).
- **A balanced fundamental view needs earnings, cash generation, and balance-sheet context.**
  In addition to revenue, net income, and diluted EPS, the proposed quarterly core includes
  operating cash flow, capital expenditures, free cash flow, cash, debt, equity, and shares
  outstanding. Useful derived context includes revenue/EPS growth, gross/operating/net margins,
  FCF margin, current ratio, debt-to-equity, and return on equity or invested capital when the
  underlying facts support comparable calculations. Market capitalization is the primary company
  size measure. Valuation multiples (P/E, P/S, EV/EBITDA, and FCF yield) are useful as dated
  snapshot context, but are not substitutes for quarterly operating history.
- These are evidence for comparison, not stand-alone investment recommendations. The existing
  [fundamental matrix](../002-fundamental-grading-layout/spec.md),
  [company evidence contract](../011-company-risk-evidence/spec.md), and
  [score research](../014-fundamental-score-evaluation/research.md) require metric periods,
  units, provenance, explicit gaps, and separation of peer-relative scores from absolute
  financial condition. Those safeguards also apply here.

## Clarifications

### Session 2026-11-12

- Q: When a user opens a selected stock’s detail, should its chart history and existing peer scorecard load automatically, or should they remain behind explicit load actions? → A: Automatically load the selected listing’s chart history and existing peer scorecard on detail open.
- Q: Should the automatic chart-and-score loading work when a stock detail is opened both from the Discovery stock list and from Stock Lookup, or only from Discovery? → A: It MUST work from both Discovery and Stock Lookup for the same verified listing.
- Q: If a verified stock has no valid peer group or insufficient data for its existing peer scorecard, what should its detail page show? → A: Use its verified industry peer group when available; otherwise use the broader verified sector peer group and identify that context. If neither can support a score, state why and do not fabricate one.
- Q: When should the verified sector cohort be tried, and which industry result states must stop fallback? → A: Try sector when no verified industry cohort exists or the industry result is insufficient under the existing valid-peer evidence rules; do not fall back on acquisition, source/provenance, or processing errors or unavailability.
- Q: How should a sector score remain distinct under feature 014's score contract? → A: Preserve feature 014's formulas and rules revision, identify the verified comparison level and node in its score context, and do not treat scores from different cohorts as directly comparable or reusable.
- Q: How should SC-004 usability be measured? → A: Test 10 target users unfamiliar with this detail view using one scripted task; at least 9 must complete it correctly within 60 seconds.
- Q: When a stock is opened from the stock list or Find a stock, which history should its detail chart use? → A: Use the same verified-listing market history as the list and Find a stock. Do not require a company-evidence binding for the chart.
- Q: When the Discovery stock list is shown, how should each stock's Total Score and chart data be prepared? → A: Calculate one verified cohort when the list opens, show each member's Total Score from that result, and reuse it in detail. Reuse the list's chart history instead of prefetching a second copy.
- Q: When the industry cohort cannot produce an available Total Score, what should the Discovery stock list show? → A: Apply the detail page's fallback rule once to the whole list. When sector fallback is allowed, every row shows that sector Total Score and the list names the sector. Otherwise every row shows the same explicit non-score state.
- Q: When stock detail opens, which company facts must be visible before the user loads financial evidence? → A: Automatically show market capitalization and the full company profile when detail opens.
- Q: When stock detail opens, should the latest quarterly financial history load automatically with the company profile? → A: Load the latest quarterly history automatically with the company profile.

### Session 2026-11-15

- Q: How should stock-detail price and volume be drawn once the price chart is visible? → A: Draw red and green candlesticks when adjusted open, high, and low are present. Color volume red and green for the same down and up sessions. When open is absent, color volume by comparing close with the prior close; the first or unchanged session is green. Do not invent missing open, high, or low from close. Leave sector and industry tape charts unchanged.
- Q: Where does the chart-period control belong? → A: Keep the existing six ranges and session key, and place the control next to the "Price and volume" heading. On a narrow screen it must remain touch-operable and must stack under the heading if a side-by-side row would clip.
- Q: What Discovery chrome remains when a stock detail is open? → A: Keep breadcrumbs, history load errors, and continuity warnings. Hide the contained-stocks heading, thumbnail period, industry caption, any caption beginning with "SOURCE", any caption beginning with "Peer comparison", and the contained-stock refresh button. The page-level Refresh data action remains. Find a stock is not a contained-stock list.
- Q: When a stock is open from Discovery, which list text must be hidden? → A: Hide the contained-stocks heading, thumbnail period, industry caption, any caption beginning with "SOURCE", any caption beginning with "Peer comparison", and the contained-stock refresh button. Keep breadcrumbs, load errors, and continuity warnings.
- Q: Which visible captions must be absent while a Discovery stock detail is open? → A: Any caption beginning with "SOURCE" and any caption beginning with "Peer comparison".
- Q: When a session has close and volume but no open, how should its volume bar be colored? → A: Color it green or red by comparing close with the prior close. The first or unchanged session is green. Do not invent the missing open.

### Session 2026-11-16

- Q: When the price chart and the peer scorecard are shown together, what separation is required so the chart never covers the scorecard? → A: Side by side only with zero shared pixels and at least a 16px gap; otherwise stack the scorecard under the chart.

### Session 2026-11-17

- Q: When the chart, peer score, company profile, or quarterly history fails, must that failure stay visible without hiding a valid result from any of the other three? → A: Any one of the four failures stays explicit and must not hide a valid result from the other three.
- Q: In the industry ticker box, which shortened name should replace the full path? → A: Show only the text after the last " / ", and omit the bracketed node id from the box.
- Q: Should the new consolidation rule replace the shared screening rule or apply only to the stock-detail chart? → A: Replace quiet-sideways-v1 everywhere, including screening, with one new versioned rule.
- Q: Which deterministic price rule should replace quiet-sideways-v1 for both screening and the stock chart? → A: Check 1w, 1m, 3m, 6m, 1y, and 1.5y windows ending at the latest completed session. A window qualifies only when its high-low range and net drift stay within the verified industry's typical range for that same length. Show every qualifying window as history only. Do not show a predicted breakout length, and do not use the stock's own volatility or a fixed percent.
- Q: Which scorecard should the stock detail show? → A: Keep the peer Total Score and add the fundamental pillar card beside it. Do not add the market-regime card.
- Q: How should each reported fact become a 1–10 pillar score? → A: Use a fixed straight-line scale from 1 to 10, with the published ends for each fact. Show the score explanation and those thresholds next to the score, in secondary text.
- Q: When more than one consolidation window qualifies, what should screening show? → A: The stock is consolidating only when the longest checked window qualifies. Shorter passes stay on the chart only.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Read Price, Trend, and Volume Together (Priority: P1)

As an investor reviewing a selected stock, I want one chart to show its price history, 50- and
150-session moving averages, and corresponding volume, so I can assess recent price and trading
activity in context.

**Why this priority**: The chart is the primary requested stock-detail capability and should work
independently of optional consolidation and financial-history evidence.

**Independent Test**: Open a verified stock detail with controlled daily observations, select each
supported period, and verify the displayed price dates, both moving averages, and aligned volume.

**Acceptance Scenarios**:

1. **Given** a stock with sufficient daily price and volume history, **When** its detail opens,
   **Then** one chart view shows red and green candlesticks when open, high, and low are present,
   a 50-session moving average, a 150-session moving average, and red and green volume aligned to
   the same dates. A close-only series remains a line and is not presented as invented candles. A
   session with close and volume but no open has no candle; its volume is green when close is
   greater than or equal to the prior close, red when close is lower, and green when it is the
   first or unchanged session.
2. **Given** the stock chart is displayed, **When** the user selects 1m, 3m, 6m, 12m, 18m, or
   24m from the control next to the "Price and volume" heading, **Then** the visible date range
   changes to that period and the selected period is apparent.
3. **Given** an average has enough preceding data to calculate but its warm-up begins before the
   visible range, **When** the chart opens, **Then** the average is available from the start of
   the visible range without extending the displayed date range.
4. **Given** insufficient history for one or both averages, **When** the chart opens, **Then**
   the unavailable average is identified as insufficient and is not drawn as zero or guessed data.
5. **Given** price or volume history is missing or a request fails, **When** detail is displayed,
   **Then** the gap or failure is explicit and is not presented as complete data. A valid score,
   company profile, or quarterly result remains visible.
6. **Given** a user opens a selected, verified stock listing's detail from the Discovery stock
   list or Stock Lookup (the Find a stock workflow), **When** that listing has market history,
   **Then** the detail chart uses that same verified-listing history without requiring a
   company-evidence binding. The selected-range chart, existing peer scorecard, and company
   profile, and latest quarterly financial history are populated without separate chart, score,
   profile, or quarterly actions.
7. **Given** no verified industry cohort exists or the industry score is insufficient under the
   existing valid-peer evidence rules, **When** the detail opens and a verified sector cohort can
   support a complete score, **Then** the scorecard uses and identifies that sector context
   without mixing percentiles across cohorts.
8. **Given** the industry score acquisition or processing fails or is unavailable because of
   source/provenance limits, **When** the detail opens, **Then** the error or unavailable state is
   shown without a sector fallback that could mask it. A valid chart, company profile, or
   quarterly result remains visible.
9. **Given** the Discovery contained-stock list opens, **When** its one verified cohort result is
   available, **Then** each listed stock shows its Total Score from that result and the list names
   the industry or sector context. **When** sector fallback is allowed, **Then** every row uses
   that same sector result. **When** a listed stock is opened, **Then** detail reuses that result
   and the list's chart history for the same listing and cutoff instead of requesting a second copy.
10. **Given** a stock detail is open from the Discovery contained-stock list, **When** the detail
    is displayed, **Then** breadcrumbs, history load errors, and continuity warnings remain, and
    the contained-stocks heading, thumbnail period, industry caption, any caption beginning with
    "SOURCE", any caption beginning with "Peer comparison", and the contained-stock refresh button
    are absent. Returning to the list
    restores those list controls. Find a stock keeps its own refresh control.
11. **Given** the price chart, peer scorecard, and fundamental pillar card are shown, **When** the
    detail is displayed at 1440px or 390px, **Then** the chart shares no pixels with either card
    and has at least a 16px gap, or both cards are stacked fully under the chart. Coverage of any
    part of either card fails.
12. **Given** an industry title is `Technology / Semiconductors / Semiconductor Equipment [semi]`,
    **When** the Discovery industry tape shows that industry ticker box, **Then** the box shows
    `Semiconductor Equipment` and does not show the earlier sections or `[semi]`. The button help
    text and breadcrumbs still show the full path and node id.

### User Story 2 - Identify a Consolidation Interval (Priority: P2)

As an investor examining a stock chart, I want eligible consolidation intervals highlighted with
their price corridor, so I can recognize historical sideways periods without mistaking them for
predictions.

**Why this priority**: The interval annotation adds useful technical context but is secondary to
the basic price, moving-average, and volume chart.

**Independent Test**: Use controlled stock and verified-industry history and verify each of the
six window results, including length, dates, bounds, and evidence status, against the one new
versioned detector used by both screening and the chart.

**Acceptance Scenarios**:

1. **Given** a window's range and net drift are within the verified industry's median range for
   that length, **When** the detail chart opens, **Then** that window is subtly highlighted with
   its length, observed price boundaries, dates, and duration beside or below the chart.
2. **Given** more than one of the six windows qualifies, **When** the chart opens, **Then** every
   qualifying window is shown and identified by its length. Overlap is allowed.
3. **Given** the industry median exists and no window qualifies, **When** consolidation context is
   shown, **Then** the state is "none detected". **Given** the verified industry median cannot be
   computed, **Then** the state is "insufficient evidence". These states remain distinguishable.
4. **Given** a window is highlighted, **When** the user interprets it, **Then** it is historical
   evidence only and does not state or imply a breakout or how long a later move may last.

### User Story 3 - Understand Company Size and Financial History (Priority: P1)

As an investor assessing a stock's business and financial condition, I want its size and recent
quarterly financial evidence in the stock detail, so I can compare operating results, cash
generation, and balance-sheet position over time.

**Why this priority**: Financial history and company size are explicit parts of the requested
detail view and provide value independently of the technical chart.

**Independent Test**: Open controlled company data containing multiple quarters, missing values,
and reported versus derived metrics; verify company identity, size, quarter ordering, values,
periods, units, and explicit data limitations.

**Acceptance Scenarios**:

1. **Given** a verified stock detail opens, **When** company profile data is available, **Then**
   the company name, selected listing symbol, verified sector/industry when available, and market
   capitalization with its currency and observation date are visible without a separate profile-load
   action. Unsupported profile values are explicit and are not left unloaded.
2. **Given** a verified stock detail opens and quarterly financial history is available, **When**
   the detail is displayed, **Then** the latest eight quarters load without a separate action and
   include revenue, net income,
   diluted EPS, operating cash flow, capital expenditures, and free cash flow.
3. **Given** balance-sheet history is available, **When** the user views fundamentals, **Then**
   cash and equivalents, total debt, shareholders' equity, and shares outstanding are shown for
   their reported quarter-end periods when available.
4. **Given** compatible underlying facts exist, **When** derived context is displayed, **Then**
   supported revenue and EPS growth, gross/operating/net margins, FCF margin, current ratio,
   debt-to-equity, and return-on-equity or invested-capital measures are labeled and traceable to
   their period and inputs.
5. **Given** reliable market and financial inputs exist, **When** valuation context is displayed,
   **Then** supported P/E, P/S, EV/EBITDA, or FCF-yield values are marked as dated snapshots and
   are not represented as quarterly operating metrics.
6. **Given** a financial value is missing, reported as zero, negative, or derived, **When** it is
   displayed, **Then** those states remain distinguishable and the value is not imputed or
   described as missing solely because it is non-positive.

### User Story 4 - Read the Peer Score and Fundamental Pillars Together (Priority: P1)

As an investor opening a stock detail, I want the existing peer Total Score and a separate
fundamental pillar card, so I can see how the stock compares with its peers and how its own
reported fundamentals score, without treating those as the same result.

**Why this priority**: The peer score is already part of stock detail. The added card is a
requested improvement and must not replace that score or become a market-regime card.

**Independent Test**: Open a stock with a valid peer Total Score and partial reported facts.
Confirm both cards are visible, the peer score is unchanged, and the pillar card shows only the
six named pillars with missing facts excluded.

**Acceptance Scenarios**:

1. **Given** a stock detail opens, **When** the peer score and pillar card are available, **Then**
   both are shown. The peer card remains the industry-first Total Score. The pillar card shows
   Quality, Growth, Cash flow, Stability, Valuation, and Dividends.
2. **Given** a pillar fact is missing, **When** the pillar card is shown, **Then** that fact is
   excluded from the average and the card shows completeness. The missing fact is not imputed,
   and the peer Total Score is unchanged. Each shown score has its explanation and threshold ends
   in secondary text beside it.
3. **Given** the pillar card fails or is unavailable, **When** the detail is shown, **Then** that
   failure stays explicit and does not hide a valid chart, peer score, profile, or quarterly
   result. A failure in one of those four does not hide a valid pillar card.
4. **Given** the stock detail is open, **When** the user looks for a market-regime card, **Then**
   none is shown.

## Edge Cases

- A session has close and volume but no open; no candle is invented, and that volume bar is green
  or red by comparison with the prior close. The first or unchanged session is green.
- A stock has fewer than 150 prior completed trading sessions, a recent listing, or a gap in
  history; the chart still shows available prices and volume while identifying unavailable
  averages or consolidation evidence.
- The selected period begins before the stock's first available observation; the actual coverage
  start is disclosed rather than filled with invented history.
- Price history is available but volume is missing or incomparable; the chart identifies the
  volume gap without suppressing valid price data.
- The stock has no verified sector/industry, company profile, or market capitalization; available
  stock identity remains visible and missing profile values are explicit.
- Quarterly sources provide year-to-date cash-flow figures, restatements, inconsistent currencies,
  or non-calendar fiscal quarters; values retain the reported basis or are marked unavailable
  rather than mislabeled as comparable standalone quarters.
- A ratio's denominator is zero, negative, missing, or not comparable; that ratio is unavailable
  with a reason while its valid underlying reported metrics remain visible.
- A data source fails, returns partial history, or provides stale evidence; the user sees the
  affected data status and an actionable limitation, not a success-shaped empty value.
- Screening and the stock chart evaluate the same listing, cutoff, and six window lengths. They
  must not disagree because one still uses quiet-sideways-v1, a fixed percent, or the stock's own
  volatility. A stock with no verified industry median is insufficient evidence, not a pass.
- A stock is quieter than its own past but wider than its verified industry's median range for
  that length. That window does not qualify. A stock that is wide versus its own past but within
  the industry median can qualify. No predicted breakout length is shown.
- A one-month window qualifies and the longest checked window does not. The chart shows the
  one-month window. Screening does not mark the stock consolidating.
- A verified listing has market history but no company-profile evidence; the detail chart still
  uses that verified-listing history, and missing profile values, including market capitalization,
  are explicit rather than omitted.
- Any one of the chart, peer score, company profile, or quarterly history fails; that failure
  stays explicit, and a valid result from any of the other three remains visible.
- The contained-stock list has no available industry Total Score, but sector fallback is allowed;
  every row shows the same sector Total Score and the list names that sector. When fallback is not
  allowed, every row shows the same explicit non-score state, the row charts remain visible, and
  opening a listed stock does not repeat the failed request as a successful score.
- On a narrow viewport, chart controls and company/financial evidence remain usable without
  page-wide horizontal scrolling; charts may resize and financial tables may scroll within their
  own clearly discoverable container.
- The price chart covers about 10% of the peer scorecard or the fundamental pillar card. That
  layout fails. The chart and the score area share no pixels and keep at least a 16px gap, or
  both cards stack fully under the chart. The pillar card does not replace the peer score.
- The pillar card lacks a reported fact. That fact is excluded and completeness shows the gap.
  The peer Total Score is not changed, and no market-regime card appears.
- An industry title has no " / "; the industry ticker box shows that title with the bracketed
  node id removed. If removing the node id would leave the box blank, the box shows the title
  without the node id's brackets rather than an empty label. Sector ticker boxes, the
  stock-detail Industry line, and peer-comparison labels keep their existing text.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The existing stock detail MUST show one price chart with price history, daily volume
  aligned to the same dates, a 50-session simple moving average, and a 150-session simple moving
  average when the required observations are available. When adjusted open, high, and low are
  present, price MUST be a candlestick: green when close is greater than or equal to open, and red
  otherwise. Volume MUST use those same red and green session colors and MUST NOT be labeled as
  buyer or seller activity. When open is absent, volume MUST be green when close is greater than
  or equal to the prior close, red when close is lower, and green for the first or unchanged
  session. Missing open, high, or low MUST NOT be inferred from close. Sector and
  industry tape charts MUST keep their existing line presentation.
- **FR-002**: The chart MUST offer exactly these visible date-range choices: 1m, 3m, 6m, 12m, 18m,
  and 24m. The initial selection MUST be 6m. The control MUST sit next to the "Price and volume"
  heading and remain touch-operable at phone width, stacking under the heading if necessary.
- **FR-002a**: While a Discovery stock detail is open, breadcrumbs, history load errors, and
  continuity warnings MUST remain. The contained-stocks heading, thumbnail period, industry
  caption, any caption beginning with "SOURCE", any caption beginning with "Peer comparison", and
  the contained-stock refresh button
  MUST NOT be shown. Returning to the list MUST restore those list controls. The page-level data
  refresh action MUST remain available. Find a stock is not a contained-stock list and MUST keep
  its own refresh control.
- **FR-002b**: The Discovery industry ticker box MUST show only the text after the final
  " / " in the industry title, with a trailing bracketed node id omitted. A title with no
  " / " MUST show that title with the bracketed node id omitted. The box MUST NOT be blank when
  a non-blank title remains after that omission. The button help text and breadcrumbs MUST keep
  the full path and node id. This shortening MUST NOT change sector ticker boxes, the
  stock-detail Industry line, peer-comparison labels, stored classification names, or the
  FR-002a rule that hides the industry caption while a stock detail is open.
- **FR-003**: The averages MUST use completed daily observations and the same adjusted-price basis
  as the displayed stock-price history. Sufficient pre-range observations MUST be used for
  average warm-up without expanding the selected visible range.
- **FR-004**: The chart MUST distinguish unavailable or insufficient price, moving-average, and
  volume data from a valid zero value, a period with no observations, and a failed request.
- **FR-005**: Screening and the stock detail MUST use one new versioned consolidation detector
  that replaces quiet-sideways-v1 everywhere. They MUST NOT keep quiet-sideways-v1, a fixed
  percent cap, the stock's own volatility, or a second chart-only rule. The detector MUST check
  six windows ending at the latest completed session: 1 week, 1 month, 3 months, 6 months,
  1 year, and 1.5 years. The 1-year and 1.5-year windows are 12 and 18 calendar months. Month,
  year, and week windows use available trading sessions in that calendar span, not a fixed
  session count. A window qualifies only when its high-low range and its absolute net close
  change, each as a percent of the window midpoint, are at or below the verified industry's
  median high-low range percent for that same length. That industry median is always the limit.
  The median MUST use completed sessions of the verified industry cohort ending no later than
  the cutoff. If the stock has no verified industry, or that median cannot be computed under the
  existing minimum valid-peer evidence rules, the window is insufficient evidence and MUST NOT
  fall back to the stock, the sector, or a fixed percent. The chart MUST show every qualifying
  window as a subtle shaded historical interval with its length and observed boundaries. It MUST
  NOT show one window only, hide overlap, or present a predicted breakout length. Screening MUST
  report the same pass or fail for each window. Screening MUST call the stock consolidating only
  when the longest window that can be checked qualifies. A shorter qualifying window MUST remain
  on the chart and MUST NOT by itself set that screening flag. If no window can be checked, the
  screening state is insufficient evidence, not a pass. If the longest checked window fails, the
  screening state is none detected even when a shorter window passes. For the same listing,
  cutoff, and window length, screening and the chart MUST agree on that window. "None detected"
  and "insufficient evidence" MUST remain distinct.
- **FR-006**: An interval annotation MUST present its observed time span and price corridor, with
  duration and detection limitations available beside or below the chart. It MUST NOT be presented
  as a forecast, guaranteed breakout, or investment instruction.
- **FR-007**: The chart MUST identify the stock, selected date range, observation dates, and
  available-data coverage. Changing the selected stock MUST NOT leave another stock's chart or
  interval annotation visible.
- **FR-008**: Opening a verified stock detail MUST request or reuse the company profile without a
  separate profile-load action. The profile MUST show the verified company name and selected listing
  identity, verified sector/industry where available, and market capitalization with currency and
  observation date. Unsupported profile data MUST remain explicitly unavailable. A profile failure
  MUST remain explicit and MUST NOT hide a valid chart, score, or quarterly result.
- **FR-009**: Opening a verified stock detail MUST request or reuse the latest quarterly financial
  history without a separate quarterly-load action. The view MUST show the latest eight quarters
  when available and include reported revenue, net income, diluted EPS, operating cash flow,
  capital expenditures, free cash flow, cash and equivalents, total debt, shareholders' equity, and
  shares outstanding when the selected source provides comparable observations. A quarterly failure
  MUST remain explicit and MUST NOT hide a valid chart, score, or company profile. A profile-field
  failure for the same verified issuer MUST NOT hide that issuer's valid quarterly observations. Failed issuer-identity
  verification MUST NOT attach another issuer's quarters.
- **FR-010**: Derived fundamental context MUST include supported revenue and diluted-EPS growth,
  gross/operating/net margins, FCF margin, current ratio, debt-to-equity, and return on equity or
  invested capital. A derived metric MUST identify its applicable period and MUST remain
  unavailable when its inputs or calculation basis are insufficient.
- **FR-011**: Supported P/E, P/S, EV/EBITDA, and FCF-yield values MAY be displayed as latest
  valuation context only when inputs are date- and currency-compatible; they MUST be distinguished
  from quarterly reported facts.
- **FR-012**: Each reported or derived financial observation MUST identify its fiscal period,
  currency or unit, reported/derived status, and source/date context when known. Cumulative,
  restated, incompatible, or incomplete observations MUST NOT be silently labeled as comparable
  standalone quarters.
- **FR-013**: Missing, zero, negative, stale, partial, and failed financial evidence MUST remain
  distinguishable. Missing values MUST NOT be zero-filled, and a failed request MUST NOT be
  presented as successful retrieval.
- **FR-014**: This feature MUST preserve the existing peer scorecard, peer-score formulas,
  cash-flow warning semantics, verified identity rules, and stock-detail navigation owned by
  features 001, 002, 011, 014, and 015. The added fundamental pillar card MUST NOT change those
  formulas or replace that scorecard.
- **FR-015**: The stock detail MUST remain usable at desktop and phone widths. The price chart
  and the score area MAY sit side by side only when they share no pixels and have at least a 16px
  gap. The score area contains the peer scorecard and the fundamental pillar card. If that
  separation cannot be kept, both cards MUST stack fully under the chart. Coverage of any part of
  either card, including about 10%, is a failure. Essential chart controls and
  financial context MUST be accessible without hover; any horizontally scrollable data table MUST
  scroll within its own discoverable region.
- **FR-016**: Market and financial observations MUST come from the application's currently selected
  permitted data source. The feature MUST disclose unavailable coverage or source limitations and
  MUST NOT silently substitute another provider.
- **FR-017**: Opening an explicitly selected, verified stock detail MUST request or reuse sufficient
  daily history for the selected chart range and required warm-up, and MUST populate the existing
  peer scorecard for its applicable comparison context without a separate chart or score load
  action, whether opened from the Discovery stock list or Stock Lookup (the Find a stock
  workflow). Both entry paths MUST use the same verified-listing market-history authority and the
  same listing identity and cutoff. A missing company-evidence or issuer-continuity binding MUST
  NOT block or empty that chart history. The company profile, including market capitalization, loads
  with detail under FR-008 and does not require that binding to attempt display. A missing binding
  or profile failure MUST remain explicit and MUST NOT hide a valid chart, score, or quarterly
  result. A chart failure MUST remain explicit and MUST NOT hide a valid score, profile, or
  quarterly result. A score failure MUST remain explicit and MUST NOT hide a valid chart, profile,
  or quarterly result. Rerenders and resizing MUST reuse valid cached history, profile, and
  quarterly results. The latest quarterly history loads with detail under FR-009. A quarterly
  failure MUST remain explicit and MUST NOT hide a valid chart, score, profile, or fundamental
  pillar result. The fundamental pillar card loads with detail and does not require a separate
  load action. Its failure MUST remain explicit and MUST NOT hide a valid chart, peer score,
  profile, or quarterly result.
- **FR-018**: The existing peer scorecard MUST use the selected stock's complete verified industry
  cohort when it produces an available Total Score under feature 014's rules. If no verified
  industry cohort exists, or its result is insufficient because the existing minimum valid-peer
  evidence rules are not met, the scorecard MUST try the complete verified sector cohort. It MUST
  NOT use sector fallback to hide an acquisition/processing error or source/provenance
  unavailability. A sector score MUST use the unchanged feature-014 metrics, thresholds, component
  rules, and Total Score formula, and MUST identify its verified comparison level and node as a
  distinct cohort context. Results from different comparison levels/nodes, cohorts, cutoffs,
  evidence bases, or rules revisions MUST NOT be reused or presented as directly comparable. The
  scorecard MUST use one cohort only and MUST NOT combine industry and sector percentiles. If the
  selected cohort cannot produce an available Total Score, the detail MUST
  show its insufficient/unavailable/error state and reason; it MUST NOT invent a score or use an
  unverified comparison group.
- **FR-019**: When the Discovery contained-stock list opens, the application MUST calculate one
  verified peer-cohort result for that list and show each listed stock's Total Score from that
  result. It MUST apply the FR-018 industry-first and sector-fallback rule once to the whole list,
  not once per row, and MUST name the industry or sector context used. It MUST NOT make a separate
  score request for each row or mix cohorts across rows. If fallback is not allowed or the selected
  cohort has no available Total Score, every row MUST show the same explicit insufficient,
  unavailable, or error state without hiding the row's chart. Opening a listed stock MUST reuse
  the list result when the listing, cohort, cutoff, and rules revision match, and MUST reuse that
  stock's list chart history instead of prefetching a second copy. Sector and industry tapes are
  not stock-score lists. Stock Lookup has no multi-stock score list; its opened detail calculates
  or reuses one cohort result for the selected listing only.
- **FR-020**: The stock detail MUST show a fundamental pillar card beside the peer Total Score.
  It MUST NOT replace that score, blend with it, or use its industry or sector percentiles. It
  MUST NOT show a market-regime card. The pillar card MUST show Quality, Growth, Cash flow,
  Stability, Valuation, and Dividends. Each pillar is the equal-weight average of its available
  component scores. The overall pillar score is the equal-weight average of the available
  pillars. A missing component is excluded and counted in completeness; it MUST NOT be imputed.
  If no component in a pillar is available, that pillar is unavailable and excluded from the
  overall average. If no pillar is available, the card shows an explicit unavailable state and
  does not invent a score. Components MUST use facts this feature already allows: margins,
  return on equity or invested capital, revenue and EPS growth, free-cash-flow margin, the sign
  of free and operating cash flow, current ratio, debt-to-equity, and the dated valuation
  snapshots P/E, P/S, EV/EBITDA, and FCF yield. Dividend yield and payout are included only when
  the selected source provides them. The card is stock-detail only and MUST NOT be added to the
  Discovery contained-stock list. Displayed scores use a 1–10 scale where 10 is best. Each score
  is a straight line between a fixed low end and high end. A value at or beyond an end stays at
  1 or 10. These ends score 1 and 10: gross margin 0% and 70%; operating margin 0% and 30%; net
  margin 0% and 20%; return on equity or invested capital 0% and 30%; revenue growth and EPS
  growth −10% and 35%; free-cash-flow margin −10% and 25%; current ratio 0.6 and 2.5; FCF yield
  0% and 8%; dividend yield 0% and 6%. These ends are reversed because lower is better:
  debt-to-equity 2.0 scores 1 and 0.2 scores 10; P/E 55 scores 1 and 8 scores 10; P/S 10 scores
  1 and 1 scores 10; EV/EBITDA 30 scores 1 and 8 scores 10; payout ratio 90% scores 1 and 25%
  scores 10. Positive free or operating cash flow scores 10, and a non-positive reported value
  scores 1. Debt-to-equity uses a ratio, not a percent. Each displayed score MUST have its
  explanation and threshold ends in secondary text next to that score. That text MUST be visible
  without hover or a separate page, and it MUST NOT be larger or more prominent than the score.

### Key Entities

- **Stock Detail Context**: The verified selected company/listing and the date range currently
  under review.
- **Daily Market Observation**: A dated adjusted price and comparable volume observation for a
  verified listing. The Discovery stock list, Stock Lookup, and stock detail use the same
  observation set for that listing and cutoff.
- **Moving Average**: A 50- or 150-session simple average tied to the selected stock's daily
  observations and visible chart range.
- **Consolidation Window**: One of six lengths ending at the latest completed session, with its
  observed price corridor, net drift, verified-industry median range, cutoff, and evidence status.
- **Company Profile**: The verified company identity and dated size and classification facts.
- **Quarterly Financial Observation**: A reported or derived company fact with fiscal period,
  value, unit/currency, source, and availability status.
- **Fundamental Metric**: A comparable raw or derived measure whose formula inputs, period, and
  evidence status are identifiable.
- **Fundamental Pillar Card**: A stock-detail card with six pillars, an equal-weight overall
  score, completeness, and the fixed threshold ends shown in secondary text next to each score.
  It is not the peer Total Score and not a market-regime card.
- **Peer Comparison Context**: The complete verified industry or sector cohort used by the
  existing scorecard, including its comparison level/node, cohort identity, cutoff, rules
  revision, and score availability.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In all supported-history test cases, users can select each of the six specified
  periods and see the requested range reflected in the chart without changing the selected stock.
- **SC-002**: In all chart test cases with sufficient data, price, both moving averages, and
  volume use the same selected stock and date context; insufficient series are explicitly
  identified rather than fabricated.
- **SC-003**: In all financial-history test cases, every displayed quarterly observation has an
  identifiable period and unit/currency, and 100% of missing, zero, negative, and failed states
  are represented distinctly.
- **SC-004**: In a scripted usability test, at least 9 of 10 participants who self-report
  reviewing stock charts or fundamentals in the past year and have not used this detail view
  before MUST, within 60 seconds and without hints, locate the market capitalization, revenue, and
  operating cash flow displayed on detail open for a specified quarter, and the displayed consolidation
  status; they MUST correctly distinguish an explicitly missing value from zero and a historical
  consolidation annotation from a forecast.
- **SC-005**: Users can complete the chart and financial-history review at both 1440px and 390px
  viewport widths without clipped essential controls, overlapping content, or page-wide
  horizontal scrolling. At both widths the price chart shares no pixels with the peer scorecard
  or the fundamental pillar card. When they are side by side, the gap is at least 16px. When that
  gap cannot be kept, both cards are stacked fully under the chart. Coverage of any part of
  either card, including about 10%, fails.
- **SC-006**: In controlled tests, opening a stock detail through either Discovery or Stock Lookup
  displays its available chart and scorecard without a separate chart/score load action; the
  scorecard identifies the industry group or sector fallback, or gives an explicit reason when
  neither can support scoring. A failure in any one of the chart, score, profile, or quarterly
  paths remains visible and does not hide a valid result from any of the other three.
- **SC-007**: In controlled tests, opening a Discovery contained-stock list performs one cohort
  calculation under the FR-018 fallback rule, shows each stock's Total Score from that industry or
  named sector result, or shows the same explicit non-score state when fallback is not allowed.
  Opening a listed stock does not repeat that calculation or that stock's chart-history request
  for the same listing, cohort, cutoff, and rules revision.
- **SC-008**: In controlled industry-tape cases, every industry ticker box shows only the text
  after the final " / ", or the whole title when no " / " is present, and omits the bracketed
  node id. The same cases still expose the full path and node id in the button help text and
  breadcrumbs. A box is not accepted when it shows an ancestor section, the node id, or a blank
  label for a non-blank title.
- **SC-009**: In controlled cases, screening and the chart agree on all six window results for the
  same listing and cutoff. Every qualifying window is shown with its length and corridor. Screening
  marks the stock consolidating only when the longest checked window qualifies. A shorter pass
  does not set that flag. A predicted breakout length is absent. A fixed-percent rule and the
  stock's own volatility are not used. Missing industry-median evidence is insufficient evidence,
  not a pass.
- **SC-010**: In controlled stock-detail cases, the peer Total Score and the six-pillar card are
  both shown when available. The peer score still identifies its industry or sector cohort. The
  pillar card does not use that cohort, does not impute a missing fact, and does not show a
  market-regime card. Each shown pillar score matches the fixed 1–10 ends, and those ends are
  visible in secondary text next to the score. A failure of either card leaves the other visible.

## Assumptions

- The initial supported stock universe and listing verification are the same as the existing
  application; this feature does not add markets or unverified listings.
- Six months is the default chart range. Each month-based range represents the available trading
  observations ending at the latest completed session, not a fixed number of trading days.
- The chart uses daily completed price and volume observations. Moving averages use the established
  50- and 150-session simple-average definitions, with earlier observations fetched as needed for
  warm-up.
- Quarterly fundamentals default to the latest eight comparable fiscal quarters and load with
  stock detail. Shorter coverage remains useful when shown with explicit dates and limitations.
- Market capitalization is the primary company-size measure. Valuation multiples are supplemental
  snapshots and are shown only when their inputs and dates are sufficiently comparable.
- Existing feature contracts and the single selected financial-data source govern calculations,
  availability, freshness, caching, permissions, and source failures. Chart history follows the
  verified listing. Company profile and quarterly history load on detail open and stay explicit
  when unavailable. A failure in any one of the chart, score, profile, or quarterly paths stays
  explicit and does not hide a valid result from any of the other three.
- The view provides historical research evidence, not personalized investment advice or a
  prediction of future performance.
- Shortening the industry ticker box changes only that visible label. It does not rename the
  classification, change membership, or remove the full path from breadcrumbs or button help.
- A reused list score or chart is valid only for the same listing, cohort, cutoff, and rules
  revision. A changed list or cutoff requires a new result rather than displaying another context's
  score or chart.
- quiet-sideways-v1 is retired for both screening and stock detail. One new versioned rule
  replaces it. The rule is the six calendar windows limited by the verified industry's median
  range for that length. The two surfaces must not use different consolidation definitions.
- The stock detail keeps the peer Total Score and adds a separate six-pillar fundamental card.
  It does not add a market-regime card or change the peer-score formula.
