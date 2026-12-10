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
governance, and listing identity are outside this reset. Existing company-evidence
authorization machinery must not be required for the replacement; this does not remove
unrelated authorization or filesystem security. The constitution continues to require review
of provider terms and rights before publication or hosting.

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

### Edge Cases

- Changing stocks while acquisition is in progress must not show the previous company's
  evidence for the newly selected stock.
- A ticker or issuer match that cannot be established must result in an explicit identity
  limitation, not evidence attached to another company.
- Missing currency, period, or other information required to interpret a cash-flow figure
  must be identified rather than guessed.
- Stale evidence, if presented, must be identified as stale; retrieval failure must not be
  concealed as a current successful result.
- Evidence in one category can be unavailable without suppressing valid independent categories.
- Source rights are not an application-level company-evidence approval workflow; this does
  not authorize bypassing access controls or provider usage limits.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST automatically request company evidence for the selected stock
  when its detail opens from Discovery or Find a stock, without a separate evidence-load action.
- **FR-002**: The system MUST show cash-flow risk evidence, including only the underlying
  cash-flow figures and periods needed to explain the indication.
- **FR-003**: The system MUST distinguish positive, zero, negative, missing, loading, and
  failed cash-flow evidence; missing or failed evidence MUST NOT imply positive cash flow.
- **FR-004**: The system MUST identify each displayed cash-flow figure's measure, period,
  value, units or currency, and source, or explicitly identify any unavailable context.
- **FR-005**: The system MUST present available company business description and model,
  competitive advantages or moat, and orders or backlog as identifiable categories with
  source attribution.
- **FR-006**: The system MUST show loading, unavailable, and failure states for the affected
  evidence without suppressing independently available evidence.
- **FR-007**: The system MUST associate evidence with the selected verified company and
  MUST NOT present unmatched, ambiguous, or another company's evidence as its own.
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
  existing stored evidence and dependent contracts before cutover. It MUST NOT silently
  reuse incompatible old evidence.
- **FR-012**: The system MUST preserve unrelated price and ETF retrieval, price-source
  controls, charts, catalog and classification behavior, listing identity safeguards, and
  other stock-list columns.
- **FR-013**: The system MUST limit automatic acquisition to the selected stock's required
  evidence, reuse valid results on ordinary reruns, respect provider limits, and expose
  failures without silent provider switching or success-shaped stale fallbacks.
- **FR-014**: Evidence and its loading, unavailable, and failure states MUST be readable
  and operable on desktop and phone, without relying solely on hover.

### Key Entities

- **Selected stock**: The verified listing and company whose evidence is currently requested.
- **Cash-flow evidence**: A dated reported figure, its measure, value, units or currency,
  source, and the indication it supports.
- **Company context**: A source-attributed business, competitive-advantage, or orders/backlog
  claim associated with the selected company.
- **Evidence state**: The loading, available, missing, stale, failed, or identity-limited
  state of an evidence category.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In controlled tests, opening a stock through each of the two entry points
  automatically starts acquisition for that stock without an additional load action.
- **SC-002**: In controlled positive, zero, negative, missing, loading, and failure cases,
  100% of cash-flow states are distinguished correctly and available supporting values
  identify their period and source.
- **SC-003**: In complete, partial, missing, and failure cases, each of the three company
  context categories displays its own available evidence or its explicit state, with no
  fabricated content.
- **SC-004**: In every tested stock-list row, Total Score is explicitly unavailable and no
  old or substituted score is shown; no retired financial scorecard or broad financial
  history is shown on tested stock details.
- **SC-005**: In tests of stock changes, identity ambiguity, and partial failures, no
  evidence is attributed to the wrong company and valid unrelated evidence remains visible.
- **SC-006**: At 1440px desktop and 390px phone viewport widths, users can read and operate
  the affected evidence and status displays without clipping or hover-only interactions.

## Assumptions

- The owner states that source rights have been granted. This statement does not itself
  document or replace the constitution's required pre-publication provider-rights review.
- The existing selected market-data source remains in use; no new provider or provider
  switching is authorized by this specification.
- Cash-flow risk is descriptive, not an investment recommendation or a claim of insolvency.
  The exact evidence and risk interpretation will be determined during planning from the
  available source data; missing facts must not be invented.
- Company size and other existing non-score list columns remain unchanged; the unavailable
  Total Score column is a deliberate placeholder until a later approved redesign.
- The implementation plan will define migration, retirement, and safe handling of prior
  evidence without assuming that specification changes have altered running behavior.
