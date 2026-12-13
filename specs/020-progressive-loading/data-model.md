# Data Model: Progressive Loading

These are logical view and acquisition contracts, not new persistent database tables.

## View context

| Field | Meaning and validation |
|---|---|
| Scope and catalog revision | Region, classification/version and reviewed snapshot determine available identities. |
| Selection | Stable sector, industry, stock and listing identifiers as applicable; parent changes invalidate only dependent selections. |
| Request inputs | As-of date, chart range/window, performance basis, applicable price authorization and provider/evidence parameters that affect the outcome. |
| Refresh generation | Session-local monotonic identity distinguishing an explicit refresh or changed context from prior work. |

Only an outcome matching the current full context and generation may be published as current.
Previously successful exact-request data is eligible for stale display only under the existing
feature 019 price freshness, permission, timestamp and failure-label rules; company evidence
follows 021.

## Display element

| Field | Meaning and validation |
|---|---|
| Identity | Stable row plus cell/mini-chart identity, or selected listing plus section identity. |
| Context | Owning view context; no cross-user or cross-listing attachment. |
| State | `pending`, `ready`, `unavailable`, `empty`, `failed`, or `not_requested`. |
| Value and provenance | Present only when applicable and valid for the state; preserve observation and freshness metadata. |
| Failure information | Actionable reason and permitted retry action for terminal failure, with no secret exposure. |
| Refresh status | Separate from data validity; a stale prior success never makes a failed refresh successful. |

`not_requested -> pending` occurs after an applicable user action or automatic request.
`pending -> ready | unavailable | empty | failed` occurs independently per
element. A refresh may put an element into `pending` while showing an explicitly stale eligible
prior result. Context changes fence all old pending completions. Total Score remains unavailable
under 021, not pending on a financial cohort. A catalog's unresolved
placeholder remains a separate unavailable identity and is never called loading.

## Acquisition batch

| Field | Meaning and validation |
|---|---|
| Request identity | Provider, normalized symbols, requested range and all response-affecting parameters; cache key remains exact. |
| Members | Nonempty, unique compatible symbols; history batch size at most five. |
| Policy | Bounded concurrency, timeout, retry count, delays and rate-limit handling for the applicable endpoint. |
| Per-item outcome | Success, explicit error, or ambiguous/empty source response; retain successful members. |
| Attempt metadata | Number of attempts and wait decision, sufficient for deterministic tests and safe diagnostics. |

A batch transitions from queued to in-flight to completed or failed; individual outcomes may
differ. Do not cache failures or ambiguous emptiness as successful data. No automatic split
and retry of a failed batch unless explicitly allowed by the existing reviewed contract.

## Component outcome and session reuse

| Field | Meaning and validation |
|---|---|
| Exact identity | Provider, verified instrument/listing and provider symbol, catalog/mapping revision, component, requested date/window, relevant parameters and, for price, current authorization fingerprint. Company evidence follows 021. |
| Owning context | Session-local view identity/generation plus a component-specific request generation; no result can be attached to another session or stale selection. |
| Outcome | Independently `ready`, `unavailable`, `ambiguous`, or `failed`; pending and not-requested remain explicit display states. |
| Evidence | Sanitized typed status and operation only when actually exposed by the supported acquisition boundary; no raw payload, credentials, or inference from a log line. |
| Successful value | Validated component data, provenance, observation and retrieval times, retained according to the applicable price or 021 company-evidence freshness policy. |
| Failure | Safe reason, retryability and a permitted deliberate-retry action; stored separately from successful cache entries. |
| Attempts | Application-controlled attempt count and timestamps; distinguish these from independently instrumented provider HTTP calls. |

An unchanged rerun within the same active session and view/request generations reuses its
terminal outcome, including an explicit failure, without starting an identical request. A
selected retry creates a newer component request generation without changing the enclosing
view generation or clearing unrelated completed outcomes;
context, mapping, authorization or selection changes invalidate affected reuse. This is
session-owned presentation state, not a durable negative cache or a quarantine exclusion.
An observed typed HTTP 404 is terminal for automatic retries of that component only; an
internally swallowed HTTP error or empty result is not proof of a 404. Preserve independently
valid statement and price outcomes, subject to 021's confirmed issuer association for
company facts, including its supported developer-confirmed reference path.

## Controlled measurement

Record scenario/fixture revision, synthetic listing identity and component, initial or rerun
generation, application invocation and attempt counts, injected hold/release schedule,
monotonic elapsed time, and terminal outcome. Record HTTP counts only when separately
instrumented; otherwise label them unavailable. Compare the same controlled scenario before
and after implementation, without treating fixture timing as production latency.
