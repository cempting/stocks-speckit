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

## Cash-flow risk

**Decision**: Show the latest interpretable reported operating cash flow with its actual
period end and quarterly/annual basis; break a same-date tie in favor of the quarterly
observation. Interpret only its sign, and show zero, negative, missing and failed distinctly.
Do not compute a risk score or pretend negative cash flow proves insolvency.

**Rationale**: A single reported measure is the smallest evidence needed for a transparent
cash-generation indicator, without restoring the abandoned financial scoring system. A
statement with unknown basis or missing continuity must be unavailable rather than compared
as though it were verified.

**Alternatives considered**: A composite of several financial indicators reinstates the
financial-scoring design. Deriving free cash flow requires additional inputs and accounting
assumptions not necessary for the requested initial indication.

## Identity, permission and price boundary

**Decision**: Retain current catalog and independently reviewed dated issuer verification,
but remove per-source company-evidence approval/permission checks. Extract or retain any
shared identity and price authority primitives before retiring company-specific machinery.

**Rationale**: Ticker, exchange or name alone cannot establish issuer continuity
([012 FR-002](../012-stock-industry-memberships/spec.md)). Existing source-assessment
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

## Caching and loading

**Decision**: Cache validated, exact-context company results with `st.cache_data` for one
hour, retain independent category states, and use the progressive-loading policy where
implemented. Validate identity before a cache hit and reject late results on context change.

**Rationale**: The constitution requires explicit cached remote data, rate-limit-aware
requests and session-local selections. One hour preserves the existing
[fetching contract](../019-detail-score-reading/contracts/yfinance-fetching.md#cache-failure-and-retry)
baseline. Feature 020's progressive foundation exists but full integration is pending;
browser-observed intermediate states must be established, not inferred from its plan.

**Alternatives considered**: Durable evidence storage recreates avoidable migration and
permission complexity. Treating a caller-side timeout as cancellation could hide an
unbounded underlying provider request. Reusing an old failed or ambiguous response as a
success would misrepresent evidence.

## Cutover and old data

**Decision**: Switch readers and tests to a new evidence contract, isolate shared price and
identity dependencies, then retire only unreachable company-specific models, loaders,
source administration, score computation, and obsolete UI. Keep old data files on disk
without reading them; document backup, rollback and opt-in scoped cleanup.

**Rationale**: The existing loader both checks company permissions and persists financial
snapshots (`src/market_leadership/application/load_company_evidence.py`), while the shared
store also contains price source assessments. Old snapshots and scores do not meet the
replacement contract. Automatic deletion would risk user data and shared price authority.

**Alternatives considered**: Reusing legacy snapshots silently would preserve incompatible
provenance and old scoring. Deleting the whole evidence root would risk price rights,
issuer association records and user-managed files. Indefinitely retaining obsolete runtime
branches would leave the permission-driven system in place.
