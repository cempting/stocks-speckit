# Research: Company Evidence Reset

## Selected source and independent outcomes

**Decision**: Use the existing selected yfinance path, with separate profile and cash-flow
outcomes for the selected stock. Represent missing source fields as unavailable; do not
add a provider, infer a moat/backlog claim, or assert universal source coverage.

**Rationale**: The constitution and feature scope require one selected runtime provider.
Separate outcomes preserve usable evidence when one acquisition fails. Provider response
shape and actual field availability must be validated at the adapter boundary, not assumed
from the presence of a symbol or a successful call.

The installed yfinance 0.2.66 and its
[Ticker reference](https://ranaroussi.github.io/yfinance/reference/api/yfinance.Ticker.html)
expose `info` and annual/quarterly cash-flow accessors. `info` may include the
`longBusinessSummary` text, but does not guarantee a separate structured business model.
The installed version exposes no dedicated moat or order/backlog claim field; those
categories will normally be unavailable unless an explicit provider claim is actually
present. The existing
`src/market_leadership/infrastructure/yfinance_fundamentals.py` maps both spaced and
unspaced operating-cash-flow labels. Statement currency is not guaranteed in the returned
table; never equate a listing's trading currency to its reporting currency without a
documented provider rule.

Some yfinance paths catch and log an HTTP error and return an empty result. An empty
response alone therefore cannot prove that a company reported no data. Classify ambiguous
emptiness as an indeterminate acquisition failure, not a confirmed missing value or
cacheable success. Prove timeouts and retry behavior at the actual provider boundary; the
installed package and public reference were inspected, but no live behavior or terms
were verified in this planning phase.

**Alternatives considered**: Querying several sources would add permission and operational
complexity and violate the selected-source boundary. Mining a generic company description
for implicit moat or order claims would invent evidence.

## Whole-request deadline and worker isolation

**Decision**: Plan one separately spawned, parent-supervised local worker per active
company operation. A process-local coordinator owns a bounded queue and at most two
company slots; it starts a monotonic 10-second deadline when an operation begins execution,
including worker startup rather than queue time. At expiry it publishes an explicit timeout,
fences the generation and starts terminating the worker. Confirm exit and reap before reusing
its slot; if graceful termination fails, escalate to forced termination where supported.
If the stop remains unconfirmed 2 seconds after expiry, report a cleanup failure and continue
cleanup without releasing the slot. If a required property cannot be established on a supported
platform, do not enable concurrent company requests or claim the requirement passes.
This isolation is for local work only and does not cancel a request at the remote provider.

**Rationale**: The installed yfinance 0.2.66 `get_info()` and `get_cash_flow()` have no
public whole-getter timeout. Its transport has per-request defaults and may issue multiple
requests or retries; its process-singleton session and cookie lock do not demonstrate safe
shared-thread concurrency. In an offline macOS arm64 / Python 3.12.15 experiment, each
real getter was supplied synthetic transport responses and held after its parsing work.
With `multiprocessing` spawn, an independently spawned peer completed while each held
profile, annual or quarterly getter was terminated and reaped about 10.01 seconds after
the getter started. A worker configured to ignore normal termination required forced
termination. Network entry points were denied. This supports process isolation as a design
candidate, not acceptance of the application boundary: the experiment excluded spawn
startup from its deadline and did not exercise a blocked real network call, the
application scheduler, cache, shared disk state, shutdown or other platforms.

Spawn isolates the library singleton in memory, but yfinance also uses persistent cookie
cache state. Before concurrent acquisition is enabled, verify safe access to shared
provider-managed state or use a supported isolation mechanism and test its lifecycle;
do not assume separate processes isolate files or inspect mutable private provider state.
The implementation must supervise startup, result transfer and shutdown without blocking
other deadlines, handle blocked/broken IPC, large payloads, worker crashes and cleanup,
and define ownership for process/session shutdown and orphan prevention. Verify these
properties at the actual adapter boundary, including the 10-second budget from execution
start, on macOS, Linux and Windows before the company workflow is considered ready.
The local synthetic cookie-cache isolation check in [quickstart](quickstart.md) shows that
the public cache-location setter can separate two spawned macOS workers; it does not prove
the application's adapter, cleanup, concurrency or Windows/Linux behavior. The existing
shared evidence and catalog stores use Unix-specific `fcntl` locks; Windows startup,
locking and any required compatible replacement must be established without weakening
shared authority or data safety. No Linux or Windows acceptance has been recorded.
A stopped local
worker or a controlled test does not prove remote cancellation, provider rate-limit
compliance, or live-provider behavior.

**Alternatives considered**: A timed wait on a future or cancellation of a running thread
does not stop its underlying getter. Individual transport timeouts do not bound an entire
multi-request getter. A shared process pool cannot safely terminate one stuck call without
accounting for its other work; serial execution would not satisfy independently ready work
while a peer is held. Do not silently relax the deadline or switch providers.

## Cash-flow risk

**Decision**: Show the latest interpretable reported operating cash flow with its actual
period end and quarterly/annual basis; break a same-date tie in favor of the quarterly
observation. Interpret only its sign, and show zero, negative, missing and failed distinctly.
Do not compute a risk score or pretend negative cash flow proves insolvency.
If either annual or quarterly acquisition fails while the other yields an interpretable
observation, show that observation as partial and not confirmed latest; retry only the
failed operation. The same rule applies in both directions.

**Rationale**: A single reported measure is the smallest evidence needed for a transparent
cash-generation indicator, without restoring the abandoned financial scoring system. A
statement with unknown basis or missing continuity must be unavailable rather than compared
as though it were verified.

**Alternatives considered**: A composite of several financial indicators reinstates the
financial-scoring design. Deriving free cash flow requires additional inputs and accounting
assumptions not necessary for the requested initial indication.

## Identity, permission and price boundary

**Decision**: Retain verified catalog listings and dated issuer continuity. Accept an
automatic match when an independent reference and provider evidence agree on a regulator
identifier or independently verified issuer-controlled domain without conflict. After a
successful provider identity response has been inspected, allow developer confirmation of
an independent reference identifying the exact listing and company whether provider identity
fields are absent or present; conflicts must first be resolved. The app review screen
allows entry or selection of existing independent references; do not automatically fetch
references from external sources. Persist decisions and supporting provenance, rechecking
on changes or conflicts. Remove per-source company-evidence approval/permission checks
and preserve shared price authority.

**Rationale**: Ticker, exchange or name alone cannot establish issuer continuity
([012 FR-002](../012-stock-industry-memberships/spec.md)). The existing file-backed
binding store already supplies revision-checked identity persistence; the present
`verify_company_association` unconditionally requires provider corroboration; implement
the new confirmation path without weakening shared listing and price behavior or assuming
that legacy bindings meet the new provenance rules. References must be independently
sourced from the runtime provider and identify
their origin and evidence; operator-supplied reference records avoid a new runtime
market-data provider. Automated matching applies when a suitable reference is already
available; lack of one is an explicit review state, not an assurance of zero manual work.
Existing source-assessment
roles include price as well as financial and disclosure roles:
`packages/market-data/src/market_data/domain/company_evidence.py`. Price request
authorization uses those shared records in `src/market_leadership/application/ports.py`.
Removing their shared type or store wholesale would break explicitly preserved price
behavior. Provider-rights review remains a pre-publication operational obligation.

**Alternatives considered**: Eliminating all assessments would break price controls.
Keeping the old financial/disclosure permission workflow would defeat the requested reset.
Using a provider's ticker or name as issuer proof would permit misattribution.
The provider's experimental `get_isin()` relies on a third-party lookup and may return
sentinels or fail; it is not issuer proof and must not be used to add another source.

## Temporary ETF representation testing

**Decision**: Preview one candidate against one exact industry without mutating reviewed
representations. Reuse existing price authorization and performance calculations. Price
requires an active verified catalog listing; an outside candidate remains visible with
verification guidance but cannot bypass that authority. Show available top holdings with
explicit unknown completeness and classify only independently resolved holdings against
dated membership. Approval and publication remain with 008 and 010.

**Rationale**: The installed yfinance 0.2.66 source exposes `Ticker.funds_data.top_holdings`
as a Symbol-indexed frame with Name and Holding Percent. Its source does not establish a
complete holdings list or an as-of date, and an empty frame cannot prove absence. No
repository holdings adapter exists. Existing representation performance logic supports
the current period set; the catalog is partial and missing membership is not proof of
nonmembership. These are local source findings, not live coverage or rights verification.

**Alternatives considered**: Direct pricing of an unverified ticker bypasses the existing
listing and price authority. Treating top holdings as the entire portfolio, or missing
membership as a nonmatch, overstates coverage. Publishing a candidate during preview
violates the explicit approval boundary.

## Company size after score retirement

**Decision**: Use only an already available, finite positive USD market-cap observation
bound to the exact verified listing; otherwise show unavailable. Make no request or currency
conversion solely for CAP Type.

**Rationale**: The current Discovery handoff comes from the score result, and the score
path obtains market cap via a fundamentals bundle. The bundle contains a value, retrieval
date and trading currency, but that alone does not establish the market-cap value's
denomination or an eligible post-reset list handoff. No surviving eligible source has been
verified; do not assume one or retain score cohort loading to manufacture availability.

**Alternatives considered**: Reusing a number solely because its listing trades in USD
does not establish the value's currency. A new cap-only request contradicts the requirement.

## Caching and loading

**Decision**: Cache validated, exact-context company results with `st.cache_data` for one
hour, retain independent category states, and use the progressive-loading policy where
implemented. Validate identity before a cache hit and reject late results on context change.

**Rationale**: The constitution requires explicit cached remote data, rate-limit-aware
requests and session-local selections. One hour preserves the existing
[fetching contract](../019-detail-score-reading/contracts/yfinance-fetching.md#cache-failure-and-retry)
baseline. Feature 020's progressive foundation exists but full integration is pending;
browser-observed intermediate states must be established, not inferred from its plan.
Feature 020 also requires one active history download, at most two application-controlled
company requests, and same-session reuse of terminal failures until explicit retry or
changed context. Failure reuse is session state, not a successful cache entry.

**Alternatives considered**: Durable evidence storage recreates avoidable migration and
permission complexity. Treating a caller-side timeout as cancellation could hide an
unbounded underlying provider request. Reusing an old failed or ambiguous response as a
success would misrepresent evidence.

## Cutover and old data

**Decision**: Switch readers and tests to the new evidence contract and isolate shared
price and identity dependencies. On first startup of the cutover release, automatically
back up and remove only inventoried legacy company-only files, with a durable recovery
journal. Keep shared price assessments, catalog records, valid issuer bindings and price
caches intact. If backup, ownership, safe separation or removal cannot be established,
retain affected files, report failure and retry on a later startup; the new workflow
continues without reading legacy financial evidence. Restore is an explicit documented
rollback, not an automatic overwrite of newer shared records.

**Rationale and existing boundaries**: At research time the evidence root defaulted to
`.data/company-evidence`; it now defaults to `data/company-evidence`, without automatic
migration. A configured evidence root contains shared `price-sources/` and `bindings/` alongside
company assessment and snapshot categories. Existing evidence writes use `fcntl.flock`
and atomic file operations, not a cross-platform, multi-file cutover transaction.
Scorecard and fundamentals Streamlit caches are in-process, not durable files to delete;
other price and snapshot stores must not be presumed to be company-score files. Existing
company snapshots do not meet the replacement contract. The user explicitly selected
automatic backup/removal, superseding the earlier retain-and-opt-in-cleanup plan.

The cutover must inventory concrete configured roots, formats, ownership and any mixed
records before designing the exact manifest. An isolated backup with relative paths and
content hashes is written and verified before deleting any corresponding source file.
Use a persistent journal with durable per-file progress, replayable recovery and
completion, explicit conflict detection, and path-containment/symlink safeguards.
Coordinate with all cooperating legacy and new writers using an interoperable,
cross-process lock; do not assume the existing Unix-only `fcntl` lock works on Windows.
If exclusive safe access or ownership cannot be established, leave those files in place
and report the limitation instead of deleting a whole root or unrelated files. Handle
process termination, partial removal, retry and rollback without overwriting newer
shared records. Prove these properties with temporary stores and cross-platform tests
before enabling automatic removal. Exact existing file categories and candidate paths
must be re-inventoried against the actual installation; no filesystem deletion is
performed by this plan.

**Alternatives considered**: Leaving all legacy files indefinitely would not meet the
requested automatic cutover. Reusing them as new evidence would preserve incompatible
provenance and scoring. Deleting the whole evidence or price-cache root would risk shared
authority and user-managed data. Relying on a process-local lock, a caller-side timeout,
or one atomic rename as a multi-file transaction would not establish safe recovery.
