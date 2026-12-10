# Stock Detail Analysis Data Model

This is an internal presentation and validation model, not a new persistence format or public
service. Reuse typed history and company-evidence outcomes; do not make UI state or chart objects
the source of financial or indicator facts.

## StockDetailContext

| Field | Meaning / invariant |
|---|---|
| `instrument_id`, `listing_id`, `company_id` | Existing stable identities; company identity stays nullable and follows the reviewed issuer-binding rules. |
| `symbol`, `exchange`, `region`, `trading_currency` | Selected verified listing context, not a company-name search result. |
| `provider_id` | The application's selected runtime market-data source. |
| `as_of` | Latest requested completed-session cutoff; future observations are excluded. |
| `visible_range` | One of `1m`, `3m`, `6m`, `12m`, `18m`, or `24m`; default `6m`. |
| `history_fingerprint` | Identifies the applicable listing, provider, cutoff, request window, and normalized history revision. |

The detail view can load only for an eligible selected listing. Changing listing identity clears
or revalidates the chart and company evidence before
display. The previous stock's chart and evidence must not remain visible. Ordinary reruns preserve
valid session-local selections for the same listing.

## Retired Financial Score Models

Peer comparison and list score models are superseded by [021](../021-company-evidence-reset/data-model.md). Matching list-row chart history remains reusable; Total Score is unavailable. The [historical model](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/017-stock-detail-analysis/data-model.md) retains the original definitions.

## DailyPriceHistory

| Field | Meaning / invariant |
|---|---|
| `requested_start`, `requested_end`, `as_of` | Requested coverage and explicit cutoff. The request starts early enough for the visible range and required indicator warm-up. |
| `bars` | Ordered unique completed-session observations for the selected listing only. |
| `requested_on`, `observed_on` | Request and latest actual observation dates; never shift the requested cutoff to hide a gap. |
| `coverage_state`, `reason` | Available, partial, insufficient, unavailable, or failed under the existing history boundary. |
| `provider_id`, `currency`, `price_basis` | Source and comparable adjusted-price/volume basis. |

### DailyBar

- Session date, adjusted open/high/low/close, comparable volume, source/provenance where known.
- All numeric values must be finite. Adjusted prices must be positive; volume must be non-negative.
- Dates must be unique and ordered. Duplicate or incompatible records are validation errors.
- Missing required OHLC or volume is a visible data gap; never infer high/low/open from close.
- A split-comparability or missing-session gap breaks consolidation continuity. No forward-fill.

The visible series is the requested month-based range ending at the latest completed session. The
history may include earlier bars strictly for calculation warm-up; those bars do not expand the
visible chart range.

## ChartIndicator

| Field | Meaning / invariant |
|---|---|
| `indicator_id` | `sma_50` or `sma_150`. |
| `window_sessions` | Exactly 50 or 150 completed daily closes. |
| `values` | Dated rolling simple averages on the same adjusted close basis as displayed price. |
| `state`, `reason` | Available, insufficient, unavailable, or failed; unavailable output is never zero-filled. |

Only observations at or before `as_of` may contribute. Prior observations may seed the first
visible value. If there are insufficient contiguous valid closes, keep valid price/volume visible
and report the relevant moving average as insufficient.

## StockChartPresentation

Derived for the visible stock-detail range only. It is not stored, not a score input, and not the
sector or industry tape contract.

| Field | Meaning / invariant |
|---|---|
| `direction` | `Up` when close is greater than or equal to open; `Down` when close is below open. If open is absent, compare close with the prior close. The first or unchanged session is `Up`, so the view uses only green and red. |
| candle geometry | Draw a wick and body only for a session with finite open, high, low, and close. Never synthesize those fields from close. |
| volume color | Use `direction`. This is session direction, not buyer or seller activity. |
| fallback | A visible range with no complete OHLC session uses the close line and still shows available averages. |

The chart-period selection remains the existing namespaced session value. Its widget is associated
with the "Price and volume" heading. Chart, controls and replacement evidence must not overlap.
Discovery list controls are view chrome, not fields of this model. While a current member detail is open, hide the contained-stocks heading, thumbnail period,
industry caption, any caption beginning with "SOURCE", any caption beginning with "Peer
comparison", and the contained-stock refresh button. Restore them when that selection is cleared.
Breadcrumbs, history load errors, and continuity warnings remain.

## ConsolidationWindow

`industry-range-windows-v1` replaces `quiet-sideways-v1`. A selected stock has six checked
windows, not one latest interval.

| Field | Meaning / invariant |
|---|---|
| `length` | One of `1w`, `1m`, `3m`, `6m`, `1y`, `1.5y`. |
| `start` / `end` | Calendar start through the latest completed session on or before cutoff. |
| `state` | `qualifies`, `does_not_qualify`, or `insufficient`. |
| `range_pct` / `drift_pct` | High-low range and absolute net close change, each as a percent of the window midpoint. |
| `industry_median_range_pct` | Verified-industry median for this same length. Absent when fewer than five member windows are computable. |
| `low` / `high` | Observed adjusted corridor. Present only when the window qualifies. |

A window qualifies only when both percents are at or below that window's industry median. The
selected stock is included in the median when its own window is computable. No sector fallback,
stock-only volatility, fixed percentage, or unobserved session is allowed.

The shared screening flag is true only when the longest window whose state is not
`insufficient` has state `qualifies`. If every window is insufficient, screening is insufficient.
[019](../019-detail-score-reading/spec.md) removes consolidation annotations from the detail chart; the screening results remain technical evidence, never a breakout forecast.

The retired `ConsolidationInterval` shape remains readable for old tests only. Screening callers consume `ConsolidationWindow` results and must not calculate the retired
ADX or BandWidth rule.

## Company Evidence

The former fundamental pillar, broad financial history and valuation models are superseded by [021](../021-company-evidence-reset/data-model.md). Retain verified listing identity and existing company-size behavior; the new evidence model does not authorize identity guessing.

## Relationships and State Boundaries

Listing-scoped chart history supplies the 50/150-session indicators and can be reused from the matching list row. Chart and company-evidence outcomes are independent; an unresolved company binding does not empty a valid chart. Company evidence and generation fencing follow [021](../021-company-evidence-reset/data-model.md). Preserve targeted refresh, failure disclosure and price-source authorization. Range changes request only missing chart coverage, and ordinary reruns reuse valid cached history.

## IndustryTickerBoxLabel

This is a display value, not a stored classification or a new entity.

- Source: the existing `industry_path_label` string, `Sector / Parent / Leaf [node_id]`.
- Visible box: text after the final ` / `, with one trailing ` [node_id]` omitted.
- No slash: the whole title with that same trailing suffix omitted.
- Blank result: if omission would leave the box empty and the title is non-blank, show the title
  with the node-id brackets removed. Do not substitute a parent section.
- Unchanged values: the Industry column, button help, breadcrumbs, sector ticker boxes, the
  stock-detail `Industry:` line, peer-comparison labels, and stored node names.
- The FR-002a rule still hides the industry caption while stock detail is open. This label does
  not restore that caption.
