# Contract: Stock Detail and List

## Detail entry and display

- Both Discovery and Find a stock automatically start the selected stock's cash-flow and
  company-context requests on opening detail. No explicit evidence-load button, source
  selector, source approval, or evidence-administration step is required.
- Show independent loading, available, unavailable, identity-limited, and failure states
  for cash flow, business, moat and orders. Explain the affected category and next action.
  A ready category remains visible when another is delayed or fails.
- Cash flow displays the sign interpretation, reported value, basis, period, source,
  retrieval time, and currency or explicit unknown-currency label. Failure or missing data
  means not assessed, never a zero or positive result.
- Business, moat and orders show only attributable provider facts. Unknown publication
  dates and unavailable categories are labeled; no generated claims are substituted.
- No financial score, scorecard, broad financial-metrics panel, or quarterly-history panel
  appears; supporting cash-flow facts remain. Price chart and company-size presentation
  retain their pre-reset behavior.
- Selection changes reject in-flight results for earlier listing, issuer, catalog mapping,
  or request generation. Error or missing company evidence does not block the chart.

## Stock list

Keep the existing five-column layout and the `Total Score` heading. Every stock row displays
`Unavailable` for Total Score, including rows with an old cached score. Do not request
financial data merely to populate that column. Preserve price, volume, ticker/company name,
CAP Type, their existing states, and technical screening behavior.

## Responsiveness

At 1440px and 390px, labels, values, evidence sources and error/retry actions must be
readable and operable without overlapping, clipping, or hover-only disclosure. Allow the
existing discoverable table-local horizontal scrolling where needed; page content itself
must reflow. A controlled browser test must exercise loading, ready, missing, failure and
selection-change states at both widths.
