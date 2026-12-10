# Data Model: Company Evidence Reset

## Selected company context

The request carries the selected listing's stable identity, provider symbol, current
catalog/mapping revision, and the independently reviewed, dated listing-to-issuer association
needed for company attribution. A nullable company identifier stays nullable; neither a
ticker, exchange nor name alone establishes issuer ownership. The context also carries the
active detail generation so a late result cannot replace another selection.

Identity and catalog checks occur before a provider call **and** before reuse; a changed or
unavailable association blocks company evidence with an identity-limited result, not a
price-authorization failure. Provider-returned issuer evidence must also corroborate the
reviewed association before any result is attached; conflict, absence, or insufficiency
is identity-limited. Issuer continuity must cover each displayed statement period.
Retain whatever existing identity records and code are needed for this independently of the
retired company source-rights machinery.

## Evidence result

One selected-company request contains independently resolved `cash_flow`, `business`,
`moat`, and `orders` categories. A result includes the selected context, provider, original
retrieval time, and, for each category, a state and either evidence or a reason. The allowed
states are `loading`, `available`, `unavailable`, `failed`, `stale`, and `identity_limited`.
`stale` must include its age and failed-refresh context; this design normally omits stale data
instead of reusing it. Terminal failure and unavailable are never represented as success.

Transitions are `loading` to one of `available`, `unavailable`, `failed`, or
`identity_limited`; retry or a targeted refresh starts a new generation. An empty provider
response whose failure/missing status cannot be distinguished is a failed, indeterminate
acquisition, not confirmed absence. An expired available
value cannot become current without successful acquisition. A changed listing, issuer
association, mapping revision, provider, or generation rejects an older result. Different
categories are independent even if a single provider operation supplies more than one.

## Cash-flow evidence

For the selected issuer, use the most recent valid reported operating cash-flow value and its
period end and basis, whether quarterly or annual. Choose the most recent period by end date;
if annual and quarterly end on the same date, prefer the quarterly value. Reject non-finite,
ambiguous, cumulative-without-basis, or issuer-unverifiable observations. Display the signed
reported amount, period end, annual/quarterly basis, currency if known, source, and retrieval
time; label missing currency explicitly rather than infer one from a listing currency.

Interpret the sign descriptively: positive = cash generated, zero = no cash generated,
negative = cash used. These are not a score, prognosis, or insolvency conclusion. A missing
or failed statement produces an unassessed indication. Do not derive free cash flow from
missing inputs or load other financial metrics and histories for display. If the provider
does not identify the necessary period basis reliably, show the limitation instead.

## Company context

`business` is a provider-attributed company description, including its business model when
the provider text actually describes it. `moat` and `orders` are source-attributed,
company-specific claims only when explicitly available as such. Blank, ambiguous or absent
text is unavailable; do not infer competitive advantage or an order book from generic
description or unrelated fields. Unknown publication date is identified as such.

## Storage and retirement boundary

Cache only validated provider results under a new versioned request namespace with an
explicit one-hour lifetime. The key contains provider, symbol, listing/issuer binding,
mapping revision, requested evidence categories and relevant parameters. The cache must not
contain credentials or user-specific selections. Do not import old company-evidence
snapshots, research claims, permission decisions, or prior score caches into this namespace.
Failure, ambiguous empty results, and identity-limited results are not reusable successes.
No new durable company-evidence store or automatic deletion of existing files is planned.

Existing price-source assessments, catalog records, listing/issuer bindings required for
identity, and price caches stay authoritative and intact. Legacy company-only files remain
on disk but are no longer read by the replacement; the cutover guide must identify them and
provide an opt-in, individually scoped operator cleanup after backup and explicit approval.
