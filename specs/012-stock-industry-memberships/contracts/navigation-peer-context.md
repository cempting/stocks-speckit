# Contract: Stock Lookup and Membership Navigation

Lookup placement follows [015](../../015-dedicated-stock-lookup/spec.md), and reviewed
identity and membership safeguards remain owned by [012](../spec.md). The former
financial peer-score and company-permission portions are superseded by
[021](../../021-company-evidence-reset/spec.md). The
[historical contract](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/012-stock-industry-memberships/contracts/navigation-peer-context.md)
retains their original context.

## Lookup and Navigation

Find a stock provides retained-identified-instrument lookup in the selected release and
region, independently of Discovery classification or empty-sector early returns. Labels and
reviewed symbols may filter candidates, but selection resolves an exact instrument ID.
Ambiguous matches require explicit choice; do not create records or request an arbitrary
user-entered remote ticker. Lookup itself makes no market-data request. Detail opening uses
the explicitly resolved eligible listing and existing price controls, and starts company
evidence under 021 without unrelated industry-member prefetch.

Industry controls and breadcrumbs show complete same-sector ancestor paths. Disambiguate
duplicate labels by path and stable ID; retain empty nodes and distinguish direct coverage
from rollup inclusion. Details list all effective direct memberships and paths. Preserve
Discovery, Industry Deep-Dive, Yahoo Classification Preview and Find a stock, mandatory
columns, chart periods and source selection. Discovery does not render lookup controls.
On 013 adoption, workflows consume the same pinned validated service context; retained
local replica reads are not a separate lookup authority.

## Session State and Membership

Use the existing separate lookup, Discovery and screening session namespaces. Separate
instrument/listing selection from scope/node/date. Ordinary reruns and compatible cutovers
retain valid identities; Deep-Dive retains the intersection with the new eligible set.
Singleton lookup detail may remain open after membership expiry. Clear only invalid
dependent selections with a reason; never substitute the first row or put user selections
in shared cached data.

An industry or sector's effective direct/descendant union deduplicates instruments; two
share classes remain two instruments, while multiple listings of one instrument do not
multiply the stock count. Preserve exact scope, version and effective date for navigation
and technical screening. Financial peer scores and their sector fallback are retired.

## Identity, Evidence and Listing History

Listing history is keyed to the exact reviewed listing, provider symbol and requested
window. Intersect the request with reviewed dated listing/issuer continuity, not industry
membership; validate every returned date before charting or calculation, including cache
hits. Exclude predecessor observations after ticker reuse, report unverifiable periods
and never fill gaps with another listing or zeros. Chart access does not require company
profile acquisition.

Company evidence requires the independently supported association and applicable matching
or developer-confirmation evidence in the
[021 acquisition contract](../../021-company-evidence-reset/contracts/company-evidence-acquisition.md).
Changing membership does not authorize identity guessing, bypass price-source checks or
edit classification/review records. Do not silently import old company claims or use a
company financial/research permission gate.

## Acceptance

Use injected loaders to verify exact descendant sets and counts, zero lookup network calls,
no unrelated universe prefetch, separate listing histories, no wrong-issuer attachment,
all continuity boundary cases and stable selections. Test both direct and unassigned
lookup, deep paths, duplicate names, retained tabs and the five stock-table columns. Check
selected-company exact-request reuse against 021, not the retired peer-score cache.
