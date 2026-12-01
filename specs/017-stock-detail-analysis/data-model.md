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
or revalidates the chart, company bundle, metrics, and selected consolidation interval before
display. The previous stock's chart and interval must not remain visible. Ordinary reruns preserve
valid session-local selections for the same listing.

## PeerComparisonEvidence

The scorecard reuses feature 014's existing formulas and availability rules. Its comparison
cohort is derived only from the selected instrument's active, verified catalog membership paths.

| Field | Meaning / invariant |
|---|---|
| `instrument_id`, `listing_id`, `company_id` | The same verified detail identity; no score may be attached to a different listing or issuer. |
| `comparison_level` | `industry` or `sector`, identifying the chosen hierarchy level and score scope; participates in cache and result identity. |
| `comparison_node_id`, `comparison_name` | The active verified catalog node used for the cohort, not a provider profile label; part of comparison identity. |
| `scope`, `membership_as_of`, `analysis_cutoff` | Classification/version, effective membership date, and score observation cutoff; both dates participate in result identity. |
| `eligible_instrument_ids`, `eligible_listing_ids` | Complete eligible instrument/listing bindings used for the calculation; the selected instrument and listing must be members of this verified cohort. |
| `cohort_fingerprint`, `rules_revision`, `observation_basis` | The result fingerprint includes comparison level/node, cutoff, complete eligible cohort identities, and fact fingerprint; the existing formulas/rules revision and evidence basis remain explicit, and incompatible contexts are not reused. |
| `scorecard`, `state`, `reason` | Existing component/metric results and explicit available, insufficient, unavailable, or error state. |
| `fallback_reason` | Why a verified sector cohort was selected: no verified industry cohort or industry evidence insufficiency under the existing valid-peer rules. |

Use the verified industry cohort when its complete Total Score is available. If no verified
industry cohort exists, or the industry result is insufficient because existing valid-peer
evidence rules are not met, evaluate the verified containing sector cohort. Do not fall back to
sector to mask an acquisition/processing error or source/provenance unavailability. Use one
cohort for the whole displayed scorecard; retain existing per-metric and per-block availability
and never splice values from different cohorts. If the selected cohort cannot support a complete
score, expose its state and reason and do not fabricate a numeric result. A sector score uses the
same formulas and rules revision as an industry score, but its comparison level, verified node,
complete cohort, cutoff, and evidence basis distinguish its context and cache identity.

## ContainedListScore

The Discovery contained-stock list owns one `PeerComparisonEvidence` result for its visible member
set. Sector and industry tapes do not use this entity. Stock Lookup does not create it.

| Field | Meaning / invariant |
|---|---|
| `list_identity` | Catalog revision, membership revision, parent scope, and the listing-bound member set. |
| `comparison` | The single industry or sector context selected for the whole list. |
| `member_scores` | Each member's Total Score and state from that one result. No row may carry a different cohort. |
| `history_by_listing` | The chart series already fetched for each row. Detail reuses the matching series. |

Opening a listed stock reuses `member_scores` and `history_by_listing` when listing, cohort,
cutoff, and rules revision match. It does not start a second cohort calculation or a second
history request for covered windows. If fallback is not allowed, every row shares the same
explicit non-score state and row charts remain visible.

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
with the "Price and volume" heading. The price chart and peer scorecard are separate view regions.
They may sit side by side only when they share no pixels and keep at least a 16px gap. Otherwise
the scorecard stacks fully under the chart. About 10% coverage of the scorecard violates that
placement. Discovery list controls are view chrome, not fields of this model. While a current member detail is open, hide the contained-stocks heading, thumbnail period,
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
The chart retains every qualifying window even when a longer checked window fails screening.
Labels describe observed history, never a forecast breakout duration.

The retired `ConsolidationInterval` shape remains readable for old tests only. New stock-detail
and screening callers consume `ConsolidationWindow` results and must not calculate the retired
ADX or BandWidth rule.

## FundamentalPillarCard

This card is detail-only and separate from feature 002's peer Total Score.

| Field | Meaning / invariant |
|---|---|
| `pillars` | Quality, Growth, Cash flow, Stability, Valuation, and Dividends. |
| `components` | The fixed-end facts named by FR-020. A component is absent when its fact is missing or invalid. |
| `score` | Equal-weight mean of available components or pillars, from 1 through 10. |
| `threshold_text` | Secondary text beside every displayed score, including both scale ends. |
| `completeness` | Count of available and unavailable scored facts. |
| `state` | Usable card, or an explicit insufficient/failed card that preserves the rest of detail. |

Lower-is-better facts use the reversed ends in FR-020. Dividend facts are omitted when the
selected source does not already provide them. The card does not change peer-score identity,
revision, or Discovery ordering.

## CompanyProfile

| Field | Meaning / invariant |
|---|---|
| `instrument_id`, `listing_id`, `company_id` | Existing verified association; never resolve identity by symbol/name alone. |
| `company_name`, `symbol`, `exchange` | Profile context reconciled with the selected listing. |
| `sector`, `industry` | Provider/profile context only; not membership authority. |
| `market_capitalization` | Current supported company-size observation, with currency and observation date. |
| `profile_state`, `reason` | Verified/available, partial, unavailable, unresolved, stale, or failed according to the existing company-evidence contract. |
| `source_id`, `observed_at`, `provenance` | Existing evidence-source context; no inferred publication date. |

An unverified or conflicting issuer profile cannot be attached to the selected stock. Missing
market capitalization does not hide verified listing identity. A current profile value must not
be presented as historical market capitalization.

Closed profile facts and the condition that makes each one available:

| Fact | Available when | Otherwise |
|---|---|---|
| Company name | Verified association supplies a name. | Explicit unavailable or unresolved; selected listing identity remains. |
| Listing symbol | The selected verified listing supplies it. | Do not substitute a profile symbol for the selected listing. |
| Exchange | The selected verified listing supplies it. | Explicit unavailable; do not infer it from the company name. |
| Verified sector | Catalog membership supplies the verified sector. | Explicit unavailable. A profile sector is context, not membership authority. |
| Verified industry | Catalog membership supplies the verified industry. | Explicit unavailable. A profile industry is context, not membership authority. |
| Market capitalization | Source supplies a finite value with currency and observation date. | Not reported, unavailable, stale, or failed. Never zero-filled and never shown as historical market capitalization. |

## QuarterlyFinancialBundle

The bundle reuses the existing fundamental request, provider/cache identity, company-evidence
association, and safe partial-failure semantics.

- Request: one verified listing, selected source, quarterly frequency, current or supported
  archived date mode, cutoff, and four-to-eight-quarter window.
- Statements: income, cash flow, and balance sheet, each with its own coverage/error state.
- Profile context: company identity, reporting currency, market capitalization/date, and source
  provenance where available.
- Observations: ordered unique fiscal periods, normalized metric IDs, finite numeric values,
  units/currency/scale, source basis, publication/observation date when known, and reported or
  derived origin.
- A complete bundle can contain absent rows; absent facts are not acquisition failures. Failed,
  empty-unverified, partial, stale, or blocked components retain their existing status and safe
  explanation.

### FinancialObservation

| Field | Meaning / invariant |
|---|---|
| `metric_id` | Stable row identifier from the explicit provider mapping. |
| `period_start`, `period_end`, `fiscal_period` | Actual reported period, including non-calendar fiscal quarters. |
| `basis` | `quarterly`, `annual`, `ytd`, or `unknown`; cumulative figures are not silently converted to standalone quarters. |
| `value`, `unit`, `currency`, `source_scale` | Finite reported or derived value and its original measurement context. |
| `origin`, `input_observation_ids` | `source_supplied` or `derived`; derivations retain their input references. |
| `source_id`, `publication_date`, `observed_at` | Provenance and dated context when known; period end does not become publication date. |
| `state`, `reason` | Available, insufficient, unavailable, not-comparable, stale, error, or existing equivalent state. |

Reported zero and negative values remain numeric facts. Missing values are not replaced with zero;
currencies, scales, fiscal periods, and units are not silently combined. A gap or incompatible
period is not interpolated.

Closed quarterly observations. Each is available only for a comparable fiscal quarter on the
verified issuer when the selected source supplies a finite value with unit, currency or share
count, scale, and period:

| Observation | Available when | Otherwise |
|---|---|---|
| Revenue | Comparable quarterly income row is present. | Not reported. A YTD or annual row is not comparable and is not relabeled as the quarter. |
| Net income | Comparable quarterly income row is present. | Not reported. Zero and negative values remain numeric. |
| Diluted EPS | Comparable quarterly diluted-EPS row is present. | Not reported. Do not derive it from net income and shares in this view. |
| Operating cash flow | Comparable quarterly cash-flow row is present. | Not reported or not comparable when the row is cumulative YTD. |
| Capital expenditures | Comparable quarterly cash-flow row is present. | Not reported or not comparable when the row is cumulative YTD. |
| Free cash flow | Comparable quarterly cash-flow row is present, or feature 002 derives it from aligned operating cash flow and capital expenditures. | Not reported or insufficient. Do not mix periods. |
| Cash and equivalents | Comparable quarter-end balance-sheet row is present. | Not reported. |
| Total debt | Comparable quarter-end balance-sheet row is present. | Not reported. |
| Shareholders' equity | Comparable quarter-end balance-sheet row is present. | Not reported. Zero and negative equity remain numeric. |
| Shares outstanding | Comparable quarter-end share-count row is present. | Not reported. Do not back into it from market capitalization. |

Show at most the latest eight comparable fiscal quarters. A missing row is not an acquisition
failure. An acquisition failure stays failed and does not hide another available observation,
the profile, chart, or score.

## FundamentalMetric

Existing metrics preserve feature 002's definitions and format. The following derived history
uses only aligned reported inputs and keeps its value, formula/definition, period, inputs, and
availability state accessible:

| Metric | Definition / validity |
|---|---|
| Revenue YoY | Current quarter revenue divided by revenue for the same fiscal quarter one year earlier, minus one; prior revenue must be positive. Reuse `sales_yoy` semantics. |
| Diluted EPS YoY | Current diluted EPS divided by same-fiscal-quarter EPS one year earlier, minus one; prior EPS must be positive. Reuse `eps_yoy` semantics. |
| Gross margin | Gross profit divided by revenue; positive revenue required. Reuse feature 002. |
| Operating margin | Operating income divided by revenue; positive revenue required. Reuse feature 002. |
| Net margin | Net income divided by revenue; positive revenue required. |
| FCF margin | Free cash flow divided by revenue; positive revenue and comparable cash-flow period required. Reuse feature 002. |
| ROCE | Reuse feature 002's defined TTM EBIT divided by quarter-end capital employed, requiring four consecutive EBIT quarters and a positive matching denominator. |
| Current ratio | Quarter-end current assets divided by quarter-end current liabilities; positive current liabilities required. |
| Debt-to-equity | Quarter-end total debt divided by shareholders' equity; positive equity required. |

Each derived metric has its own insufficient/unavailable state when an input, denominator, period,
currency, or publication context is missing or incompatible. Available underlying reported facts
remain visible. The view does not reinterpret or change peer scores.

Availability for the closed derived set:

| Metric | Available when | Otherwise |
|---|---|---|
| Revenue YoY | Same fiscal quarter one year earlier has positive revenue. | Insufficient. Current revenue remains visible. |
| Diluted EPS YoY | Same fiscal quarter one year earlier has positive diluted EPS. | Insufficient. Current diluted EPS remains visible. |
| Gross margin | Same-period gross profit and positive revenue. | Insufficient. |
| Operating margin | Same-period operating income and positive revenue. | Insufficient. |
| Net margin | Same-period net income and positive revenue. | Insufficient. Zero or negative net income can still produce a numeric margin when revenue is positive. |
| FCF margin | Same-period free cash flow and positive revenue. | Insufficient. |
| Current ratio | Same quarter-end current assets and positive current liabilities. | Insufficient. |
| Debt-to-equity | Same quarter-end total debt and positive shareholders' equity. | Insufficient. Negative equity is not used as a denominator. |
| ROCE | Feature 002 has four consecutive EBIT quarters and positive capital employed. | Insufficient. This is the invested-capital measure. It does not enter the peer score from this history path. |
| ROE | An existing feature 002/014 observation is supplied. | Insufficient or unavailable with that path's reason. Do not derive a second ROE or blend it with ROCE. |

## ValuationSnapshot

- Optional latest P/E, P/S, EV/EBITDA, or FCF yield.
- Snapshot date, source, currency, required numerator/denominator references, and availability
  reason.
- Display only when source dates and currency are compatible and inputs are available.
- Never create a quarterly valuation history by applying current market value to prior quarters.

## Relationships and State Boundaries

```text
ContainedListScore
  ├── PeerComparisonEvidence
  └── history_by_listing ──> DailyPriceHistory

StockDetailContext
  ├── DailyPriceHistory ──> ChartIndicator[50, 150]
  │                     └──> ConsolidationInterval[0..n]
  ├── PeerComparisonEvidence
  ├── CompanyProfile
  └── QuarterlyFinancialBundle
      ├── FinancialObservation[quarterly statements]
      ├── FundamentalMetric[raw/derived]
      └── ValuationSnapshot[optional latest]
```

- Provider caches identify provider, selected symbol, date window/cutoff, frequency, schema, and
  relevant normalized calculation version. Caches exclude UI selections and user-specific state.
- UI selections use the existing namespaced Streamlit session state and stable listing identity.
- Chart history is listing-scoped. A missing company binding does not empty it.
- Chart, score, profile, and quarterly results have independent status. A failure in any one
  stays explicit and does not hide a valid result from any of the other three.
- Opening a verified detail triggers or reuses chart history, the applicable peer score, company
  profile, and latest quarterly history. Ordinary reruns and resizing do not repeat those
  requests. A range change may request only missing history coverage.
- Profile and quarterly facts require a reviewed issuer association. Missing or failed identity
  leaves those facts unavailable and does not suppress chart or score results.
- Existing targeted refresh, TTL, and error semantics apply. Failures are not cached as success.
- Current live fundamental data is not backdated. Use an existing supported archived snapshot for
  historical context; otherwise show the limitation.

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
