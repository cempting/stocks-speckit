# Contract: Company Evidence Acquisition

## Request and identity

The only runtime source is the application's selected yfinance source. A request is limited
to the currently selected verified stock and the cash-flow and company-context evidence
required by [the data model](../data-model.md). Require a current authoritative catalog
revision and a reviewed dated issuer association; neither symbol nor name matching alone
is issuer verification. Before attaching provider facts, require provider-returned issuer
evidence that corroborates this association without conflict. Validate each displayed
statement period against issuer continuity. Fail explicitly when identity cannot be
established; do not make a company-evidence provider request or serve a cached result under
an unresolved association. If source corroboration is unavailable after acquisition,
do not attach its facts.

Preserve the issuer safeguards formerly specified by 011 FR-009: corroboration must agree
with an independently reviewed, dated issuer reference using a regulator-issued issuer
identifier or an independently verified issuer-controlled domain, without conflicting issuer
evidence. Ticker, exchange, name, currency, or a reference derived only from those labels
are insufficient. Conflicting issuer evidence or a successor outside the association's
effective dates is a mismatch; missing, failed, or inconclusive evidence is unresolved.
These checks apply to acquisition and reuse. A verified domain-based association remains
eligible when company and regulator identifiers are missing; do not invent identifiers or
change catalog identity. A failed profile cannot establish identity unless the selected
provider independently returns sufficient corroborating issuer evidence for the result.

Company-evidence acquisition and reuse have no source-rights assessment, approval, role,
or permissions gate. This is separate from unchanged price-source authorization, operating
system access controls, provider usage limits, and pre-publication provider-rights review.
Do not use the removed company permission workflow to gate retained identity checks.

## Operations, states and isolation

- Obtain only the selected company's provider profile and the cash-flow statement data
  needed to determine its latest interpretable operating cash-flow period. Select and discard
  irrelevant returned fields rather than introducing broad financial data or score displays.
- The source may not provide explicit moat or backlog claims. Report each missing category
  as unavailable; do not derive it from descriptions or silently use another provider.
- Profile and cash-flow acquisition have independent outcomes: profile failure does not
  suppress a statement whose issuer can be independently corroborated, or price history;
  statement failure does not suppress a valid profile. If the failed profile is the only
  issuer corroboration, the statement is identity-limited rather than misattributed.
  A failed operation is not an empty or successful result.
- Some provider paths may swallow errors and return empty data. Unless a successful request
  and absent field are independently established, treat an empty response as an
  indeterminate failure, not a confirmed absence or reusable successful result.
- Results must expose source, retrieval timestamp and a reason for failure, missing data,
  or uncertain attribution. No credentials or raw sensitive request details are shown.
- Use the existing progressive-loading policy and mechanisms where available; prove actual
  bounded attempts, concurrency and timeout behavior at the acquisition boundary. Do not
  assert a cancellable network timeout merely from a caller-side future timeout. Until
  integration is implemented, its existing partial status is not a passing acceptance result.
- Reject old-context results on selection, identity, mapping, or refresh-generation changes.
  A retry is targeted to the failed operation and must not erase unrelated successful data.

## Cache and refresh

Wrap successful remote response acquisition in `st.cache_data`, with a one-hour freshness
limit and the exact request identity and parameters specified by the
[data model](../data-model.md). Validate the current identity before cache access. Store
neither credentials nor user selections in cached response values. Do not cache failures,
identity-limited outcomes or ambiguous empty data as success. An unchanged fresh rerun and
return to an unchanged stock reuse its result without another equivalent remote request.
A targeted refresh or retry bypasses only the relevant cache entry; a failed refresh must
be exposed and cannot be reported as a successful current response.

No persisted legacy snapshot, claim, company-rights decision, or financial score may be
silently treated as a new result. Price-source checks, price-cache keys and their
authorization fingerprints stay unchanged.

## External pre-release gate

The owner states that rights have been granted. Before publishing or hosting, the deployment
owner must review and document applicable provider terms and display/derived-data rights as
required by the constitution. That review is an operational gate, not a new in-app
per-source authorization system.
