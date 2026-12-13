# Feature Specification: Company Evidence Reset

**Feature Branch**: Unchanged; feature key `021-company-evidence-reset`

**Created**: 2026-12-06

**Status**: Draft

**Input**: Reset company and fundamental evidence and its permission-driven acquisition logic.
Automatically load cash-flow risk indicators, business description and model, competitive
advantages or moat, and orders or backlog. Remove financial scores and broader financial
metrics. Keep the existing Total Score column unavailable pending a later redesign. The owner
states that source rights have been granted and requests no additional runtime source-rights
implementation for company evidence.

## Scope and Existing Feature Ownership

This feature defines the target replacement; it does not claim that existing code or stored
data has already been removed or migrated. It supersedes conflicting company-evidence and
financial-scoring requirements in features [001](../001-market-leadership-screener/spec.md),
[002](../002-fundamental-grading-layout/spec.md), [006](../006-stock-table-columns/spec.md),
[011](../011-company-risk-evidence/spec.md), [012](../012-stock-industry-memberships/spec.md),
[013](../013-market-structure-service/spec.md), [014](../014-fundamental-score-evaluation/spec.md),
[017](../017-stock-detail-analysis/spec.md), and
[019](../019-detail-score-reading/spec.md), including their corresponding plans and tasks.
Those artifacts remain historical references for the superseded portions; unrelated
requirements remain in force. Implementation planning must identify affected contracts, data,
and pending work and provide a safe cutover.

Stock and ETF price retrieval, price-source controls, charts, classification, catalog
governance, and listing identity remain outside this reset, except for the temporary
ETF-representation testing workflow described below. Existing company-evidence
authorization machinery must not be required for the replacement; this does not remove
unrelated authorization or filesystem security. The constitution continues to require review
of provider terms and rights before publication or hosting.

The identity-matching clarifications below supersede any requirement for every match to be
manually reviewed; independently supported matching and unresolved-conflict safeguards
remain mandatory. The ETF preview adds a testing workflow without changing the existing
approval or publication rules owned by [008](../008-industry-representation-tools/spec.md)
and [010](../010-manifest-csv-catalogs/spec.md). Reconcile affected plans, contracts and
tasks with these clarifications before implementing either change.

## Clarifications

### Session 2026-12-10

- Q: If no independent company reference is already available, should the app try to find one automatically? → A: Use existing references or let the developer enter one; do not automatically fetch references.
- Q: Where should you be able to enter an independent company reference when a listing needs identity review? → A: In the app's identity-review screen.
- Q: If the automatic backup or cleanup fails at startup, what should remain usable? → A: Continue the new company-evidence workflow and report the failed cleanup.
- Q: How should the backup and removal of old company files be initiated at cutover? → A: The app performs cutover automatically on first startup.
- Q: What should happen to the old company-evidence and financial-score files when the replacement goes live? → A: Back up and remove old company-evidence and score files during cutover, preserving shared price-authority and valid identity records.
- Q: Which operating systems must the company-data timeout and worker-cleanup checks pass on before the new workflow is considered ready? → A: macOS, Linux and Windows must all pass.
- Q: How should the app confirm that a stock listing belongs to the right company before showing its company evidence? → A: Accept the match automatically when independently sourced identity evidence agrees; request review when evidence is missing or conflicts.
- Q: What should happen when you specify an ETF to test as an industry representation? → A: Test in a temporary preview; keep the current mapping unchanged until the candidate is explicitly approved.
- Q: What should the ETF preview show you to help decide whether the ETF represents the selected industry? → A: Show price and performance together with available ETF holdings, clearly identifying missing data.
- Q: How should you resolve a company match when the automatic identity check cannot confirm it? → A: Show the evidence and allow the developer to confirm a match supported by an independent reference; resolve conflicts before using it.
- Q: How long should a confirmed stock-to-company match be reused? → A: Reuse confirmed matches across sessions until the listing or supporting identity evidence changes or conflicts.
- Q: What evidence should be sufficient to automatically match a stock listing to a company? → A: A regulator-issued company identifier or independently verified company-controlled website from a trusted reference matches the provider's corresponding evidence.
- Q: If the data provider does not supply a company identifier or website, may you confirm the company match using an independent reference that identifies the exact listing and company? → A: Yes; allow developer confirmation using an independent reference linking the exact listing and company when available evidence does not conflict.
- Q: How should the ETF preview help you judge whether its holdings fit the selected industry? → A: Compare available holdings with industry membership; show matches, nonmatches, unknowns, available weights, and data limitations.
- Q: What should the app show if one cash-flow request succeeds but the other fails? → A: Show the available result marked partial and not confirmed as the latest, and offer retry for the failed request.
- Q: How should the stock list obtain company size after the old score-loading path is removed? → A: Use an existing eligible value only; do not make an extra request for company size.
- Q: How should an ETF outside the active verified catalog be tested? → A: Require an existing verified catalog listing for price data; otherwise identify the limitation and provide verification guidance.
- Q: How long may one company-data request run before the app stops it and reports a failure? → A: 10 seconds for the whole request after it starts.
- Q: After a company-data request reaches its 10-second limit, how long should the app allow to confirm that its local work has stopped before reporting a cleanup failure? → A: 2 additional seconds; report the timeout and start stopping at 10 seconds, and retain the slot until the stop is confirmed.
- Q: If the provider supplies a company identifier or website but it cannot be independently matched, should you still be able to confirm the company using an independent reference? → A: Yes, after successfully inspecting the provider response, when an independent reference links the exact verified listing and company and no available evidence conflicts.
- Q: How many company-data requests may wait when both workers are busy, and what happens when the queue is full? → A: Up to 8 per application process; remove obsolete queued work first, otherwise show an explicit busy state and offer targeted retry.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See Cash-Flow Risk on Opening a Stock (Priority: P1)

An investor opens a stock and automatically sees a cash-flow risk indication supported by
the relevant reported figures and periods, rather than a financial score.

**Why this priority**: Cash generation is central to the user's risk assessment.

**Independent Test**: Open controlled stock details containing positive, zero, negative,
missing, and failed cash-flow evidence and inspect the indication and supporting facts.

**Acceptance Scenarios**:

1. **Given** a stock is selected from Discovery or Find a stock, **When** its detail opens,
   **Then** acquisition of its cash-flow evidence starts automatically without a separate
   evidence-load action.
2. **Given** a dated cash-flow figure is available, **When** it is displayed, **Then** its
   value, measure, period, currency or units, and source are identifiable.
3. **Given** cash flow is zero or negative, **When** the indication appears, **Then** it
   distinguishes that reported result from missing evidence and identifies the relevant value.
4. **Given** cash-flow evidence is loading, missing, or retrieval fails, **When** the detail
   appears, **Then** it identifies the applicable state and does not present it as a
   satisfactory result.
5. **Given** one annual or quarterly cash-flow request fails and the other returns an
   interpretable value, **When** the result is displayed, **Then** its actual period and
   basis are shown with a partial-data warning that it is not confirmed as the latest,
   and the failed request can be retried.
6. **Given** an annual, quarterly or company-profile request runs for 10 seconds without
   finishing, **When** its time limit expires, **Then** the app reports a timeout, starts
   stopping the underlying local work, and keeps independent results available. If the
   stop is not confirmed within 2 additional seconds, it reports a cleanup failure and
   keeps the execution slot occupied until the stop is confirmed.

### User Story 2 - Understand the Company (Priority: P1)

An investor opens the same detail to read what the company does, its business model,
reported competitive advantages or moat, and orders or backlog where available.

**Why this priority**: Context complements the cash-flow evidence without requiring an
elaborate source-permission workflow.

**Independent Test**: Open a company with all four categories and another with partial or
failed evidence; compare the displayed categories, source attribution, and states.

**Acceptance Scenarios**:

1. **Given** the company detail opens, **When** evidence is available, **Then** it
   automatically shows the business description and model, competitive advantages or moat,
   and orders or backlog, each identified by category and source.
2. **Given** a category is missing or fails to load, **When** the detail appears, **Then**
   it identifies the affected category and state while retaining independently available
   evidence.
3. **Given** an evidence source has no company-specific claim for a category, **When** the
   category is displayed, **Then** the app marks it unavailable rather than inventing a
   moat, order book, or business fact.
4. **Given** a trusted independent reference and the provider agree on a regulator-issued
   company identifier or an independently verified company-controlled website for the
   selected listing, **When** the match is established, **Then** the app accepts it without
   manual review. Missing or conflicting identity evidence requires review and prevents
   attribution.
5. **Given** a match requires review, **When** the developer inspects the available evidence
   and enters or selects an independent reference in the app's identity-review screen,
   **Then** the developer can confirm a supported match; conflicts must be resolved before
   company facts are attached.
6. **Given** a confirmed match, **When** the developer returns in another session, **Then**
   it is reused while the listing and supporting identity evidence remain valid; a change or
   conflict requires the match to be checked again.
7. **Given** the provider supplies neither a company identifier nor a website, **When** the
   developer confirms an independent reference linking the exact verified listing to the
   company and available evidence does not conflict, **Then** company facts may be attached.
8. **Given** provider identity retrieval fails, **When** no valid confirmed association
   exists, **Then** the failure is not treated as proof that identity fields are absent and
   company facts are not attached.
9. **Given** a successfully inspected provider identity response supplies an identifier,
   website, or both but automatic matching cannot establish a match, **When** a developer
   confirms an independent reference linking the exact verified listing and company,
   **Then** the match may be accepted if no available evidence conflicts.

### User Story 3 - Use the Screener Without Financial Scores (Priority: P1)

An investor continues using the stock list and price views while the old financial scoring
and broad financial-metric display are retired.

**Why this priority**: The reset must not present obsolete scores or disrupt unrelated
price and discovery workflows.

**Independent Test**: Open the stock list and stock detail with previously computed financial
scores present and confirm that scores and broad financial metrics do not reappear.

**Acceptance Scenarios**:

1. **Given** the Discovery stock list opens, **When** it renders, **Then** the existing
   Total Score column remains in place and shows an explicit unavailable state for every
   row; it does not show a stale score or a replacement technical score.
2. **Given** a stock detail opens, **When** company evidence is displayed, **Then** old
   financial scores and the broader financial-metric and quarterly-history displays are
   absent; cash-flow figures needed to explain risk remain available.
3. **Given** a user opens a stock, **When** company evidence is unavailable, **Then**
   existing price charts and other unrelated stock-list columns remain usable according to
   their existing rules.
4. **Given** an existing eligible market-cap value for a verified listing, **When** the
   stock list renders, **Then** it shows the existing company-size category without an extra
   request; otherwise the category is unavailable.

### User Story 4 - Test an Industry ETF (Priority: P1)

A developer specifies an ETF for an industry and tests it in a temporary preview before
deciding whether to approve it as that industry's representation.

**Independent Test**: Preview a candidate for an industry that already has a mapping and
confirm that the candidate is identifiable while the current mapping remains unchanged.

**Acceptance Scenarios**:

1. **Given** an industry and an ETF candidate, **When** the developer tests the candidate,
   **Then** the preview identifies both the industry and ETF and shows available price,
   performance, and holdings without changing the current representation.
2. **Given** an ETF preview is incomplete or fails, **When** the developer inspects it,
   **Then** the affected result is identified and no mapping is changed.
3. **Given** a candidate has been tested, **When** the developer has not explicitly
   approved it, **Then** normal industry results continue using the existing mapping or
   existing unavailable state.
4. **Given** available ETF holdings, **When** the preview compares them with the selected
   industry's membership, **Then** it identifies matches, established nonmatches and
   unknowns, shows available weights, and identifies incomplete holdings or membership data.
5. **Given** a candidate has no active verified ETF listing in the catalog, **When** it is
   previewed, **Then** price and performance are unavailable, listing-verification guidance
   is shown, and the current representation remains unchanged.

### Edge Cases

- Changing stocks while acquisition is in progress must not show the previous company's
  evidence for the newly selected stock.
- A ticker or issuer match that cannot be established must result in an explicit identity
  limitation and a review request, not evidence attached to another company. A ticker or
  name alone does not establish a match.
- Missing currency, period, or other information required to interpret a cash-flow figure
  must be identified rather than guessed.
- A valid annual or quarterly result alongside a failed counterpart may be shown only as
  partial evidence, not as the confirmed latest result or a fully successful acquisition.
- A timed-out company-data request must not keep running unnoticed, publish a late result,
  or have its execution slot reused before its local work has stopped.
- Stale evidence, if presented, must be identified as stale; retrieval failure must not be
  concealed as a current successful result.
- Evidence in one category can be unavailable without suppressing valid independent categories.
- An invalid ETF candidate or unavailable test data must produce an explicit preview
  limitation, not replace the current industry representation.
- An ETF not represented by an active verified catalog listing cannot use the existing
  price path; identify the limitation and explain how to obtain listing verification.
- A holding with unresolved identity or insufficient membership coverage has unknown
  industry fit, not a presumed nonmatch; a partial holdings list is not the whole fund,
  and unknown completeness must not be presented as complete coverage.
- Source rights are not an application-level company-evidence approval workflow; this does
  not authorize bypassing access controls or provider usage limits.
- If backup or safe separation of shared records fails, cutover must report the failure
  and must not remove the affected legacy files. The new company-evidence workflow
  remains available without reading old financial evidence; unrelated workflows retain
  their existing safety checks.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST automatically request company evidence for the selected stock
  when its detail opens from Discovery or Find a stock, without a separate evidence-load action.
- **FR-002**: The system MUST show cash-flow risk evidence, including only the underlying
  cash-flow figures and periods needed to explain the indication.
- **FR-003**: The system MUST distinguish positive, zero, negative, missing, loading, and
  failed cash-flow evidence; missing or failed evidence MUST NOT imply positive cash flow.
  If one annual or quarterly request fails while the other returns an interpretable value,
  it MUST show the available value and its actual period and basis as partial, state that it
  is not confirmed as the latest, and offer retry of the failed request.
- **FR-004**: The system MUST identify each displayed cash-flow figure's measure, period,
  value, units or currency, and source, or explicitly identify any unavailable context.
- **FR-005**: The system MUST present available company business description and model,
  competitive advantages or moat, and orders or backlog as identifiable categories with
  source attribution.
- **FR-006**: The system MUST show loading, unavailable, and failure states for the affected
  evidence without suppressing independently available evidence.
- **FR-007**: The system MUST associate evidence with the selected verified company and
  MUST NOT present unmatched, ambiguous, or another company's evidence as its own. It MUST
  automatically accept a listing-to-company match when a trusted independent reference
  and the provider agree on a regulator-issued company identifier or an independently
  verified company-controlled website. When evidence is missing or conflicts, it MUST show
  the available evidence and request review rather than attach facts. After successfully
  inspecting the provider identity response, a developer MAY confirm a match when an
  independent reference links the exact verified listing to the company, regardless of
  whether the provider supplies neither, one, or both identity fields. Available conflicting
  evidence MUST be resolved before attribution. The app's identity-review screen MUST let
  the developer enter or select the independent reference needed for review. The system
  MUST use existing or developer-entered references and MUST NOT automatically fetch
  references from an external source.
  Confirmed matches MUST persist across sessions and be reused only while their listing and
  supporting identity evidence remain valid; changes or conflicts MUST trigger rechecking.
  References MUST identify their independent source, asserted listing/company relationship,
  supporting evidence and applicable dates; a ticker or name alone is insufficient. A
  failed provider identity request MUST NOT be treated as evidence that its fields are absent.
- **FR-008**: The system MUST remove Quality, Growth, Cash Flow and other fundamental
  scores, financial scorecards, and the broader financial metrics and quarterly-history
  displays from stock surfaces; cash-flow support required by FR-002 remains in scope.
- **FR-009**: The system MUST retain the existing Discovery Total Score column but display
  an explicit unavailable state for every stock, without calculating or displaying an old
  financial aggregate or substituting a technical score.
- **FR-010**: The replacement company-evidence workflow MUST NOT require per-source runtime
  permission assessments, approval records, or permission gates. Source rights review before
  publication or hosting remains governed by the constitution.
- **FR-011**: The transition MUST retire the existing company-evidence acquisition, data
  model, and permission-driven logic when no longer needed, and document treatment of
  existing stored evidence and dependent contracts before cutover. On the first app
  startup after cutover, it MUST automatically back up and remove old company-evidence
  and financial-score files, while preserving shared price-authority and valid identity
  records. Repeated or concurrent startups MUST NOT repeat a completed operation or
  corrupt an in-progress operation. A failed operation MUST be retried on a later startup.
  The backup MUST support rollback; if backup or safe separation fails, the affected files
  MUST NOT be removed and the failure MUST be reported while the new company-evidence
  workflow remains available without reading old financial evidence. It MUST NOT silently
  reuse incompatible old evidence.
- **FR-012**: The system MUST preserve unrelated price and ETF retrieval, price-source
  controls, charts, catalog and classification behavior, listing identity safeguards, and
  other stock-list columns.
- **FR-013**: The system MUST limit automatic acquisition to the selected stock's required
  evidence, reuse valid results on ordinary reruns, respect provider limits, and expose
  failures without silent provider switching or success-shaped stale fallbacks.
- **FR-014**: Evidence, identity-review and ETF-preview interfaces and their loading,
  unavailable, and failure states MUST be readable and operable on desktop and phone,
  without relying solely on hover or page-wide horizontal scrolling.
- **FR-015**: The developer MUST be able to specify an ETF for a selected industry and
  test it in a temporary preview that identifies the industry and candidate, shows available
  price, performance and holdings, and identifies missing data or test failures. It MUST
  compare available holdings with the selected industry's membership, distinguish matches,
  established nonmatches and unknowns, show available weights and disclose incomplete data.
  The preview MUST NOT decide suitability or change the current representation; an explicit
  approval is required before the candidate can become the active mapping. Price data
  requires an active verified catalog listing and the existing price authorization;
  otherwise the preview MUST explain the limitation and listing-verification path. A
  nonmatch requires evidence establishing exclusion; unresolved identity or insufficient
  membership coverage MUST be unknown. An incomplete or unknown holdings list MUST NOT be
  represented as the whole fund.
- **FR-016**: Company size MUST use only an already available finite positive market-cap
  observation bound to the same verified listing and established as USD under
  [019 FR-026](../019-detail-score-reading/spec.md); otherwise it MUST be unavailable.
  The system MUST NOT add a request or convert currency solely for this label.
- **FR-017**: Each company-profile, annual cash-flow and quarterly cash-flow request MUST
  have a 10-second limit measured from the start of its execution, excluding time queued.
  At expiry the system MUST report a timeout, start stopping the underlying local work,
  reject any late result, and preserve independently available results. If the stop is
  not confirmed within 2 additional seconds, it MUST explicitly report a cleanup failure
  and continue cleanup. It MUST NOT reuse the execution slot until the stop is confirmed.
  A timeout of the waiting interface alone is not proof that the work stopped, and local
  termination does not claim that a remote provider stopped processing a request.
- **FR-018**: The company-data queue MUST hold at most 8 waiting requests per application
  process, separate from active requests. Before reporting a full queue, the system MUST
  remove queued work made obsolete by its own session's changed context or generation.
  If the queue is still full, the affected request MUST show an explicit busy state with
  targeted retry; it MUST NOT displace valid work or silently retry.

### Key Entities

- **Selected stock**: The verified listing whose company evidence is currently requested;
  the company is not considered matched until identity checks succeed.
- **Company (issuer)**: The organization to which company evidence is attributed. A company
  can have more than one listing; a name or ticker alone does not establish its identity.
- **Instrument**: A cataloged security, such as a stock or ETF, identified separately from
  its issuer and potentially having more than one listing.
- **Listing**: An instrument's specific trading-venue record, identified separately from
  the instrument and its issuer.
- **Selected market-data provider**: The single runtime source for market-data requests;
  it is used for profile, cash-flow, price and ETF data where available.
- **Independent reference**: Existing or developer-entered evidence from a source
  independent of the selected market-data provider, supporting the relationship between
  an exact listing and its issuer. It is not itself a runtime market-data provider.
- **Cash-flow evidence**: A dated reported figure, its measure, value, units or currency,
  source, and the indication it supports.
- **Company context**: A source-attributed business, competitive-advantage, or orders/backlog
  claim associated with the selected company.
- **Evidence state**: The loading, available, missing, stale, failed, or identity-limited
  state of an evidence category.
- **ETF representation candidate**: An ETF specified for temporary testing against an
  exact industry, distinct from that industry's current approved representation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In controlled tests, opening a stock through each of the two entry points
  automatically starts acquisition for that stock without an additional load action.
- **SC-002**: In controlled positive, zero, negative, missing, loading, and failure cases,
  100% of cash-flow states are distinguished correctly and available supporting values
  identify their period and source. In each annual/quarterly partial-failure direction,
  the available result is labeled partial and not confirmed latest and the failed request
  can be retried.
- **SC-003**: In complete, partial, missing, and failure cases, each of the three company
  context categories displays its own available evidence or its explicit state, with no
  fabricated content.
- **SC-004**: In every tested stock-list row, Total Score is explicitly unavailable and no
  old or substituted score is shown; no retired financial scorecard or broad financial
  history is shown on tested stock details.
- **SC-005**: In tests of stock changes, identity ambiguity, and partial failures, no
  evidence is attributed to the wrong company and valid unrelated evidence remains visible.
  Controlled matching-evidence cases are accepted without manual review; missing or
  conflicting identity evidence prompts review and prevents attribution until a supported
  match is confirmed and any conflicts resolved. Controlled developer-confirmation tests
  cover successful provider responses with neither, one, and both identity fields, failed
  responses and conflicting evidence, including entering or selecting a reference in the
  app's review screen. Controlled tests demonstrate cross-session reuse and rechecking after
  changes or conflicts, and that no external reference lookup is performed.
- **SC-006**: In real-browser checks at 1440px desktop and 390px phone viewport widths, users
  can read and operate the affected evidence, identity-review and ETF-preview interfaces
  without clipping, page-wide horizontal scrolling or hover-only interactions.
- **SC-007**: In controlled tests of an existing mapping and an unmapped industry, testing
  an ETF identifies the candidate and industry and shows available price, performance and
  holdings without changing the active representation. Holdings comparison distinguishes
  matches, established nonmatches and unknowns and discloses available weights and incomplete
  data; missing data and failed tests are identified and leave the mapping unchanged.
- **SC-008**: Controlled stock-list tests show the correct company-size category for an
  existing eligible observation and unavailable for missing, mismatched, unverified or
  non-USD observations, without a request solely for company size.
- **SC-009**: In controlled tests of each company-profile, annual and quarterly request,
  work still running at 10 seconds after execution starts is timed out and local stopping
  begins; its slot is not reused until the stop is confirmed. If confirmation is absent
  2 seconds after expiry, a cleanup failure is reported and cleanup continues. An
  independently ready result remains visible and late results are rejected. These
  timeout and local-worker cleanup checks MUST pass on macOS, Linux and Windows before
  the new company-data workflow is considered ready.
- **SC-010**: Controlled queue tests fill the 8 waiting places with active requests
  separate, demonstrate that obsolete queued work is removed before rejecting new work,
  and verify that a still-full queue reports busy with targeted retry without displacing
  valid work or making an automatic retry.
- **SC-011**: Controlled cutover tests demonstrate first-startup backup and removal of
  old company-evidence and score files, restoration from backup, preservation of shared
  price-authority and valid identity records, and safe repeated and concurrent startups.
  When backup or separation fails, tests verify that affected files remain, the failure is
  reported, the new company-evidence workflow remains available without old financial
  evidence, and a later startup retries the incomplete operation.

## Assumptions

- The owner states that source rights have been granted. This statement does not itself
  document or replace the constitution's required pre-publication provider-rights review.
- The existing selected market-data source remains in use; no new provider or provider
  switching is authorized by this specification.
- Cash-flow risk is descriptive, not an investment recommendation or a claim of insolvency.
  The exact evidence and risk interpretation will be determined during planning from the
  available source data; missing facts must not be invented.
- The company-size column and its existing category rules remain; its label is unavailable
  when no eligible observation is already available. Other non-score list columns remain
  unchanged. The unavailable Total Score column is a deliberate placeholder until a later
  approved redesign.
- The implementation plan will define backup, retirement, safe removal and rollback for
  prior evidence without assuming that specification changes have altered running behavior.
