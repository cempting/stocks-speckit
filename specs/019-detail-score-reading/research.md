# Research: Detail Company Score Reading

**Date**: 2026-11-18

**Spec**: [spec.md](spec.md)

**Planning input**: `017`. Research confirms which feature 017 behavior stays and which detail
presentation this feature replaces.

## Decision: Amend the existing detail surface

**Decision**: Implement the reading inside the current stock-detail component and replace the
detail-only pillar scorer. Do not add a page, tab, provider, or store.

**Rationale**: Feature 017 already opens the detail from Discovery and Find a stock, loads chart
history and company evidence, and renders both cards beside the price chart. The requested change
is a replacement of that presentation, not a new workflow. `score_fundamental_pillars` is called
only by `stock_detail.py`.

**Alternatives considered**:

- A new company-score module beside the pillar scorer. Rejected because the old card has no other
  production caller and a second scorer would leave a dead 1–10 path.
- A separate stock-analysis page modeled on the saved reference site. Rejected because the spec
  keeps User Story 1's chart on the existing detail and does not request the reference site's
  navigation, branding, or trial flow.

## Decision: Keep feature 017 list scoring and screening detection

**Decision**: Do not change `score_industry.py`, the Discovery row Total Score, or
`industry-range-windows-v1`. Stop passing consolidation overlays from the detail chart only.

**Rationale**: The planning input and spec explicitly keep the Discovery list score and User Story
1. User Story 2's detail-chart annotation is the only consolidation behavior removed. Screening
still needs the detector. The chart primitive is called with an interval only from stock detail,
so detail can pass nothing without deleting screening code.

**Alternatives considered**:

- Remove the chart overlay primitive. Rejected as unrelated cleanup. Detail simply must not supply
  an interval.
- Show the list Total Score somewhere on the detail. Rejected. The spec removes the peer card from
  detail and keeps that score on the list.

## Decision: Stop the Find a stock peer-score request

**Decision**: `stock_lookup.py` must stop calling `score_selected_stock` when its only consumer is
the removed detail card. Discovery still calculates one list cohort.

**Rationale**: The lookup path builds no list and, after this feature, shows no peer card. Keeping
the request would spend a cohort calculation on a result the user must not see and might confuse
with the company score.

**Alternatives considered**:

- Keep calculating the peer score but hide it. Rejected because it wastes work and leaves a
  session result that could be mistaken for the company score.
- Remove `score_selected_stock`. Rejected because Discovery and other peer-score callers still own
  that function.

## Superseded decision: Score only facts already loaded

The 2026-11-23 amendment supersedes this section's no-acquisition restriction. It remains here
as the rationale for the original completed slice, not as the current implementation plan.

**Decision**: The domain function accepts prepared facts. The detail mapper passes facts already
present on the company-evidence bundle. Insider ownership and interest cover are accepted when a
test or future bundle supplies them, but this feature does not acquire them. EPS consistency for
this reading is calculated from loaded diluted-EPS observations.

**Rationale**: The repository has no insider-ownership or interest-cover fact. Feature 002's
`eps_consistency` counts positive EPS values across eight consecutive quarters. The spec requires
the share of comparable quarters with positive year-over-year diluted-EPS growth, and it allows
four to eight quarters. Reusing the feature 002 metric would score the wrong fact and would change
an owned peer metric if edited in place.

**Alternatives considered**:

- Add an insider or interest-cover fetch. Rejected by the spec and by YAGNI.
- Reuse feature 002 EPS consistency unchanged. Rejected because it answers a different question and
  cannot represent a four-to-seven-quarter span.

## Decision: Exclude gaps; do not zero-fill them

**Decision**: A missing component is omitted. Available components share the pillar's nominal
budget. A pillar with no usable component is not counted and is omitted from the denominator. A
price-to-earnings multiple is not meaningful when earnings are missing or non-positive. Dividends
are not counted for an explicit non-payer or when neither eligible dividend yield nor payout is
positive. A zero yield alongside a positive eligible payout is scored with that payout.

**Rationale**: Feature 017 and the constitution already forbid treating missing evidence as zero.
The saved reference counted an unavailable valuation budget as zero; the spec deliberately rejects
that. The non-payer edge case rejects counting a dividend pillar without a positive eligible
dividend fact, but a zero yield is not missing when another eligible dividend fact is positive.

**Alternatives considered**:

- Copy the reference example and score missing valuation as 0 of 10. Rejected by the spec.
- Count a dividend pillar based only on a zero yield. Rejected by the non-payer edge case.

## Decision: One cash-flow sign component

**Decision**: Cash flow has two scored components: free-cash-flow margin, and one sign component.
The sign uses free cash flow when present and otherwise operating cash flow.

**Rationale**: The current pillar card scores free-cash-flow sign and operating-cash-flow sign as
two components. The spec defines one sign component. Scoring both would let the sign dominate the
10-point budget.

**Alternatives considered**:

- Keep both signs. Rejected because it changes the specified component set and double-counts one
  idea.
- Drop the sign and score only free-cash-flow margin. Rejected because the spec includes the sign.

## Decision: Half-up rounding without a new numeric library

**Decision**: Implement half-up rounding for non-negative values in the domain function. Displayed
pillar points and the "{earned} of {counted}" numerator use that rounding. The 0–100 score uses
the exact earned sum, then half-up rounding. Labels use exact shares before display rounding.

**Rationale**: Python's built-in `round` uses banker's rounding, so `0.5` can become `0` and
`1.5` can become `2`. The spec requires `.5` to round away from zero. A two-line helper avoids a
new dependency.

**Alternatives considered**:

- `decimal.Decimal` quantization. Acceptable, but a local helper is enough for non-negative
  display values and does not add a second numeric policy.
- Built-in `round`. Rejected because it does not match the specified half-up rule.

## Superseded decision: History from the loaded quarter bundle

The amendment permits bounded active-view requests. The following no-second-request constraint
is historical; the no-look-ahead and five-point limits remain in force.

**Decision**: Recompute the same function at each loaded fiscal quarter, using only facts known
for that quarter. Show at most five scoreable quarters. Do not request an older bundle. A
valuation snapshot counts only when its observation date is on or before that quarter's end
and its availability by that cutoff is established.
Today's price must not fill a past quarter.

**Rationale**: The detail already loads the latest eight quarters. Five history points fit inside
that bundle. A second financial request would violate the no-new-request constraint and could mix
current valuation into old scores.

**Alternatives considered**:

- Prefetch five years of statements for a longer chart. Rejected. The spec caps history at five
  quarters and does not authorize a new fetch.
- Draw the score history on the price chart. Rejected by the spec.

## Amendment: Active-view retrieval and bounded reuse

**Decision**: Extend existing stock and ETF price paths and stock evidence from the selected
yfinance source. Reuse an existing response before requesting additional active-view evidence.
Keep the company score pure and keep the peer list score unchanged. No ETF metadata acquisition,
multi-provider fallback, or insider-transaction ledger is introduced.

**Rationale**: The user selected broader coverage, fewer repeated requests and partial-result
visibility. The existing price adapter uses `yf.download`; the financial adapter reads one
`Ticker`'s info and quarterly statements. The `ROWS` mapping lacks current assets and interest
expense, while the evidence pipeline supports only a subset of score components. Map and derive
facts through the identity-gated evidence path rather than relying on fixture-only fact maps.

**Alternatives considered**: Pooling other sources (constitution prohibits silent mixing); bulk
fetching all catalog instruments (not limited to the active view); trusting `Tickers.get_info`
(not present in pinned 0.2.66); adding an insider transaction ledger (out of scope).

## Amendment: Evidence time and partial failure

**Decision**: Separate fetched time, provider-observed time, financial period and known-available
time. A fetch timestamp or the latest chart close is not proof of an `.info` multiple's market
date or of historical public availability. Exclude historical inputs lacking such proof; show
current-source limitations. Missing interest, ownership, periods or rates remain missing.

The installed `yfinance` 0.2.66 `multi.py` records and logs individual download failures and
may return an empty per-symbol frame instead of raising. Explicitly classify that outcome as
ambiguous rather than fabricating a rate-limit diagnosis. Preserve independently successful
symbols and retry only according to a bounded policy.

**Alternatives considered**: Backdating current multiples to a chart close (unjustified);
zero-filling missing values; relying on yfinance's mutable private error globals.

## Amendment: Measured request reduction and retained successes

**Decision**: Compare a deterministic representative baseline with the amended implementation
using identical inputs; require fewer provider invocations and zero new calls on a matching
fresh rerun. Record elapsed timing as diagnostic evidence, not as a guaranteed speedup. Test
single and multi-symbol results, including mixed success and ambiguous empties.

Use the existing one-hour fresh lifetime as the starting policy. Following a failed refresh,
display a prior successful exact-request result only if it remains permitted and was retrieved
within 24 hours; expose the original retrieval time and failure alongside a stale label. Retain
successful data separately from failure state; do not cache failures as successes, clear
unrelated requests, or silently use stale evidence in a fresh calculation.

**Alternatives considered**: A blanket delay and 50–100 ticker batch size from the reference
note (unverified upstream thresholds); caching a failure-shaped empty response; indefinite
stale use; introducing a new durable store.

The T025 fixture measures mocked downloader invocations through the provider cache, not actual
HTTP traffic or complete view workflows. A separate workflow baseline and comparison must use
the actual stock and ETF paths and Streamlit cache, and state the baseline revision and any
already-applied amendment changes. Do not invent an earlier baseline. T047 must document the
chosen batch size, concurrency, timeout, retry and delay limits, supporting measurements or
provider guidance, and a conservative bounded fallback when evidence is insufficient; no
application limit is to be represented as an upstream quota without evidence.

## Amendment: Conservative download policy (T047)

The following is the **proposed application policy**, not a claim about Yahoo quotas or a
measurement of actual network traffic. It is not implemented by the existing adapter yet.

- Use at most five unique symbols per `yf.download` call. Partition a larger active-view request
  into batches of at most five, without prefetching symbols outside that view. Five is the size
  of the deterministic T025 mixed-symbol fixture, not evidence that five is an upstream limit.
  The separate T045 workflow fixture exercises four stocks and one ETF across its views and
  records eight mocked downloader calls before further retrieval edits. Neither fixture measures
  provider capacity, rate limits, or latency over the network.
- Permit one in-flight downloader invocation through this adapter process-wide, with
  `threads=False`. The pinned 0.2.66 `multi.py` resets shared download state for each call; the
  existing fail-first cross-instance concurrency regression supports serialization. The lock
  only coordinates calls through this adapter, not unrelated users of yfinance in the process.
- Pass the public `timeout=10` argument explicitly. The installed 0.2.66 public `download`
  signature uses 10 seconds by default. This is a per-downloader timeout parameter, not proof of
  a whole-workflow deadline or of a limit on all internal requests.
- Allow the existing configured retry limit from zero to two, inclusive: at most three attempts
  for a batch. Reject a larger or negative configured limit explicitly rather than silently
  overriding it. Retry only classified 429, 5xx, timeout or connection failures; propagate
  known non-retryable failures immediately. Wait at least 0.5 seconds before the first retry
  and 1 second before the second. Interpret `Retry-After` as non-negative finite delay
  seconds or an HTTP-date relative to current UTC time, treating past dates as zero; honor the longer of
  that wait and the default delay. Do not retry automatically when the specified wait exceeds
  10 seconds or the instruction is unreadable; expose the failure. If inspectable headers
  confirm the instruction is absent, use the default delay. For a known rate-limit failure
  with unavailable response headers, stop automatic retries and expose the failure rather
  than assuming no instruction existed. If no instruction is visible and one exposed mapping is
  inspectable and empty while another is inaccessible, stop automatic retries for other
  classified retryable failures too. Other classified retryable failures with no inspectable
  header mapping use the default delay. If a valid instruction is visible while another
  exposed mapping is inaccessible, stop automatic retries for known rate limits; for other
  classified retryable failures, honor the visible instruction within the existing limits.
  The retry budget is the configured number of retries; there is no
  additional total waiting-time limit. Inject the clock and sleeper in tests. No delay is needed after a
  success or the final failure. The default delays are cautious application choices, not
  provider guidance.
- A missing or empty symbol is ambiguous, not proof of a 429 or of a nonexistent listing. Keep
  successful symbols and show each ambiguous result as unavailable; do not automatically retry
  it as a classified rate limit. If a batch still fails after its permitted attempts, surface
  the failure without automatically fanning it out. A user's explicit retry of affected symbols
  uses the conservative fallback of one symbol per call with the same timeout and retry bounds;
  preserve other successful symbols. Carry explicit retry intent through the request, cache and
  provider boundaries separately from refresh and diagnostic. A quarantine retry bypasses only
  its selected exclusion for one logical request, which may contain these bounded attempts.
  No call is made for an unverified or unauthorized identity.

For the installed yfinance 0.2.66, `YFRateLimitError` carries a message but no response headers;
`yf.download` may also swallow individual errors. The installed curl-cffi transport's public
`HTTPError` accepts a response, but this alone does not establish that yfinance exposes it to
the adapter. Inspect only surfaced public exception/header or response/header metadata, support
case-insensitive header names, and distinguish inspectable absence from unavailable metadata.
Inspect both exposed mappings when present; an instruction in either remains visible if the
other is empty. Compare two instructions using the same UTC time and stop automatic retries if
their waits differ or either instruction is unreadable. An empty exception mapping cannot
confirm absence when an attached response's headers are inaccessible. Test these cases and
5xx instructions with injected failures; do not claim those tests measure live traffic.

Supporting evidence is reproducible with the offline commands in quickstart, the existing
cross-instance concurrency test, and the installed public signature:
`uv run --no-sync python -c 'import inspect, yfinance; print(yfinance.__version__); print(inspect.signature(yfinance.download))'`.
No live-provider load test or official provider quota has been established. T052 must use
injected downloader and sleeper functions to verify batch boundaries 1, 5 and 6; maximum
concurrency 1 across instances; explicit timeout; zero, one and two retry boundaries; the exact
delay sequence and `Retry-After` boundaries; no delay after exhaustion; non-retryable exceptions; ambiguous emptiness; and
the single-symbol explicit fallback. The policy's configured maximum changes behavior for
existing retry settings above two; the T054 compatibility decision must document that migration.

## Stock-list amendment: Evidence-based yfinance diagnostics

**Decision**: Retain the batch adapter and its process-wide serialization. Treat an empty or
missing batch slice as ambiguous. Offer a deliberate, bounded single-symbol diagnostic through
`Ticker.history` with `raise_errors=True`, capturing the installed public
`YFTzMissingError` and `YFPricesMissingError` only when actually raised for that request.
One explicit diagnostic action issues at most one single-symbol history call; it does not
automatically fan out a failed batch or bypass authorization. Preserve adjustment, actions,
window, timeout and validation semantics. A diagnostic returning data is not automatically
accepted without the normal validation, identity and cache rules. Other failures remain
separately classified; an empty return is still ambiguous.

**Evidence**: Installed yfinance 0.2.66 `exceptions.py:13-34` exposes typed exceptions with
ticker and rationale. `scrapers/history.py:117-131,248-284` raises those errors only when
`raise_errors=True`; otherwise it may log and return an empty frame. `multi.py:287` calls
individual history but catches errors internally, so `yf.download` does not provide a reliable
per-symbol exception API. Verify these observations with deterministic tests against the pinned
version and revalidate compatibility if that dependency changes. An error naming a timezone or
missing price does not establish a delisting, cause, or permanent state.

**Alternatives considered**: Read or clear `yf.shared._ERRORS` (rejected: mutable private global
and incompatible with the existing contract); parse global logs (not reliably attributable
under concurrency); classify every empty response as delisted (unsupported); automatically
probe every failed batch symbol (unbounded extra work).

## Stock-list amendment: CAP and listing-safe normalization

**Decision**: Display S, M, L, XL at the existing $2B/$10B boundaries plus the user-selected
$50B boundary. Preserve existing unavailable/placeholder checks, additionally requiring the
verified listing binding and USD evidence clarified in FR-026, and match the rendered ticker's
font size. Reuse existing evidence without currency conversion or an additional CAP fetch.
Verified provider symbols are authoritative; uppercase/trim inputs but do not guess class-share
or exchange meanings. Dot-to-hyphen conversion requires explicit same-listing reviewed
equivalence. Reject collisions between distinct verified listing identities instead of merging
their prices or quarantine entries.

**Rationale**: The current `progressive_tape.py` maps valid market cap to Small/Mid/Large only;
the reference's single-character suffix heuristic cannot distinguish a share class from every
valid exchange suffix. Rewriting the verified symbol on spelling alone risks another issuer.
The existing verified listing contains both `ticker` and `provider_symbol`; when an approved
listing explicitly records `BRK.B` as its ticker and `BRK-B` as its provider symbol, use that
already-reviewed provider symbol. When it does not, do not manufacture a mapping. The catalog
revision supplies the mapping revision; this decision does not require a speculative alias table
or a catalog schema change.

**Current-catalog clarification**: Before price acquisition or reuse, resolve the configured
current catalog through the existing integrity-checking reader and match its verified listing
ID, provider symbol and catalog revision to the request. Reject unavailable or invalid
authority, changed bindings and superseded revisions explicitly. A catalog-wide revision change
makes old-revision prices ineligible even when a particular mapping did not change; this
conservative rule may increase acquisition after unrelated catalog changes. Historical baseline
measurements remain unchanged.

**Alternatives considered**: Heuristic conversion of every single-character suffix (identity
risk); changing score eligibility or acquisition to fill missing CAP (outside the requested
presentation); accepting a superseded reviewed snapshot (would require a separate validity and
revocation rule).

## Stock-list amendment: Reviewed local quarantine and operator access

**Decision**: Introduce a separate configured local SQLite repository using Python's standard
library, transactional writes and versioned schema. Record candidate failures as nonblocking
evidence; only a reviewed, authenticated approval suppresses the exact provider, listing,
verified symbol, mapping revision and inclusive date window. Record sanitized evidence,
reason, timestamp, expiration and an audit of approval/release/diagnostic events. An approval
must expire at or before seven days after approval. Release and expiry reactivate eligibility.
Deliberate retry can bypass one active exclusion for that exact request, retaining the review
record until an authorized release. Require fresh validation and current permissions for retry.
Store errors are visible and fail closed for affected request handling; never silently treat an
unreadable store as empty or treat a blocked request as successful.

**Decision**: Add a dedicated, opt-in fifth native Streamlit tab for local operators only.
Use a nonempty shared password provided by deployment secrets, with no default or committed
password. Enforce server-side authorization on every mutation and timing-safe comparison.
Five failures within a rolling 15 minutes lock sign-in for 15 minutes using an atomic limiter
shared across sessions and restarts; expire authorization after 15 minutes idle or one hour
total. Keep secrets out of logs and audit records. A shared secret is not proof of a named
operator. Bind to loopback and prohibit externally accessible proxies and tunnels. The
deployment owner verifies and records listener and proxy/tunnel evidence; security review
checks it before enablement. The trusted owner prevents external tunnels, disables access
before planned changes or immediately after discovering exposure, and reverifies with review
before re-enabling. A flag or verification record alone is not proof of isolation and cannot
detect an independently added tunnel; continuous automatic detection is not claimed. Its
security review, loopback deployment verification and browser review remain release gates.

**Rationale**: The user selected a persistent reviewed quarantine, seven-day maximum, operator
tab and secret-supplied password. An operator review prevents ambiguous provider errors from
becoming irreversible delisting judgments. SQLite provides atomic local transactions without
a new dependency or a second data provider.

**Alternatives considered**: Automatic indefinite quarantine (unverified and hard to recover);
global skip by ticker (cross-listing/window contamination); a shared JSON file without locking
(lost updates); source-hardcoded password (secret exposure); unauthenticated tab (unsafe);
claiming a deployment flag itself enforces network locality (not defensible).

## Decision: No branded score name

**Decision**: The visible heading is "Company score". Do not use the reference site's product
name, mascot, editorial sentence, or trial prompt.

**Rationale**: The spec uses the saved page as a layout model and explicitly says not to copy its
name or prose. A generated sentence names the strongest and weakest counted pillars and states
that the reading is not a recommendation.

**Alternatives considered**:

- Label the reading with the reference site's score name. Rejected because it implies that
  unpublished formula and creates a branding dependency.
