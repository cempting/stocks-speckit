# Contract: Stock Detail and List

## Detail entry and display

- Both Discovery and Find a stock automatically start the selected stock's cash-flow and
  company-context requests on opening detail. No explicit evidence-load button, source
  selector, source approval, or evidence-administration step is required.
- Show independent loading, available, partial, unavailable, identity-limited, and failure states
  for cash flow, business, moat and orders. Explain the affected category and next action.
  A ready category remains visible when another is delayed or fails.
- When a profile, annual or quarterly request reaches its 10-second execution deadline,
  identify the affected request as timed out and offer a targeted retry. Do not clear
  independent results or imply that a remote provider has stopped processing the request.
  If local stopping is not confirmed within 2 additional seconds, explicitly report the
  cleanup failure; do not imply its capacity is available until the stop is confirmed.
- If all 8 waiting places remain occupied after obsolete queued work is removed, show the
  affected request as busy and offer targeted retry without clearing independent results.
- Cash flow displays the sign interpretation, reported value, basis, period, source,
  retrieval time, and currency or explicit unknown-currency label. Failure or missing data
  means not assessed, never a zero or positive result. When one annual/quarterly request
  fails and the other yields a valid value, label it partial and not confirmed latest;
  offer retry of the failed component without clearing the successful one.
- Business, moat and orders show only attributable provider facts. Unknown publication
  dates and unavailable categories are labeled; no generated claims are substituted.
- No financial score, scorecard, broad financial-metrics panel, or quarterly-history panel
  appears; supporting cash-flow facts remain. Price chart and company-size presentation
  retain their applicable non-score behavior and the company-size rules below.
- Selection changes reject in-flight results for earlier listing, issuer, catalog mapping,
  or request generation. Error or missing company evidence does not block the chart.

## Stock list

Keep the existing five-column layout and the `Total Score` heading. Every stock row displays
`Unavailable` for Total Score, including rows with an old cached score. Do not request
financial data merely to populate that column. Preserve price, volume, ticker/company name,
CAP Type, their existing states, and technical screening behavior.
CAP Type requires an already available finite positive USD market-cap observation bound to
the same verified listing, using 019's thresholds; otherwise it is unavailable. Do not
request or convert data solely for this label.

## Identity review

Automatically accept qualifying independent/provider matches. For missing, failed or
conflicting evidence, show the selected listing, issuer, source references, evidence,
reason and next action; never attach unsupported facts. Let the developer enter a new
independent reference or select an existing one in this screen, capturing the source,
location, asserted exact listing/company relationship, relevant dates and supporting
identifiers or verified domain when available. Do not fetch a reference automatically
from an external source. Offer developer confirmation after
a successfully inspected provider response and an exact-listing reference under
[acquisition](company-evidence-acquisition.md), whether provider identity fields are absent
or present. Do not offer confirmation as a conflict override. Persist valid decisions and
visibly require rechecking when they are invalidated.

## First-startup cutover status

When automatic backup or cleanup fails or cannot safely identify or separate a file,
show an actionable failure and indicate that the app will retry on a later startup.
The new company-evidence workflow remains available without reading old financial data;
do not hide price or identity safety failures. Do not imply cutover or backup succeeded.
See the [cutover contract](cutover.md) for recovery and shared-data safeguards.

## ETF preview

Provide a temporary candidate/industry preview under the
[ETF contract](etf-preview.md), separate from representation approval and publication.
Show the active representation unchanged, available price/performance/holdings and
coverage limitations, including match/nonmatch/unknown holding classifications.

## Responsiveness

At 1440px and 390px, labels, values, evidence sources and error/retry actions must be
readable and operable without overlapping, clipping, or hover-only disclosure. Allow the
existing discoverable table-local horizontal scrolling where needed; page content itself
must reflow. A controlled browser test must exercise loading, ready, missing, failure and
selection-change states at both widths, including identity review and ETF preview.
