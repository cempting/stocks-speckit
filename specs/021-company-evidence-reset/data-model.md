# Data Model: Company Evidence Reset

## Selected company context

The request carries the selected listing's stable identity, provider symbol, current
catalog/mapping revision, and the independently supported, dated listing-to-issuer association
needed for company attribution. A nullable company identifier stays nullable; neither a
ticker, exchange nor name alone establishes issuer ownership. The context also carries the
active detail generation so a late result cannot replace another selection.

Validate the listing and reference context before provider acquisition and cache reuse;
facts may be attached only after an association is confirmed under the rules below.
A changed or unavailable association blocks attribution with an identity-limited result,
not a price-authorization failure. Issuer continuity must cover each displayed statement period.
Retain whatever existing identity records and code are needed for this independently of the
retired company source-rights machinery.

## Issuer reference and match decision

An independent reference records issuer identity and its linkage to the exact listing,
source and location, observed/reviewed date, effective period, supporting regulator ID or
verified company-controlled domain where available, and a content revision or fingerprint.
The source must be independent of the selected runtime provider; record why it is
authoritative for the asserted facts (for example regulator, exchange, or verified issuer
publication). A URL, ticker, exchange, or name by itself does not establish a trusted
reference or company-controlled domain. Operator-supplied or previously imported reference
records are permitted and can be entered or selected in the app's review screen.
The app does not fetch references automatically from external sources; this design does
not add a runtime market-data provider.

A match decision binds exact instrument, listing, provider and symbol, catalog identity
and dated issuer continuity to reference and provider evidence fingerprints, decision method
(`automatic` or `developer_confirmed`), decision date and any reviewer/reference details.
Automatic confirmation requires matching regulator IDs or independently verified company
domains and no conflicting available evidence. Developer confirmation without that match is
allowed only after a successfully inspected provider identity response, when an independent
reference links the exact verified listing and company and available evidence has no conflict.
This applies whether the provider supplies neither, one, or both identity fields. A failed
provider response is not proof that fields are absent. Review shows evidence, gaps and
conflicts; it cannot override an unresolved conflict or substitute ticker/name similarity.

Persist decisions across sessions using revision-checked identity records, separate from
legacy financial evidence. Revalidate listing activity, continuity and evidence validity
before reuse; a changed listing, provider mapping, supporting reference or newly observed
provider conflict invalidates the affected decision and triggers rechecking. Record reference
validity dates where supplied; do not invent an expiry or claim unseen external changes were
checked. Handle duplicate active decisions and concurrent writes explicitly, without silently
choosing one. Legacy bindings may seed this path only after their provenance and eligibility
are validated under these rules; old financial claims are never imported.

## Evidence result

One selected-company request contains independently resolved `cash_flow`, `business`,
`moat`, and `orders` categories. A result includes the selected context, provider, original
retrieval time, and, for each category, a state and either evidence or a reason. The allowed
states are `loading`, `available`, `partial`, `unavailable`, `failed`, `stale`, and `identity_limited`.
`stale` must include its age and failed-refresh context; this design normally omits stale data
instead of reusing it. Terminal failure and unavailable are never represented as success.

Transitions are `loading` to one of `available`, `partial`, `unavailable`, `failed`, or
`identity_limited`; retry or a targeted refresh starts a new generation. An empty provider
response whose failure/missing status cannot be distinguished is a failed, indeterminate
acquisition, not confirmed absence. An expired available
value cannot become current without successful acquisition. A changed listing, issuer
association, mapping revision, provider, or generation rejects an older result. Different
categories are independent even if a single provider operation supplies more than one.

## Company request execution

Each profile, annual and quarterly operation has an exact request identity, component
generation, queue state, execution start measured by a monotonic clock, and a 10-second
execution deadline. Queued time does not consume that deadline. A terminal timeout is
distinct from missing data or success and fences all later results for that generation.
Track execution capacity separately from the visible outcome: a timed-out operation still
occupies its slot until local termination is confirmed. An unconfirmed stop is an explicit
execution failure if confirmation is still absent 2 seconds after expiry; cleanup continues
and the slot is not free capacity. Retry creates a new component generation and is subject
to the same queue and capacity limits; it does not erase unrelated results.
These transient execution records are not a successful cache entry or durable evidence.
At most 8 requests wait in the process-local queue, excluding active work. Admission first
removes work obsolete for its own session/context/generation; it never evicts valid work.
If all waiting places remain occupied, the request has an explicit busy outcome with
targeted retry rather than an automatic retry or a successful cached result. Represent busy
as a specific `failed` reason, retained for the exact session context and generation until
targeted retry or context change; it is not a provider attempt.

## Cash-flow evidence

For the selected issuer, use the most recent valid reported operating cash-flow value and its
period end and basis, whether quarterly or annual. Choose the most recent period by end date;
if annual and quarterly end on the same date, prefer the quarterly value. Reject non-finite,
ambiguous, cumulative-without-basis, or issuer-unverifiable observations. Display the signed
reported amount, period end, annual/quarterly basis, currency if known, source, and retrieval
time; label missing currency explicitly rather than infer one from a listing currency.
Track annual and quarterly operations independently. If one fails and the other has an
interpretable observation, the aggregate is `partial`, displays the available period and
basis, explicitly says latest is unconfirmed, and offers retry of the failed operation.
Retry preserves the successful operation and recomputes the aggregate. If neither has a
usable result, show the appropriate missing or failure state rather than a partial value.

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

## ETF preview and holdings

An ephemeral preview binds selected catalog revision, region/classification, exact industry,
candidate input and, when resolved, verified active ETF listing/provider symbol, price
authority fingerprint and preview generation. Price, performance and holdings have separate
loading, available, unavailable and failure outcomes with source, retrieval time and any
known as-of date. A missing verified listing blocks price and performance and provides
verification guidance; it does not create a listing or representation.

Each returned holding records its source symbol/name, available weight, resolved instrument
and listing if independently established, and `match`, `nonmatch`, or `unknown`. A match
requires valid dated industry membership. A nonmatch requires resolved identity and
authoritative evidence establishing nonmembership for the selected scope and date; absence
from a partial catalog or membership set is unknown. Unresolved identity, scope or date is
unknown. Holdings-list completeness and membership coverage are separate, explicitly
reported properties; unknown is not complete. A preview is not an approval and is discarded
on context change without mutating the active mapping.

## Company-size observation

The list may use a pre-existing observation only if it has a finite positive value, exact
verified listing binding and established USD denomination. Apply 019's S/M/L/XL thresholds;
otherwise render unavailable. A profile trading-currency field is not by itself proof of
market-cap denomination. Do not fetch or convert solely to derive this label.

## Storage and retirement boundary

Cache only validated provider results under a new versioned request namespace with an
explicit one-hour lifetime. The key contains provider, symbol, listing/issuer binding,
mapping revision, requested evidence categories and relevant parameters. The cache must not
contain credentials or user-specific selections. Do not import old company-evidence
snapshots, research claims, permission decisions, or prior score caches into this namespace.
Failure, ambiguous empty results, and identity-limited results are not reusable successes.
Same-session terminal failures are retained separately for the exact generation until
explicit retry or context change, as required by 020; they are not durable negative caches.
No new durable company-evidence store is planned.

Existing price-source assessments, catalog records, listing/issuer bindings required for
identity, and price caches stay authoritative and intact. On the first app startup of the
cutover release, automatically back up and remove only identified legacy company-only
files; old financial evidence must never be read as a replacement result. In-process
legacy caches expire with the old process and are not assumed to be durable files.

## Cutover backup and recovery

A versioned cutover record identifies the configured source root, an isolated backup,
format version and operation status. Each inventoried candidate records a contained
relative source path, its verified ownership/classification, source fingerprint and
revision, backup path and digest, and its individual backup/removal progress. Never mark
an unknown, mixed, shared, symlink-escaped or changed file as safe to remove. A durable
manifest and journal permit a restart to distinguish completed work from interrupted
backup or removal and to retry incomplete work without repeating a completed cutover.

Transitions are `pending` -> `backing_up` -> `backup_verified` -> `removing` ->
`complete`; a failure records an actionable reason and retains or restores affected
files without overwriting conflicting newer data. If a candidate changes after backup,
it is not deleted. Retry must revalidate ownership and content. Concurrent startups and
writers require an interoperable cross-process coordination mechanism; if exclusive safe
access cannot be established, leave affected files untouched and report failure.
Cross-platform locking, backup integrity, crash recovery and restoration must be tested
before the cutover is enabled. The replacement workflow remains available on failure,
independently of legacy financial evidence, while normal price and identity safeguards
continue. Backups and their recovery metadata are retained for documented rollback.
