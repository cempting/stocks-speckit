# Contract: Company Evidence Acquisition

## Request and identity

The only runtime source is the application's selected yfinance source. A request is limited
to the currently selected verified stock and the cash-flow and company-context evidence
required by [the data model](../data-model.md). Require a current authoritative catalog
revision, an active verified listing and dated independent reference context. Neither
symbol nor name matching alone is issuer verification. Collect only the provider identity
evidence necessary to resolve the match; do not attach company facts or reuse a company
evidence cache entry until the association is confirmed. Validate every displayed statement
period against issuer continuity. Missing, invalid or conflicting evidence produces an
explicit review/identity-limited state.

Automatically confirm when provider and trusted independent evidence agree on a
regulator-issued issuer identifier or independently verified issuer-controlled domain and
there is no conflict. After a successful provider identity response has been inspected, a
developer may confirm an independent reference linking the exact verified listing and
company, whether neither, one, or both provider identity fields are present, only without
conflicting available evidence. A failed identity response is not proof that its fields
are absent. Review must expose source, evidence, uncertainty and conflict, and cannot
override conflict. Ticker, exchange, name and currency are insufficient.
Persist and recheck decisions and provenance as specified by the data model. Check
continuity and current evidence before reuse; no unsupported predecessor or successor
period may be attributed. References are independent of the runtime provider and do not
constitute a new runtime market-data provider. Select an existing reference or enter one
in the app's review screen; do not automatically fetch independent references from an
external source. A missing reference produces an identity-limited result, not an
unverified match.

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
- Profile, annual cash flow and quarterly cash flow have independent outcomes. A statement
  may be attached despite profile failure only if a still-valid confirmed association
  independently supports it; otherwise it is identity-limited. Price history is independent.
  A failed operation is not an empty or successful result.
- When one cash-flow request fails and the other provides an interpretable value, publish
  that value as partial, with its actual basis and period and a prominent not-confirmed-latest
  warning. Retry only the failed request, preserve the successful result and recompute.
  Apply symmetrically to annual and quarterly failures.
- Some provider paths may swallow errors and return empty data. Unless a successful request
  and absent field are independently established, treat an empty response as an
  indeterminate failure, not a confirmed absence or reusable successful result.
- Results must expose source, retrieval timestamp and a reason for failure, missing data,
  or uncertain attribution. No credentials or raw sensitive request details are shown.
- For each profile, annual and quarterly operation, measure a 10-second whole-request
  deadline from execution start using a monotonic clock, excluding time in the queue.
  At expiry, report the component timeout, reject any late result and initiate stopping the
  underlying local work. If termination is not confirmed within 2 additional seconds,
  report a cleanup failure and continue cleanup. Do not release the active slot until
  termination is confirmed, even after a cleanup failure. Preserve
  independently ready outcomes, and allow targeted retry subject to the capacity bound.
  Stopping local execution makes no claim that the remote provider stopped processing it.
- Supervise each active company operation in a separately spawned worker process; count
  process startup and response transfer within its execution budget. Keep a worker's slot
  until its exit is confirmed and the process is reaped. Escalate from termination to forced
  termination where supported; if stopping or reaping cannot be confirmed, surface the
  failure and do not claim that capacity is free. Prevent launch, IPC or cleanup of one
  worker from blocking the monitoring and publication of independently ready work.
  Handle startup failure, full queue, broken/blocked IPC, large results, worker crash,
  application shutdown and orphan prevention explicitly.
- Worker processes isolate in-memory provider state, not necessarily provider-managed
  disk caches. Prove concurrent safety of shared disk state or use a supported isolated
  cache location and verify cleanup, before enabling concurrent company operations.
  Workers make no Streamlit calls or session-state changes. Only the owning application
  process validates context and generation and publishes/cache-controls outcomes.
- Before the new workflow is considered ready, the actual profile, annual and quarterly
  deadline and local-worker cleanup acceptance checks must pass on macOS, Linux and
  Windows. A macOS-only feasibility check is not cross-platform acceptance.
- Use the existing progressive-loading policy and mechanisms where available; prove actual
  bounded attempts, concurrency and timeout behavior at the acquisition boundary. Do not
  assert a cancellable network timeout merely from a caller-side future timeout. Until
  integration is implemented, its existing partial status is not a passing acceptance result.
- Enforce at most one concurrent yfinance history download and two active application-controlled
  company-evidence requests with a process-local queue of at most 8 waiting requests, as in
  020. On admission, remove work already obsolete for its own session's context/generation
  before deciding that the queue is full; never displace valid work from any session. If
  still full, return an explicit busy outcome with targeted retry, not an automatic retry or
  successful cache entry. Within the same
  session and exact context/generation, retain a terminal failed outcome without another
  attempt on ordinary rerun. Targeted retry or refresh creates a new component generation;
  a changed context invalidates affected outcomes. This state is not a successful cache entry
  or a durable negative cache.
- Reject old-context results on selection, identity, mapping, or refresh-generation changes.
  A retry is targeted to the failed operation and must not erase unrelated successful data.

## Cache and refresh

Wrap successful remote response acquisition in `st.cache_data`, with a one-hour freshness
limit and the exact request identity and parameters specified by the
[data model](../data-model.md). Validate the current confirmed identity before company
evidence cache access; any provisional identity lookup cannot be published as a confirmed
company result. Store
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
