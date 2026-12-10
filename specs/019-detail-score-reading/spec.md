# Feature Specification: Detail Company Score Reading

> **021 reset precedence:** Requirements below for company financial scores, broad financial
> history and company-specific source-rights gates are superseded by
> [021](../021-company-evidence-reset/spec.md). Keep the independent price-fetching,
> price-source approval, reviewed listing and quarantine requirements. This notice does not
> claim the application has been migrated.

**Feature Branch**: `019-detail-score-reading`

**Created**: 2026-11-18

**Status**: Draft

**Input**: User description: "017 — replace User Story 2’s detail-chart requirement and User Story 4’s dual-card requirement. Keep User Story 1 and the Discovery list score."

**Amendment 2026-11-23**: Improve stock and ETF price retrieval in existing views and the
company facts used by stock detail. Use the selected source, allow bounded additional
requests for the active view. The original score requirements are superseded by 021;
the applicable chart requirements remain.

**Stock-list amendment 2026-11-23**: Change the contained-stock CAP Type presentation and add
evidence-based price-source failure diagnostics and a reviewed, persistent quarantine with an
opt-in, authenticated local operator tab. This supersedes this feature's earlier prohibition on
list-chrome changes, new tabs and new durable storage only for the scope defined below.

The [fetching contract](contracts/yfinance-fetching.md) and
[quarantine contract](contracts/stock-list-quarantine.md) retain the mandatory implementation
and deployment mechanisms for these requirements; moving those details out of this
specification does not relax them.

## Scope and Existing Feature Ownership

Retain stock and ETF price acquisition, reviewed price-source authority, stock-list CAP presentation, diagnostics and the optional reviewed quarantine defined below. The detail chart keeps 017's price, volume and moving averages, but does not show consolidation annotations; screening remains independent. [021](../021-company-evidence-reset/spec.md) supersedes detail and list financial scores, broad financial history and company-specific source-rights gates. See its contracts for automatic selected-company evidence.

The saved stock-page reference is a layout model only. Do not copy its product name, mascot, editorial prose, byline or trial prompts. This cleanup does not claim that 021 has been implemented.

## Clarifications

These dated decisions are historical; their company-score and company-permission portions are superseded by 021. Price, identity, quarantine and operator safeguards remain applicable. The [pre-reset specification](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/019-detail-score-reading/spec.md) preserves the full record.

### Session 2026-11-24

- Q: If a temporary provider error exposes a valid retry wait in one place but another exposed set of retry instructions cannot be read, should the app retry automatically? → A: Stop automatic retries for known rate-limit errors; for other classified retryable errors, honor the visible wait within the existing limits. Deliberate retry remains available.
- Q: When a temporary provider error exposes an empty set of retry instructions but another set cannot be read, should the app retry automatically? → A: No; stop automatic retries and show the failure, with deliberate retry available.
- Q: Which reviewed catalog revision must authorize a price request or cached-price reuse?
  → A: The current authoritative reviewed catalog revision. Reject a superseded revision even
  when the listing mapping is unchanged; an unavailable catalog or mismatched listing ID,
  provider symbol or revision fails explicitly.
- User-provided clarification: preserve peer-score results only while their underlying uses
  remain permitted. Test CAP-display denial separately from denial or revocation affecting
  peer-score inputs, including blocked cache reuse and acquisition for affected uses.
- User-provided clarification: distinguish the existing Discovery cohort's required,
  authorized fundamental loads from additional detail-company acquisition; do not add a
  CAP fetch or company-score batches.
- Q: If the source does not label the market-cap value's currency directly, what can establish that the value is in USD? → A: Accept a direct USD designation or a documented source rule connecting the value to an available USD currency field; otherwise show unavailable.
- Q: What evidence should be required before a stock's market capitalization receives a CAP label? → A: Use an existing positive value only when its verified listing binding and USD denomination are established; otherwise show unavailable. Do not convert currency or add a fetch.
- Q: How should success criteria that have not yet been verified be handled? → A: Keep the current criteria as release gates and verify them after implementation; do not claim they pass without evidence.
- Q: How should the specification handle its technology-specific implementation details? → A: Move implementation mechanisms into the plan and contracts while preserving required behavior and security boundaries.
- Q: What should the app do if an error exposes two different retry-wait instructions? → A: Stop automatic retries and show the failure; deliberate retry remains available.
- Q: What should the app do when it knows a request was rate-limited but the provider library does not expose whether a retry instruction was sent? → A: Stop automatic retries and show the failure; deliberate retry remains available.
- Q: How should a deployment owner record and revoke reviewed permission to use a price provider? → A: Use trusted local administration in the existing source-assessment system, independent of the optional quarantine tab.
- Q: Should the app apply an additional total waiting-time limit across retries, beyond the existing attempt limit and 10-second maximum for each provider-requested wait? → A: No; retain the attempt limit and per-wait cap without an additional total-time limit.
- Q: Where should the app obtain permission to fetch, cache and display prices? → A: Use the existing reviewed source-assessment system with explicit price permissions; missing or denied approval blocks the affected use.
- Q: How should the app handle a provider's retry instruction when it cannot understand the requested wait? → A: Support the required delay and date forms specified in the fetching contract; stop automatic retries and show the failure when an instruction is unreadable.
- Q: How should default retry delays be reconciled with provider retry instructions? → A:
  Honor a valid provider wait up to 10 seconds, using the longer of that wait and the default
  delay; do not retry automatically when the provider wait exceeds 10 seconds.
- User-provided clarification: an identical dotted ticker and provider symbol does not verify
  dot-to-hyphen equivalence; require an explicitly reviewed dotted-to-hyphen pairing for the
  same listing. Test the notice on stock details and verify a deliberate retry reaches the
  price source despite an eligible cached value, without disturbing another successful symbol.
- Q: Which dotted symbols should show the unverified-equivalence notice when they appear in an active view? → A: Displayed stock, ETF and benchmark symbols; do not add new symbol displays solely for the notice.
- Q: What should happen to an authorized operator session when the app restarts? → A: Invalidate authorization and require sign-in again; preserve the deployment-wide sign-in lockout.
- User-provided clarification: carry explicit retry intent separately from refresh and diagnostic;
  retry selected failures individually within the documented bounds without disturbing successes.
  One logical quarantine retry may include the bounded provider attempts.
- Q: How should the app disclose that it cannot verify a dotted ticker's equivalent spelling? → A: Show a visible notice beside each affected symbol in the active view.
- Q: How should the dividend pillar be treated when the reported dividend yield is zero but the payout ratio is positive, with no explicit non-payer status? → A: Count the pillar using both eligible facts; zero yield alone, without a positive dividend fact, remains not counted.

### Session 2026-11-23

- User-provided clarification: distinguish a labeled retrieved-current multiple from a
  historically dated observation; require proof for historical use.
- User-provided clarification: retain the existing T025 baseline and add a separate
  workflow-level baseline and comparison without treating mocked calls as measured remote calls
  or inventing a pre-change baseline.
- User-provided clarification: assign the specified ten-detail, ten-investor, six-range and
  viewport reviews to tasks and retain unresolved reviews as release gates.
- User-provided clarification: document and validate batch and retry choices, supporting
  evidence, and a conservative fallback policy.
- User-provided clarification: show "financial period unavailable" when a current score has no
  established fiscal period, alongside applicable retrieved-current provenance; do not infer one.
- User-provided clarification: test the chosen batch, timeout, delay, retry and fallback limits.
- User-provided clarification: measure actual workflow reuse and record any absent price
  cache without adding one to fabricate the baseline.
- User-provided clarification: test provider compatibility, document migration and versioning
  if needed, and include the sampled score-history check in the review.
- User-provided clarification: amend feature 019; use XL at $50 billion; implement a separate
  reviewed persistent quarantine; automatically convert a dot share class only when the
  verified catalog explicitly confirms equivalence.
- User-provided clarification: quarantine review expiry is at most seven days; provide a
  dedicated opt-in operator tab authenticated using a deployment-supplied shared secret, with
  mutation restricted to locally controlled private deployment, not public hosts.
- Q: Where should the operator tab be allowed to receive connections? → A: Same machine only,
  with no externally accessible proxy or tunnel; enforce the boundary as the quarantine contract specifies.
- Q: Who should verify and record the same-machine-only network boundary before operator
  controls are enabled? → A: The deployment owner verifies and records evidence, and the
  required security review checks it before enablement.
- Q: What limits should protect operator sign-in and the resulting session? → A: Five failed
  attempts within 15 minutes lock sign-in for 15 minutes; authorization expires after
  15 minutes idle or one hour total.
- User-provided clarification: reuse validated per-symbol successes across overlapping batches
  only when the complete request identity and current permissions match; verify subset reuse,
  mismatches and targeted refresh with the existing A-to-B fixture.
- Q: How should the operator workflow handle a tunnel that another process might add after the
  deployment has been reviewed? → A: Trust the deployment owner to prevent external tunnels,
  disable operator access before planned changes and immediately upon discovering a breach,
  and reverify before re-enabling; no continuous detection is claimed.
- User-provided clarification: carry verified listing, mapping revision and current permission
  context through the per-symbol cache boundary. Enrich the post-change T025 fixture with
  explicitly synthetic reviewed identities and permissions while preserving its original
  symbols, windows, sequence and recorded baseline.
- User-provided clarification: adapt the T045 workflow fixture to the changed provider contract
  without altering its workload or recorded baseline, and document fixture differences. Verify
  each affected provider and wrapper, and make the CAP and quarantine exceptions explicit in
  the plan and detail contract.

## User Scenarios & Testing *(mandatory)*

### User Stories 1 and 2 - Company Score

Superseded by [021](../021-company-evidence-reset/spec.md); financial scores and their components are not shown on stock surfaces.

### User Story 3 - Keep the Price Chart and Stock List (Priority: P1)

The detail retains 017's price and volume, 50/150-session averages, six ranges and explicit history gaps. It does not show consolidation shading, brackets, length labels or related chart status text; screening is unchanged. At 1440px and 390px chart, controls and replacement company evidence remain readable without overlap or hover-only disclosure. The list retains its five columns and shows `Unavailable` for Total Score under 021. Reuse matching list-row chart history where covered.

### User Story 4 - Score History

Superseded by [021](../021-company-evidence-reset/spec.md).

### User Story 5 - Load Active-View Stock and ETF Prices Reliably (Priority: P1)

As an investor opening an existing stock or ETF view, I want its prices loaded efficiently and
independently, so a failed symbol does not hide other usable results.

**Independent Test**: Request a mixed active-view stock and ETF fixture batch, fail one symbol,
and verify the other symbols remain available; an unchanged rerun makes no new provider call.

1. **Given** a view needs several verified stock or ETF symbols, **When** prices are requested,
   **Then** only the symbols and periods required by that view are requested and duplicate
   requests are avoided.
2. **Given** a batch contains an unavailable symbol, **When** other symbols load successfully,
   **Then** successful results remain visible and the unavailable symbol has a reason and retry.
3. **Given** a request is rate-limited or times out, **When** retries are exhausted, **Then**
   the failure remains explicit and a later deliberate retry can recover.
4. **Given** the same view reruns with a fresh identical result, **When** its inputs are
   unchanged, **Then** it reuses that result without another remote price request.
5. **Given** the reviewed catalog has changed or cannot be verified, **When** an older price
   request is reused or forced, **Then** a superseded revision, mismatched listing or unavailable
   catalog prevents the affected reuse or acquisition with an explicit reason, even if the
   previous mapping appears unchanged.

### User Story 6 - Broad Company Facts

Superseded by [021](../021-company-evidence-reset/spec.md).

### User Story 7 - Understand Freshness After a Failed Refresh (Priority: P1)

As an investor refreshing price data in an active view, I want any retained data clearly identified as stale
when the refresh fails, so I can distinguish it from a successful current result.

**Independent Test**: Load a successful result, fail its refresh, and verify that a matching
result no more than 24 hours old is labeled stale with its retrieval time and failure reason;
older or differently scoped results are not shown as replacements.

1. **Given** an identical request succeeded at most 24 hours ago and refresh fails, **When**
   its retained result is displayed, **Then** it is labeled stale, the retrieval time and
   refresh failure are visible, and it is not represented as a successful refresh.
2. **Given** no eligible retained result exists, **When** refresh fails, **Then** the view shows
   the failure without presenting unrelated or expired data.

Company-evidence refresh follows the separate 021 acquisition contract.

### User Story 8 - Read Capitalization and Resolve Failed Stock Loads (Priority: P1)

As an investor, I want concise CAP Type labels and clear, independent stock-load failures,
so I can read the list and retry affected stocks without losing successful rows.

1. **Given** an eligible positive market capitalization in USD, **When** the contained-stock
   row is shown, **Then** CAP Type is S below $2B, M from $2B to under $10B, L from $10B
   to under $50B, or XL from $50B, and the label has the same font size as the ticker symbol.
   The existing observation must be bound to the same verified listing and its USD denomination
   must be established. Missing, invalid, unverified or ineligible values remain visibly
   unavailable; no currency conversion or additional fetch is used for this label.
2. **Given** a batch contains an empty or failed symbol, **When** the list is shown, **Then**
   successful stock rows remain usable and the affected row shows an explicit reason and
   deliberate retry without claiming an unverified delisting.
3. **Given** a qualified symbol-specific diagnostic reports no timezone or no price data,
   **When** it is displayed, **Then** the observed reason and query window are distinguished
   from its possible causes; ambiguous batch emptiness remains ambiguous.
4. **Given** a dot share-class spelling, **When** a provider symbol is selected, **Then**
   a dot-to-hyphen conversion is permitted only with verified catalog evidence that it
   identifies the same listing; ambiguous exchange suffixes are never silently rewritten.
   When a dotted ticker's dot-to-hyphen equivalence is not verified, a notice beside that
   displayed stock, ETF or benchmark symbol in the active view explains that the verified
   provider symbol is used unchanged. The notice does not present a successful load as a
   failure, and it does not require adding a symbol display solely to show the notice.

### User Story 9 - Review Temporary Quarantine (Priority: P2)

As an authorized local operator, I want to review and temporarily exclude an evidenced failing
request, so recurring loads avoid a known issue without permanently hiding a valid listing.

1. **Given** a reported failure, **When** it is recorded, **Then** it is a candidate only and
   does not itself suppress requests or assert permanent inactivity.
2. **Given** a reviewed candidate, **When** an authenticated operator approves a scoped
   exclusion, **Then** only the recorded provider, verified listing, symbol and date-window
   scope are suppressed, for an explicitly selected expiry no more than seven days after
   approval. Affected rows show the reason and review expiry and permit deliberate retry.
3. **Given** an exclusion expires, is released, or no longer matches identity or scope,
   **When** a request is made, **Then** it is not blocked by that exclusion. A successful
   explicit retry is not silently treated as a release: the operator must review and release it.
4. **Given** the operator tab is not explicitly enabled and configured in a locally controlled
   private deployment, **When** the application runs, **Then** the tab and privileged review
   actions are unavailable. When the optional service is disabled, price workflows continue
   without quarantine reads or candidate writes. A shared operator password is supplied through
   deployment secrets, never hardcoded. Operator access is restricted to the same machine by
   an independently enforced local-only boundary, with no externally accessible proxy or tunnel.
   The deployment owner verifies and records evidence of that boundary; the required security
   review checks it before privileged controls are enabled.

   The existing tabs remain `Discovery`, `Industry Deep-Dive`, `Yahoo Classification Preview`,
   and `Find a stock`. When enabled, the fifth tab is `Quarantine Review`.

### Edge Cases

- Chart and company-evidence failures remain independent; missing evidence is never a successful result.
- At phone widths, chart, controls and replacement evidence reflow without overlap.
- The investor changes the chart range among 1m, 3m, 6m, 12m, 18m, and 24m. Consolidation
  shading does not appear at any range.
- Two details are opened in sequence. The second stock's evidence and chart do not keep the first stock's values.
- A provider returns an empty or ambiguous result instead of raising an error. It is not treated
  as proof that the instrument has no data; the affected result is explicitly unavailable.
- A retained price result is older than 24 hours, belongs to another request or no longer has valid
  price permissions. It is not shown as the failed request's fallback.
- A price-specific source assessment is missing, unreviewed, expired, revoked or denies the
  intended use. The affected cache reuse, source acquisition or other use fails explicitly;
  approval for company financial facts alone does not authorize prices.
- The authoritative reviewed catalog is unavailable, the request's revision is superseded, or
  its listing ID or provider symbol does not match that catalog. Price acquisition and reuse
  fail explicitly, including forced requests and retained stale-price display. A catalog
  revision change makes older price entries ineligible even if their mappings are unchanged.
- A new session, concurrent sign-in, or application restart does not reset a deployment-wide
  operator lockout. If the limiter cannot be checked or updated, sign-in fails closed.
- An application restart invalidates existing operator authorization. A new sign-in is required,
  subject to the restart-persistent deployment-wide sign-in limiter.
- A classified retryable failure contains an unreadable provider retry instruction. Automatic
  retries stop and the failure remains visible rather than guessing a shorter wait.
- An error exposes different retry waits through its available metadata.
  Automatic retries stop and the failure remains visible; deliberate retry remains available.
- A non-rate-limit retryable error exposes an empty readable set of retry instructions and
  another exposed set cannot be read. Automatic retries stop and the failure remains visible;
  deliberate retry remains available.
- A valid retry wait is visible but another exposed set of retry instructions cannot be read.
  A known rate-limit failure stops automatic retries; another classified retryable failure
  follows the visible wait and existing retry limits. Deliberate retry remains available.
- A known rate-limit failure has unavailable retry-instruction metadata. Whether an instruction
  existed is unknown; stop automatic retries and show the failure, with deliberate retry available.
- A tunnel added outside the application may not be detected automatically. The trusted owner
  disables operator access immediately upon discovering exposure and reverifies the boundary
  and obtains review before re-enabling it.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Superseded by [021](../021-company-evidence-reset/spec.md).
- **FR-002**: Do not show a peer Total Score card, a fundamental pillar card or a market-regime card. All other financial scores are superseded by 021.
- **FR-003**: Superseded by [021](../021-company-evidence-reset/spec.md).
- **FR-004**: Superseded by [021](../021-company-evidence-reset/spec.md).
- **FR-005**: Superseded by [021](../021-company-evidence-reset/spec.md).
- **FR-006**: Superseded by [021](../021-company-evidence-reset/spec.md).
- **FR-007**: Superseded by [021](../021-company-evidence-reset/spec.md).
- **FR-008**: Superseded by [021](../021-company-evidence-reset/spec.md).
- **FR-009**: Superseded by [021](../021-company-evidence-reset/spec.md).
- **FR-010**: Superseded by [021](../021-company-evidence-reset/spec.md).
- **FR-011**: Superseded by [021](../021-company-evidence-reset/spec.md).
- **FR-012**: Superseded by [021](../021-company-evidence-reset/spec.md).
- **FR-013**: The detail price chart MUST keep 017 User Story 1: one price and volume chart,
  the 50-session and 150-session averages when available, the same red and green session
  treatment, the same six ranges with 6m initial, and the same explicit gaps and failures.
  Changing stocks MUST NOT leave the previous stock's chart or company evidence visible.
- **FR-014**: The detail chart MUST NOT shade, bracket, or label consolidation windows, and
  MUST NOT present "none detected" or "insufficient evidence" as chart text. This feature MUST
  NOT change the screening consolidation rule, its pass/fail result, or its evidence states.
- **FR-015**: Superseded by [021](../021-company-evidence-reset/spec.md).
- **FR-016**: Chart and company-evidence failures remain independent; follow the 021 evidence contract.
- **FR-017**: At 1440px and 390px, chart, controls and company evidence remain readable and operable without overlap, clipping, page-wide horizontal scrolling or hover-only disclosure.
- **FR-018**: Superseded by [021](../021-company-evidence-reset/spec.md).
- **FR-019**: Stock and ETF price acquisition MUST request only active-view symbols and periods,
  reuse equivalent fresh data, bound concurrency and retries, and preserve existing price,
  adjustment, volume, identity and listing-continuity semantics. Active-view requests include
  reviewed basket constituents and benchmarks as well as directly displayed stocks and ETFs;
  each requested symbol MUST retain its verified listing identity through acquisition.
- **FR-020**: Batch acquisition MUST retain each independently successful symbol and explicitly
  identify each failed, missing or ambiguous symbol. An ambiguous empty response MUST NOT be
  reported as confirmed business absence or cached as a successful result.
- **FR-021**: Superseded by [021](../021-company-evidence-reset/spec.md).
- **FR-022**: Each reusable remote result MUST have explicit freshness and request identity.
  A normal rerun MUST reuse a matching fresh result; refresh MUST target only the affected
  request and MUST NOT cache failures as successes. A validated fresh per-symbol success MAY
  be reused across overlapping batches only when provider, verified listing, authoritative
  symbol, mapping revision, window, parameters, data format and applicable permissions match.
  Verified listing, mapping revision and current permission context MUST be available for each
  request and reuse decision; missing, invalid or denied context MUST NOT authorize reuse or a
  remote request. Before price acquisition or reuse, the listing ID, authoritative provider
  symbol and mapping revision MUST match the current authoritative reviewed catalog. An
  unavailable catalog, mismatch or superseded revision MUST fail explicitly, including for
  forced requests and retained stale-price display. A new catalog revision makes price entries
  from earlier revisions ineligible even when a listing's mapping is unchanged; callers must
  use the current reviewed identity rather than silently accepting the old one.
  Reuse MUST preserve the original retrieval time
  and MUST NOT transfer an excluded or failed result as a success.
  The existing reviewed source-assessment system MUST provide explicit approval for the
  selected source's price data and each applicable use, including collection, normalized
  retention, display and derived use. Company-financial-fact approval alone MUST NOT be
  treated as price approval. Check the current assessment for the intended uses before
  cache reuse, acquisition and other affected uses; missing, unreviewed, expired, revoked
  or denied approval MUST fail the affected use explicitly.
  A trusted deployment owner MUST be able to record, update and revoke reviewed price
  permissions using local administration independent of the optional quarantine
  tab. Approval MUST require actual review evidence and MUST NOT be created automatically.
  Protect administrative access and assessments under deployment-owner control; failed or
  conflicting updates MUST remain explicit and MUST NOT grant permission.
- **FR-023**: After a failed price refresh, a previously successful, permitted price result for the exact
  same request MAY be displayed for up to 24 hours after retrieval, only with a visible stale
  label, retrieval time and failure reason. It MUST NOT be represented as a successful refresh,
  silently substituted into a fresh calculation, or reused across identities or permissions.
- **FR-024**: Superseded by [021](../021-company-evidence-reset/spec.md).
- **FR-025**: Performance improvements MUST be verified by comparing provider-call counts on
  representative active-view fixtures against a documented baseline. Unchanged fresh reruns
  MUST add zero remote calls; timings are reported without claiming a guaranteed percentage.
  A separate workflow-level comparison MUST identify the measured reuse, provider and mocked
  acquisition calls, the baseline revision and any prior changes. Mocked acquisition calls MUST
  NOT be reported as measured remote requests; an unavailable pre-change baseline MUST NOT be
  invented.
- **FR-026**: The contained-stock CAP Type MUST use the S/M/L/XL thresholds in User Story 8
  only for an existing finite positive market-cap observation bound to the same verified
  listing and established as USD. USD is established by a direct designation for the value
  or a documented source rule connecting the value to an available USD currency field;
  ticker and exchange alone are not evidence of denomination. A missing, non-USD or unknown
  denomination, or missing, mismatched or unverified listing binding, MUST make the label
  unavailable. The feature MUST NOT convert currency or add a fetch for the label. Other
  existing unavailable and placeholder rules remain in effect. The label MUST match the
  rendered ticker font size at desktop and phone widths without relying on hover.
- **FR-027**: The selected price source MUST preserve successful symbols alongside explicit
  failed outcomes. Batch emptiness alone MUST remain ambiguous. A bounded, deliberate
  selected-symbol diagnostic MAY classify an observed known failure without inferring permanent
  inactivity.
  Explicit retry MUST be distinct from ordinary refresh and diagnostic actions. For selected failed symbols, retry MUST make
  one-symbol acquisition calls within the documented retry bounds, without invalidating unrelated
  successes or automatically fanning out an exhausted batch.
  When a classified retryable failure supplies a retry instruction, the source integration MUST
  understand the delay and date forms specified in the fetching contract. Use the longer of the
  requested wait and the default delay when the wait is at most 10 seconds; do not retry automatically when it
  exceeds 10 seconds. Consider all publicly available instructions as specified in the fetching
  contract; conflicting waits MUST stop automatic retries and surface the failure. An unreadable
  instruction also MUST stop automatic retries and surface the failure. A visible instruction
  MUST NOT be ignored because another source of metadata is empty. If no instruction is visible
  and one exposed set of metadata is readable and empty while another cannot be read, stop
  automatic retries and show the failure with deliberate retry available, including for
  non-rate-limit failures. If a valid instruction is visible but another exposed set cannot be
  read, stop automatic retries for a known rate-limit failure; for another classified retryable
  failure, honor the visible instruction under the existing wait and retry limits. Deliberate
  retry remains available. Use the default delay when the absence of an instruction is confirmed,
  or when no metadata is inspectable for another classified retryable failure. If a known
  rate-limit failure has no visible instruction and relevant metadata is unavailable, stop
  automatic retries and show the failure with deliberate retry available. Do not treat
  unavailable metadata as proof the provider sent no instruction.
  The configured retry limit applies to the number of retries; there is no additional total
  waiting-time budget across them.
- **FR-028**: Provider-symbol normalization MUST preserve reviewed listing identity. Convert
  a dot share-class spelling only when the catalog explicitly verifies the equivalent provider
  symbol for that same listing through a reviewed pairing of the dotted spelling and its
  corresponding hyphenated spelling. Identical dotted ticker and provider-symbol values do not
  verify that equivalence. If equivalence is unverified, use the verified provider symbol
  unchanged. For each
  dotted stock, ETF or benchmark ticker displayed in the active view whose dot-to-hyphen
  equivalence is not verified, the view MUST show a visible notice beside the affected symbol
  explaining that the verified provider symbol is used unchanged because equivalence is
  unverified. Do not add a symbol display solely to show the notice. The notice MUST remain
  readable without hover, MUST NOT classify a successful load as failed, and MUST NOT claim
  delisting. Do not infer that a dot denotes a share class or infer exchange suffix meanings.
- **FR-029**: Durable quarantine records MUST record failure candidates independently of
  successful price data. Only authenticated operator review can activate a narrowly scoped
  exclusion. Each approval requires evidence, scope, timestamp, reason and an expiry at most
  seven days after approval; release, expiry, explicit retry, changed identity and changed
  window MUST be handled without silent suppression or permanent delisting claims. A deliberate
  retry bypasses only its selected exclusion for one logical request, which may contain the
  bounded provider attempts; it does not release the exclusion.
- **FR-030**: A dedicated operator tab MUST be opt-in, authenticated with a deployment-supplied
  shared secret, and limited to the same machine by an independently enforced boundary, with no
  externally accessible proxy or tunnel. The deployment owner MUST verify the connection and
  proxy/tunnel configuration, record the deployment identity, verification time and evidence without
  secrets, and obtain the required security review before enablement. A deployment-controlled
  verification record MUST identify the reviewed deployment, connection configuration,
  verification evidence and a security-review pass for that verification. Missing required
  fields, a non-passing review or a deployment or connection-configuration mismatch make it
  invalid. An enablement flag or record alone is not proof of network isolation. The trusted deployment
  owner MUST prevent external tunnels, disable operator access before planned deployment or
  network changes and immediately upon discovering exposure, and reverify the boundary and
  obtain review before re-enabling. The application cannot guarantee continuous detection of
  independently added tunnels. Operator mutations MUST remain disabled when the record or
  review is missing, invalid, or known to be outdated, or when a deployment or connection-configuration
  mismatch is detected. It MUST fail closed if enabled configuration or required verifiable
  local-only deployment controls are absent. An empty or whitespace-only secret MUST be rejected.
  Five failed sign-in attempts within a rolling 15-minute window MUST lock sign-in for
  15 minutes from the fifth failure. The limit MUST be enforced consistently across concurrent
  deployment sessions and survive application restarts; an unavailable limiter MUST fail sign-in closed.
  Authorization MUST expire after 15 minutes of inactivity or one hour after sign-in,
  whichever occurs first. An application restart MUST invalidate existing operator
  authorization and require a new sign-in without resetting the deployment-wide limiter.
  Secrets MUST NOT be logged, stored in quarantine records, or committed. Disabled quarantine
  MUST not block normal price requests or create candidate records. It MUST NOT grant investors
  operator rights.

### Key Entities

- **Detail Price Chart**: The selected-listing price, moving-average and volume chart; it has no consolidation annotations.
- **Total Score Column**: The retained Discovery column; all rows show `Unavailable` under 021.
- **Price Request and Quarantine**: Exact listing-bound request, per-symbol outcome and reviewed temporary exclusion defined in the fetching and quarantine contracts.

## Success Criteria *(mandatory)*

### Measurable Outcomes

These outcomes remain release gates until their required tests and reviews provide evidence.
An unperformed or inconclusive check is not a pass. Any criterion requiring review before a
specific action, such as operator enablement, must also be satisfied before that action.

- **SC-001**: Superseded by [021](../021-company-evidence-reset/spec.md).
- **SC-002**: Superseded by [021](../021-company-evidence-reset/spec.md).
- **SC-003**: Superseded by [021](../021-company-evidence-reset/spec.md).
- **SC-004**: On 10 stocks with at least one qualifying consolidation window, the detail chart
  shows price, both averages when available, and volume, and shows no consolidation shade or
  consolidation label at any of the six ranges.
- **SC-005**: At 1440px and 390px, validate chart, controls and company evidence without overlap, clipping or hover-only disclosure.
- **SC-006**: Superseded by [021](../021-company-evidence-reset/spec.md).
- **SC-007**: In a five-symbol mixed stock/ETF fixture, a failed symbol is explicitly identified
  and every other successful symbol remains available; an unchanged fresh rerun makes zero
  additional remote calls.
- **SC-008**: Superseded by [021](../021-company-evidence-reset/spec.md).
- **SC-009**: In price refresh-failure fixtures, only a matching, permitted last success no more than
  24 hours old is displayed, and every such display includes its timestamp and failure.
- **SC-010**: Record baseline and amended provider-call counts for the same representative
  active-view sequence; the amended implementation performs fewer calls over that sequence.
- **SC-011**: Boundary fixtures around $2B, $10B, and $50B produce S/M/L/XL as specified,
  fixtures verify the required listing binding and USD evidence and unavailable cases, and
  browser checks at 1440px and 390px confirm ticker-sized labels without clipping.
- **SC-012**: Mixed-result and controlled-time quarantine fixtures prove scope, approval,
  expiry at seven days or less, explicit retry, recovery and no suppression from unreviewed
  failures; no success or inactive status is inferred from ambiguous emptiness. Explicit
  retry fixtures prove one-symbol acquisition calls for selected failures, documented retry
  limits and preservation of unrelated successes. A controlled UI-to-provider fixture proves
  that an explicit retry reaches the price source despite an eligible matching cached value.
- **SC-013**: Deterministic operator fixtures prove the five-attempt deployment-wide lockout
  across new sessions, concurrent attempts and restart; they prove both session-expiry
  boundaries across new sessions and concurrent attempts before restart and after a new
  sign-in, and prove that restart invalidates existing authorization and requires reauthentication.
  Missing, invalid or outdated verification evidence and empty secrets prevent privileged
  mutations; an independently verified same-machine-only deployment remains a security release gate.
- **SC-014**: In the recorded T025 A, unchanged A, subset B, A-return fixture, matching fresh
  per-symbol successes under one unchanged current catalog revision require exactly one
  provider invocation in total. With the current catalog revision unchanged, identity,
  permission, window and parameter mismatches and targeted refresh do not reuse an ineligible
  success or invalidate unrelated symbols. Separately, fixtures verify that changed bindings,
  superseded catalog revisions and unavailable catalog authority block cached reuse and forced
  acquisition, including when a mapping is unchanged by the revision change. The post-change
  fixture adds explicitly synthetic
  reviewed identity and permission context while preserving the original symbols, windows and
  sequence; the previously recorded baseline remains unchanged and is not represented as having
  included that context.
- **SC-015**: For displayed stock, ETF and benchmark tickers with an unverified dot-to-hyphen
  equivalence, fixture and browser checks at 1440px and 390px show the notice beside each
  affected symbol without hover, preserve the verified provider symbol unchanged, and do not
  mark a successful load as failed. Checks include stock details opened from Discovery and
  Find a stock, and an identical dotted ticker/provider-symbol pair without reviewed
  dot-to-hyphen equivalence. A verified equivalence does not show the unverified-equivalence
  notice.

## Assumptions

- Removing consolidation from detail does not remove its screening rule or evidence states.
- Company evidence and financial-score retirement follow [021](../021-company-evidence-reset/spec.md); price authority, reviewed identity, CAP presentation and quarantine remain under this feature.
