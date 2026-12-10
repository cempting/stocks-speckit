# Stock List and Reviewed Quarantine Contract

**Authority**: [Feature 019 spec](../spec.md), User Stories 8–9 and FR-026–FR-030. The
[fetching contract](yfinance-fetching.md) remains authoritative for price identity, freshness,
partial failures and selected-source behavior. This contract amends CAP presentation,
symbol-equivalence disclosure and the explicitly approved local operator workflow.

## Contained stock list

For eligible finite positive USD market cap: `S` < $2B, `M` >= $2B and < $10B,
`L` >= $10B and < $50B, `XL` >= $50B. The observation must be bound to the same
verified listing. Establish USD through a direct designation for the value or a documented
source rule connecting it to an available USD currency field; a ticker or exchange alone is
not sufficient. Missing, mismatched or unverified binding, or missing, unknown or non-USD
denomination, makes the label unavailable. Do not convert currency or add a fetch for the
label under the current FR-026. The acquisition path after retiring financial scoring
remains unresolved; do not assume the former score path or silently alter this restriction.
Keep the existing unavailable/placeholder rules; no missing value becomes S. Render
the abbreviation at the actual ticker symbol's font size, including desktop and phone layouts.
Explain labels without relying solely on hover. The retained Total Score column is unavailable
under [021](../../021-company-evidence-reset/spec.md); do not calculate a financial score.

A failed or excluded symbol shows an actionable, visible per-row state and reason. A successful
symbol in the same request remains usable. A retry applies only to the chosen request and must
not invalidate unrelated prices or silently reuse stale results as fresh inputs.

## Identity and diagnostics

- Provider symbols are selected from verified listing evidence. Case/whitespace normalization
  must not change listing identity; dot-to-hyphen class conversion is allowed only with an
  explicit reviewed equivalence for the same listing. Do not infer exchange suffix meanings.
  A reviewed `ticker` and `provider_symbol` pairing establishes dot-to-hyphen equivalence only
  when it explicitly pairs the dotted spelling with its corresponding hyphenated spelling for
  the same listing; the catalog revision identifies the mapping revision.
  Price acquisition and reuse additionally require the listing ID, provider symbol and mapping
  revision to match the current authoritative reviewed catalog as specified by the
  [fetching contract](yfinance-fetching.md); an earlier revision is ineligible even when the
  mapping is unchanged. Identical dotted
  values in those fields do not establish equivalence to a hyphenated spelling. If no such
  reviewed equivalence exists, use the reviewed provider symbol unchanged, not a guessed alias. Detect
  normalization collisions between different listings and report them explicitly. For each
  displayed stock, ETF or benchmark ticker whose dot-to-hyphen equivalence is unverified, show
  a visible notice beside the affected symbol in the active view explaining that the reviewed
  provider symbol is used unchanged. Do not add a symbol display solely for the notice. The
  notice must be readable without hover, including at 1440px and 390px, and must not imply a
  failed load or delisting. Do not infer the meaning of the dot.
- A batch's empty slice is ambiguous, not a confirmed missing listing, delisting, rate limit,
  timezone error, or absence of trade. Preserve it as unavailable with the requested window.
- A deliberate diagnostic is authorized for the exact active listing and window and performs
  at most one individual `Ticker.history(..., raise_errors=True)` invocation. Use the same
  adjustment, actions, interval, date boundaries and timeout semantics as the batch request.
  Report the observed typed timezone or no-price error only if actually raised; otherwise
  preserve the concrete other failure or ambiguity. Do not use mutable private yfinance globals,
  global log suppression, automatic alias guessing or silent provider fallback.
- Explicit retry intent is distinct from refresh and diagnostic intent and is carried through
  the request boundary. Selected failures use one-symbol yfinance downloader calls within the
  documented bounded retry policy and can recover data after normal validation. A valid successful diagnostic follows the normal
  identity, validation, provenance, permission and cache rules, never a success-shaped shortcut.

## Quarantine storage and review

- Store candidates and audit records in a configured, versioned local SQLite database separate
  from successful cache entries. Use transactions, concurrency-safe writes and explicit errors.
  Do not store credentials, tokens or raw provider payloads. Storage unavailability or corruption
  produces an explicit operational error and prevents affected request handling; it does not
  silently suppress symbols or pretend the store is empty.
- A failure becomes a candidate, not an exclusion. Approval is an explicit authorized operator
  action, requiring sanitized evidence, reason, timestamps and an expiry greater than approval
  time and at most seven days later. Store scope includes provider, verified listing, symbol,
  mapping revision, inclusive window and relevant request parameters. Approval cannot suppress
  another window, identity, provider, or symbol.
- Record an eligible observed failed request as a candidate without requiring operator login;
  that write has no authority to activate an exclusion and contains no successful cached data.
  Candidate creation must itself obey identity and permission checks and report storage errors.
- When the quarantine service is disabled, do not read or write its store and do not block
  ordinary price requests. If explicitly enabled but misconfigured or its store is inaccessible,
  expose an operational failure and fail closed for affected request handling.
- At `now >= expires_at`, or after authorized release, the exclusion no longer blocks. A
  deliberate retry bypasses only the selected active exclusion for one logical request, which
  may contain the bounded provider attempts, and records the result without implicitly releasing
  the approval. Refreshing another row never clears it.
  A successful retry is not proof of continuing freshness beyond normal cache rules.
- Every exclusion is visible with its reason and expiration; no candidate or exclusion asserts
  the company is delisted. Append sanitized audit events atomically with state transitions.
  A shared-password session is not an individually verified operator identity.

## Local operator tab

The fifth native Streamlit tab is opt-in and restricted to the same machine: bind the listener
to loopback and do not expose it through a proxy or tunnel. The deployment owner verifies the
listener and proxy/tunnel configuration and records deployment identity, time and evidence; the
required security review checks that evidence before enablement. Keep the verification record
under deployment-owner control, without secrets, and bind it to the reviewed deployment,
listener-configuration fingerprint and a passing review of the recorded verification. Reject
missing fields, non-passing reviews and deployment or listener mismatches. Mutations remain
disabled if the record is missing, invalid, known to be outdated, or for a different deployment
or listener. The trusted owner is responsible for preventing external tunnels, disabling
operator access before planned deployment or network changes and immediately upon discovering
exposure, and re-verifying the boundary with security review before re-enabling. The application
must reject a revoked or invalidated record on every mutation and fail closed if it cannot read
the record. A configuration flag or verification record alone is not proof that the boundary
remains intact and cannot detect an independently added tunnel. This deployment relies on the
trusted owner's operational controls; it does not claim continuous automatic detection or
automatic revocation of an undiscovered tunnel.

User sessions authenticate against a deployment-supplied, nonempty secret with no default;
reject whitespace-only secrets. Never commit, return, log or store the secret. Compare securely.
After five failures in any rolling 15-minute window, lock sign-in for 15 minutes from the fifth
failure. Enforce the limit atomically across all deployment sessions and restarts; if limiter
state is unavailable, deny sign-in. Expire authorization at 15 minutes idle or one hour total,
whichever comes first, and check authorization again on every mutation. An application restart
invalidates existing operator authorization and requires a new sign-in without resetting the
deployment-wide limiter. Ordinary investors have no operator authorization. Login, session lifecycle, concurrent access, failure handling and
the independently enforced loopback-only boundary require security review before enablement.
Operator review and release controls must be usable without hover at 1440px and 390px.
