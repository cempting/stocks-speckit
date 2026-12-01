# Data Model: Detail Company Score Reading

**Date**: 2026-11-18

**Spec**: [spec.md](spec.md)

This model describes a derived reading and the retrieval-state additions of the 2026-11-23
amendment. It does not revise the peer score. Daily chart observations and the Discovery list
Total Score keep their feature 017 and feature 014 identities.

## Company Score Reading

The reading for one verified listing and its financial as-of period when established.

| Field | Required | Rule |
|---|---|---|
| Listing identity | Yes | The selected verified listing. Changing listing clears this reading before display. |
| Company name and symbol | Yes | Taken from the existing detail identity. Not a new catalog field. |
| As-of period | Yes when established | Latest fiscal period represented by the attached facts; otherwise display "financial period unavailable" without inferring a period. |
| State | Yes | `available`, `unavailable`, or `error`. |
| Reason | Yes when not available | Explicit insufficiency or failure text. Never a blank success. |
| Exact earned points | Yes when available | Sum of exact component points across counted pillars. Not rounded. |
| Counted budget | Yes when available | Sum of nominal budgets of counted pillars. Integer. |
| Displayed earned points | Yes when available | Exact earned points rounded half up to an integer. |
| Score | Yes when available | `round_half_up(100 * exact_earned / counted_budget)`, integer 0–100. |
| Label | Yes when available | Weak, Mixed, Good, or Strong from the exact earned share. |
| Statement | Yes when available | "{displayed earned} of {counted} counted points = Company score {score}". |
| Non-advisory sentence | Yes when available | Names strongest and weakest counted pillars, including ties, and says the reading is not a recommendation. |
| Pillars | Yes | All seven pillars, including not-counted ones. |
| History | Yes | Zero to five score history points. Absence of a change is explicit. |
| Current multiple provenance | When used | Label `retrieved-current`, retain actual retrieval time, and disclose an unknown observation date; do not infer it from retrieval. |

**Validation**:

- If no pillar is counted, state is `unavailable`, score is absent, and the value 0 is not shown as
  the score.
- `error` is reserved for a failed evidence load or an unexpected scoring failure. It is not used
  for missing facts.
- The reading is not stored in the Discovery list cohort session result.

## Score Pillar

| Field | Required | Rule |
|---|---|---|
| Name | Yes | Quality, Growth, Cash flow, Stability, Valuation, Ownership, or Dividends. |
| Nominal budget | Yes | 30, 20, 10, 10, 10, 15, or 10, in that name order. |
| State | Yes | `counted` or `not_counted`. |
| Exact earned points | Yes when counted | Sum of exact component points. At most the nominal budget. |
| Displayed earned points | Yes when counted | Exact earned points rounded half up. |
| Label | Yes when counted | Same bands as the overall score, using exact earned divided by nominal budget. |
| Defined fact count | Yes | Count of components defined for that pillar. |
| Available fact count | Yes | Count of scored components. Completeness displays both counts. |
| Components | Yes | Defined components, scored or excluded. |

**Validation**:

- `not_counted` pillars have no earned points and are omitted from the reading's counted budget.
- A counted pillar has at least one scored component.
- Displayed completeness remains visible beside the pillar points.

## Score Component

| Field | Required | Rule |
|---|---|---|
| Key and label | Yes | Stable fact key and plain-language label. |
| State | Yes | `scored`, `missing`, `not_meaningful`, or `reported_zero`. |
| Value and unit | Yes when scored or reported zero | The reported or derived fact. A reported zero is not `missing`. |
| Period or observation provenance | Yes when scored or reported zero | Use the fiscal period or dated observation when established. For a retrieved-current multiple, show retrieval time and any known observation date, or state that the observation date is unknown. |
| Scoring ends | Yes when defined | The spec ends, including reversed ends where lower is better. |
| Exact points | Yes when scored | Straight line from 0 at the low end to the component budget at the high end, clamped at the ends. |
| Component budget | Yes when scored | Pillar nominal budget divided by the number of scored components in that pillar. |
| Recent values | No | Up to eight accepted quarterly values, oldest to newest. Not imputed. |

**Component sets**:

- Quality: gross margin, operating margin, net margin, and return on equity or else return on
  invested capital.
- Growth: revenue growth, diluted-EPS growth, and EPS consistency.
- Cash flow: free-cash-flow margin and one cash-flow sign.
- Stability: debt-to-equity, current ratio, and interest cover.
- Valuation: price-to-earnings, price-to-sales, enterprise-value-to-EBITDA, and free-cash-flow
  yield.
- Ownership: insider ownership percent.
- Dividends: dividend yield and payout.

**Validation**:

- `missing` and `not_meaningful` components contribute no points and do not reduce the pillar
  budget.
- Price-to-earnings is `not_meaningful` when earnings are missing or non-positive.
- EPS consistency is `missing` when fewer than four comparable year-over-year diluted-EPS pairs
  exist. It is not feature 002's positive-EPS count.
- The cash-flow sign uses free cash flow when present and otherwise operating cash flow.
- Ownership and interest cover are `missing` when the loaded bundle has no such fact.
- Dividends are `not_counted` for an explicit non-payer or when neither eligible dividend yield
  nor eligible payout is positive. Otherwise eligible components are scored, including a
  reported zero yield alongside a positive payout.

## Score History Point

| Field | Required | Rule |
|---|---|---|
| Fiscal period | Yes | A quarter represented in the accepted evidence bundle. |
| Score | Yes | Same scoring rules, using only facts known for that period. |
| Counted budget | Yes | May differ from the current reading when a pillar was not countable then. |
| Valuation counted | Yes | False unless a valuation observation is dated on or before that period end and available by the cutoff. |

**Validation**:

- At most five points, oldest to newest, chosen from the latest scoreable quarters in the loaded
  bundle.
- A quarter that cannot be scored is omitted, not stored as zero.
- The displayed change is the latest score minus the oldest shown score. One point makes the
  change unavailable.
- A historical point must not use a valuation observation dated after its period end.

## List Total Score

It remains the peer Total Score for one Discovery list cohort, with industry-first and
sector-fallback behavior owned by features 014 and 017. Preserve results only while their
underlying uses remain permitted; a score without permitted required inputs has an explicit
non-score state. It has no fields in this model and must not be replaced by a Company Score
Reading.

## Detail Price Chart

Unchanged feature 017 chart evidence: price, 50-session average, 150-session average, aligned
volume, and the six ranges. This feature removes the detail association to consolidation windows.
Screening may still hold consolidation evidence outside the detail chart.

## State Transitions

```text
evidence missing or no counted pillar -> unavailable
evidence load failed                    -> error
at least one counted pillar             -> available
listing changed                         -> previous reading discarded
return to Discovery list                -> list Total Score unchanged
```

An available chart does not create an available score. An available score does not repair an
unavailable list Total Score.

## Active-View Request and Per-Symbol Outcome

| Field | Required | Rule |
|---|---|---|
| Provider | Yes | Selected permitted source; no implicit substitution. |
| Symbols and identities | Yes | Nonempty, unique active-view symbols with their existing verified identities. |
| Window and parameters | Yes | Inclusive requested dates, interval, adjustment, actions and schema revision participate in identity. |
| Authorization context | Yes | Current reviewed price-specific source assessment and applicable use permissions; binding and applicable source assessment/permission context also remain part of financial evidence identity. |
| Request intent | Yes | Distinguish ordinary acquisition, refresh and selected-failure explicit retry; diagnostics remain independently bounded. Intent does not change the identity of a successful price result. |
| Result per symbol | Yes | `available`, `unavailable`, or `error`, with an explicit reason when not available. |
| Retrieval time | Yes for a success | Time of the actual successful source acquisition, never reset by cache reuse. |
| Provider observation and publication time | When known | Keep separate from retrieval time and fiscal period; unknown stays unknown. |

Empty or ambiguous provider responses are `unavailable` or `error`, not verified absence.
A result for one symbol must not mask another symbol's outcome. Successful items and failures
must remain attributable to their request and listing.

For reuse across batches, each validated success has an independently matchable identity:
provider, verified listing, authoritative symbol, mapping revision, inclusive window, relevant
parameters, schema and current applicable permissions. The batch membership is not itself a
reason to reject an otherwise identical per-symbol success. Reuse preserves retrieval time.
The request carries the verified listing and mapping revision plus current permission context
to the cache; absent, invalid or denied context cannot authorize a cache hit or source request.
Before price reuse or acquisition, the listing ID, authoritative symbol and mapping revision
must match a verified listing in the current authoritative reviewed catalog. Unavailable or
invalid authority, changed binding and any superseded revision fail explicitly, including
forced acquisition and stale-price display. A catalog revision change makes old-revision price
entries ineligible even if the listing mapping is unchanged; a fresh request must use the
current reviewed identity.
The existing source-assessment authority must explicitly approve price data for the selected
source and each intended collection, normalized retention, display or derived use. An
assessment for company financial facts alone does not grant price permission. A current
assessment is checked before each affected use, including reuse and acquisition; synthetic
test assessments do not establish provider rights.
The deployment owner uses a trusted local administrative command to record, update and revoke
reviewed price permissions, with explicit review evidence and conflict detection. Assessment
administration does not depend on the optional quarantine tab.

## Freshness and Retained Result

| Field | Required | Rule |
|---|---|---|
| Request identity | Yes | Exact match of provider, symbol, window, parameters, schema and applicable authorization. |
| Last successful value and retrieval time | Yes for display | Validated, still permitted and no more than 24 hours old after a failed refresh. |
| Refresh failure | Yes for stale display | Explicit reason, separate from the successful value. |
| Display state | Yes | `fresh`, `stale`, or `unavailable`; stale never means a successful refresh. |

The initial freshness lifetime is one hour. Retention for explicit stale display is distinct
from fresh-cache eligibility. Do not retain failures as successful values. Do not silently use
stale results as fresh inputs to scoring, ranking, or screening.

```text
no eligible result -> unavailable
successful request -> fresh
matching fresh rerun -> fresh, no remote call
failed refresh + eligible last success <= 24h -> stale, failure visible
failed refresh + no eligible last success -> unavailable, failure visible
```

## Stock-list capitalization label

Use the existing market-cap observation, not an additional per-row provider call or currency
conversion. Carry sufficient evidence to match it to the same verified listing and establish
its USD denomination. USD requires a direct designation for the value or a documented source
rule connecting it to an available USD currency field; do not infer it from ticker or exchange.
Missing, mismatched or unverified listing binding and missing, unknown or non-USD denomination
leave the label unavailable. For eligible finite positive USD values, S is below $2B, M is $2B
to under $10B, L is $10B to under $50B and XL starts at $50B. Keep unavailable and placeholder
states distinct from a valid label. The visible label and ticker use the same rendered font
size; it does not alter scores.

## Failure candidate and reviewed quarantine

| Field | Rule |
|---|---|
| Candidate identity | Provider, verified listing ID, authoritative provider symbol, reviewed mapping revision, inclusive request dates and relevant history parameters. |
| Failure evidence | Observed time, sanitized reason, source and classification: ambiguous empty, observed timezone exception, observed no-price exception, or other known error. Do not infer permanent inactive status. |
| Approval | Authenticated local operator session; reason, approval time, exact candidate scope and explicit expiration no later than seven days after approval. Shared-secret authentication does not establish a personal identity. |
| Status | `candidate`, `approved`, `released`, `expired`; failure candidates do not themselves block requests. |
| Retry and audit | A deliberate retry bypasses only the selected exclusion for one logical request, which may contain the bounded provider attempts; record outcome separately. Release requires review and an audit event. Store no secrets or unbounded provider payloads. |

An approved exclusion must match provider, listing, provider symbol, mapping revision, window
and relevant parameters; a mismatched request or changed mapping is not suppressed. Time is
UTC-aware and injected in tests; the exclusion is expired at its expiry instant. A store read
or integrity failure is an explicit error and fails closed for affected requests, not an empty
store or a successful price result. Approve/release and append audit records atomically.
Version the SQLite schema and document migration and corruption handling before deployment.

## Local operator authorization and deployment verification

The deployment owner records the reviewed deployment identity, listener-configuration
fingerprint, verification time, listener and proxy/tunnel evidence, and security-review result
without secrets. Required fields must be present, the review must pass, and identity and
fingerprint must match the current deployment and listener. The record is a prerequisite, not
proof by itself that the network is private. Missing, invalid or outdated evidence or review
disables mutations. The trusted owner prevents external tunnels and revokes operator access
before planned changes or immediately upon discovering exposure. An undiscovered independently
added tunnel is outside the application's automatic detection capability.

The deployment-wide sign-in limiter records failed-attempt times and lockout expiry atomically
across sessions and restarts, without recording secrets. Five failures in a rolling 15-minute
window lock sign-in for 15 minutes. A session's authorization expires at the earlier of
15 minutes after its last activity or one hour after sign-in. An application restart invalidates
existing authorization and requires a new sign-in while preserving the limiter. Unavailable
limiter state denies sign-in.

```text
observed failure -> candidate (does not block)
candidate + authorized review -> approved (expires within 7 days)
approved + explicit retry -> one logical request with bounded provider attempts; approval remains until release or expiry
approved + authorized release -> released (does not block)
approved + time >= expiry -> expired (does not block)
```
