# Data Model: Retained Price and Stock-List Boundaries

**Date**: 2026-11-18

**Spec**: [spec.md](spec.md)

The former company-score, pillar, component, history and financial peer-score models are
superseded by [021](../021-company-evidence-reset/data-model.md). Their
[historical model](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/019-detail-score-reading/data-model.md)
retains the original definitions. The Discovery Total Score column remains unavailable;
this reconciliation does not claim that the reset has been implemented.

## Detail Price Chart

Unchanged feature 017 chart evidence: price, 50-session average, 150-session average, aligned
volume, and the six ranges. This feature removes the detail association to consolidation windows.
Screening may still hold consolidation evidence outside the detail chart.

## Active-View Request and Per-Symbol Outcome

| Field | Required | Rule |
|---|---|---|
| Provider | Yes | Selected permitted source; no implicit substitution. |
| Symbols and identities | Yes | Nonempty, unique active-view symbols with their existing verified identities. |
| Window and parameters | Yes | Inclusive requested dates, interval, adjustment, actions and schema revision participate in identity. |
| Authorization context | Yes | Current reviewed price-specific source assessment and applicable use permissions. Company evidence follows 021. |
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

## Price Freshness and Retained Result

| Field | Required | Rule |
|---|---|---|
| Request identity | Yes | Exact match of provider, symbol, window, parameters, schema and applicable authorization. |
| Last successful value and retrieval time | Yes for display | Validated, still permitted and no more than 24 hours old after a failed refresh. |
| Refresh failure | Yes for stale display | Explicit reason, separate from the successful value. |
| Display state | Yes | `fresh`, `stale`, or `unavailable`; stale never means a successful refresh. |

The initial freshness lifetime is one hour. Retention for explicit stale display is distinct
from fresh-cache eligibility. Do not retain failures as successful values. Do not silently use
stale prices as fresh inputs to ranking or screening. Company-evidence freshness and failure
semantics follow 021.

```text
no eligible result -> unavailable
successful request -> fresh
matching fresh rerun -> fresh, no remote call
failed refresh + eligible last success <= 24h -> stale, failure visible
failed refresh + no eligible last success -> unavailable, failure visible
```

## Stock-list capitalization label

The acquisition path after score retirement remains unresolved; do not assume the former score
path. FR-026 currently prohibits an additional fetch; any change requires explicit resolution.
Carry sufficient evidence to match a
market-cap observation to the same verified listing and establish
its USD denomination. USD requires a direct designation for the value or a documented source
rule connecting it to an available USD currency field; do not infer it from ticker or exchange.
Missing, mismatched or unverified listing binding and missing, unknown or non-USD denomination
leave the label unavailable. For eligible finite positive USD values, S is below $2B, M is $2B
to under $10B, L is $10B to under $50B and XL starts at $50B. Keep unavailable and placeholder
states distinct from a valid label. The visible label and ticker use the same rendered font
size. Do not convert currency or use it to calculate a financial score.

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
