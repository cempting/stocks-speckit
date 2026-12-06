# Feature Specification: Detail Company Score Reading

**Feature Branch**: `019-detail-score-reading`

**Created**: 2026-11-18

**Status**: Draft

**Input**: User description: "017 — replace User Story 2’s detail-chart requirement and User Story 4’s dual-card requirement. Keep User Story 1 and the Discovery list score."

**Amendment 2026-11-23**: Improve stock and ETF price retrieval in existing views and the
company facts used by stock detail. Use the selected source, allow bounded additional
requests for the active view, and preserve the original score and chart requirements.

**Stock-list amendment 2026-11-23**: Change the contained-stock CAP Type presentation and add
evidence-based price-source failure diagnostics and a reviewed, persistent quarantine with an
opt-in, authenticated local operator tab. This supersedes this feature's earlier prohibition on
list-chrome changes, new tabs and new durable storage only for the scope defined below.

The [fetching contract](contracts/yfinance-fetching.md) and
[quarantine contract](contracts/stock-list-quarantine.md) retain the mandatory implementation
and deployment mechanisms for these requirements; moving those details out of this
specification does not relax them.

## Scope and Existing Feature Ownership

This feature changes what an investor sees on an opened stock detail. It removes two
[017](../017-stock-detail-analysis/spec.md) detail requirements and puts one company-score
reading in their place:

- User Story 2 no longer requires the detail chart to highlight consolidation intervals.
  Screening may keep 017's consolidation rule. That rule is not shown on the detail chart.
- User Story 4 no longer requires the detail to show the peer Total Score card and the
  fundamental pillar card together. Those two cards are not shown on stock detail.

It keeps:

- User Story 1's price, volume, and moving-average chart, including its ranges, colors, and
  gap handling.
- The Discovery contained-stock list score: each row still shows the peer Total Score from the
  one list cohort result, with the same industry-first and sector-fallback behavior.

Company size, profile, and quarterly financial history remain available on the detail. This
feature does not replace them. The amendment also improves existing stock and ETF price
requests and stock financial coverage; it does not add an ETF detail or ETF metadata workflow.
It does not add a market-regime card, a watchlist, alerts, or an insider-transaction ledger.
The operator-only local authentication flow and tab are expressly allowed by the stock-list
amendment; investor sign-in is not added. Except for CAP Type, explicit failed-history
presentation and the FR-028 symbol-equivalence notice, list chrome, industry ticker shortening,
Find a stock refresh behavior, peer-score formulas, and screening pass/fail results remain unchanged.

The saved stock-page reference is a layout model only. This feature does not copy that page's
name, mascot, editorial prose, byline, or trial prompts, and it does not claim to reproduce
that site's unpublished score.

## Clarifications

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

### User Story 1 - Read One Company Score on the Detail (Priority: P1)

As an investor opening a stock detail, I want one company-score reading instead of two score
cards, so I can see how the company's own reported facts score without confusing that reading
with the peer Total Score on the Discovery list.

**Why this priority**: The dual-card layout is the requirement being replaced. One readable
company score is the replacement's primary value.

**Independent Test**: Open a verified stock with partial reported facts and confirm the detail
shows one company score, no peer Total Score card, and no separate fundamental pillar card.

**Acceptance Scenarios**:

1. **Given** a verified stock detail opens from the Discovery list or from Find a stock,
   **When** enough reported facts exist to score at least one pillar, **Then** one company-score
   reading is visible without a separate score action. It shows an integer score from 0 to 100,
   a plain-language label, the earned and counted points, and the score's financial as-of period
   when established. Otherwise it says "financial period unavailable"; any retrieved-current
   multiple retains its separate provenance.
2. **Given** the detail is open, **When** the investor looks for the peer Total Score card or
   the fundamental pillar card, **Then** neither card is shown. The company score is not
   labeled as a peer Total Score and is not blended with peer percentiles.
3. **Given** the detail is open, **When** the investor looks for a market-regime card, **Then**
   none is shown.
4. **Given** the company score cannot be produced, **When** the detail is shown, **Then** the
   reading shows an explicit unavailable or failed state and a reason. It does not show 0 as a
   substitute for missing facts. A valid price chart, company profile, or quarterly history
   remains visible.
5. **Given** the price chart, profile, or quarterly history fails, **When** the detail is shown,
   **Then** that failure stays explicit and does not hide a valid company score.

---

### User Story 2 - See Which Facts Earned the Score (Priority: P1)

As an investor reading the company score, I want each pillar's points, missing facts, and
latest component readings, so I can tell what supported the score and what was left out.

**Why this priority**: A single number is not useful unless the investor can see the pillars
and the gaps that produced it.

**Independent Test**: Use controlled quarterly facts with one missing pillar and one missing
component. Confirm pillar points, exclusions, completeness, and component readings match the
scoring rules below.

**Acceptance Scenarios**:

1. **Given** facts are available for Quality, Growth, Cash flow, Stability, and Valuation,
   **When** the score is shown, **Then** each of those pillars shows earned points out of its
   nominal budget, a plain-language label, and how many of its defined facts were available.
2. **Given** Dividends or Ownership has no usable fact, **When** the score is shown, **Then**
   that pillar is labeled "Not counted", is omitted from the earned and counted totals, and is
   not shown as zero.
3. **Given** a counted pillar is missing one of its defined facts, **When** the pillar is shown,
   **Then** the missing fact is excluded rather than scored as zero, and the visible
   completeness count shows the gap. The remaining facts still share that pillar's nominal
   budget.
4. **Given** a component value is a reported zero or a negative number, **When** it is shown,
   **Then** it remains distinguishable from a missing fact. A reported zero may score at a
   defined low end. A missing fact may not.
5. **Given** a counted pillar is expanded or already visible, **When** the investor reads it,
   **Then** each available component shows its latest value, unit, period, and plain-language
   label, plus the threshold ends used to score it. A retrieved-current multiple shows its
   retrieval time and known or unknown observation date instead of an inferred period. That
   explanation is visible without hover and without leaving the detail.
6. **Given** valuation inputs are not meaningful, such as a price-to-earnings ratio on negative
   earnings, **When** valuation is scored, **Then** that component is not counted and is not
   stored as zero. Dated valuation snapshots remain distinct from quarterly operating facts.
7. **Given** a zero dividend yield and a positive payout ratio are both eligible and there is no
   explicit non-payer status, **When** Dividends is scored, **Then** the pillar is counted and
   both facts are scored; the reported zero is not treated as missing.

---

### User Story 3 - Keep the Price Chart and the List Score (Priority: P1)

As an investor moving between the Discovery list and a stock detail, I want the familiar price
chart and the list's peer Total Score to remain, so replacing the detail cards does not remove
the chart or the list comparison.

**Why this priority**: The request explicitly preserves User Story 1 and the Discovery list
score while removing the other two detail requirements.

**Independent Test**: Open the Discovery list, record each row's Total Score and cohort label,
open a listed stock, and confirm the detail chart still shows price, both averages, and volume,
with no consolidation shading. Return to the list and confirm the same Total Score result.

**Acceptance Scenarios**:

1. **Given** a stock has sufficient daily price and volume history, **When** its detail opens,
   **Then** the chart still shows the User Story 1 price series, 50-session average,
   150-session average, and aligned volume, with the same range choices and the same treatment
   of missing opens, highs, lows, and failed history.
2. **Given** one or more consolidation windows would qualify under the screening rule, **When**
   the detail chart is shown at any selected range, **Then** the chart does not shade, bracket,
   or label those windows, and it does not show "none detected" or "insufficient evidence" as
   chart text.
3. **Given** the Discovery contained-stock list is open, **When** its cohort result is
   available, **Then** each row still shows that result's peer Total Score and the list still
   names the industry or sector context. The company score is not shown on the list and does
   not change any row's Total Score.
4. **Given** a listed stock is opened and the investor returns to the list, **When** the list
   is shown again for the same cohort and cutoff and its underlying uses remain permitted,
   **Then** the Total Score result is the same result that was shown before the detail opened.
5. **Given** the list has no available Total Score, **When** a listed stock is opened, **Then**
   the list's non-score state remains explicit, and a valid company score on the detail is not
   copied back onto the list as a Total Score.
6. **Given** the detail is shown at a 1440px desktop width or a 390px phone width, **When** the
   chart and company score are both visible, **Then** they share no pixels and keep at least a
   16px gap, or the score stacks fully under the chart. Covering any part of the score with the
   chart fails. Explanations remain readable without hover, and the page does not require
   horizontal scrolling.

---

### User Story 4 - See How the Company Score Moved (Priority: P2)

As an investor judging whether the current score is new or persistent, I want the recent
quarterly path of the same company score, so I can see the direction without treating it as a
price forecast.

**Why this priority**: History adds context after the current score and the preserved chart are
in place. The detail is still useful without it.

**Independent Test**: Provide five scored fiscal quarters and confirm the history lists those
quarters, the integer change from the oldest to the newest, and no look-ahead valuation.

**Acceptance Scenarios**:

1. **Given** five recent fiscal quarters can be scored, **When** the detail opens, **Then** the
   reading shows those five scores from oldest to newest and the integer change from the oldest
   shown score to the latest.
2. **Given** fewer than five quarters can be scored, **When** history is shown, **Then** only
   the scoreable quarters appear and the shorter span is stated. Missing quarters are not
   filled with zero or with the current score.
3. **Given** only the current quarter can be scored, **When** the reading is shown, **Then** the
   current score remains and the change over time is explicitly unavailable.
4. **Given** a past quarter had no valuation snapshot, **When** that quarter's historical score
   is calculated, **Then** valuation is not counted for that quarter and today's price is not
   used to invent one.
5. **Given** the score history is visible, **When** the investor reads it, **Then** it is not
   drawn on the price chart and does not state a future return, breakout, or recommendation.

---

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

### User Story 6 - Use More Available Company Facts (Priority: P1)

As an investor opening a verified stock, I want the score to use more relevant facts available
from the selected source, so its completeness reflects evidence rather than omitted mappings.

**Independent Test**: With a verified stock fixture containing current assets, cash flow,
interest expense, valuation, ownership and dividend data, verify eligible derived components
are shown with units and provenance; missing or unsafe inputs remain excluded.

1. **Given** the source supplies comparable financial statements and current observations,
   **When** stock detail opens, **Then** it uses the defined score facts derivable from those
   inputs without inventing missing values.
2. **Given** an additional source request is needed for the open stock, **When** the request is
   permitted and bounded, **Then** its result is reused on an unchanged rerun and any failure
   is disclosed independently of the other detail sections.
3. **Given** a historical score point, **When** a fact's historical availability cannot be
   established, **Then** the fact is excluded rather than presented as known in the past.

### User Story 7 - Understand Freshness After a Failed Refresh (Priority: P1)

As an investor refreshing an active view, I want any retained data clearly identified as stale
when the refresh fails, so I can distinguish it from a successful current result.

**Independent Test**: Load a successful result, fail its refresh, and verify that a matching
result no more than 24 hours old is labeled stale with its retrieval time and failure reason;
older or differently scoped results are not shown as replacements.

1. **Given** an identical request succeeded at most 24 hours ago and refresh fails, **When**
   its retained result is displayed, **Then** it is labeled stale, the retrieval time and
   refresh failure are visible, and it is not represented as a successful refresh.
2. **Given** no eligible retained result exists, **When** refresh fails, **Then** the view shows
   the failure without presenting unrelated or expired data.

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

- No pillar has a usable fact. The company score is unavailable, not 0, and the reason is shown.
- A current score has usable facts but no established fiscal period. The score remains available
  and says "financial period unavailable"; any retrieved-current multiple keeps its retrieval
  time and known or unknown observation date. No period is inferred.
- A non-dividend pillar's only usable fact is a reported zero. That pillar is counted, the zero
  is labeled as reported, and completeness shows that fact as available. Dividends additionally
  requires a positive eligible dividend fact and no explicit non-payer status.
- A ratio's denominator is zero, negative, missing, or not comparable. That component is not
  counted. Valid underlying reported metrics remain visible in the quarterly history.
- Negative earnings make price-to-earnings not meaningful. That component is not counted.
  Other meaningful valuation components can still count.
- The company is explicitly a non-payer, or has no positive eligible dividend fact. Dividends
  are "Not counted", not a weak score. A zero yield alongside a positive eligible payout is
  counted unless the company is explicitly a non-payer.
- Insider ownership is absent from the selected source. Ownership is "Not counted". No insider
  transaction list is invented.
- Interest cover is absent. Stability can still be counted from debt-to-equity or the current
  ratio, and completeness shows the missing fact.
- Year-to-date cash flow, a restatement, a currency change, or a non-comparable quarter is
  present. The affected component is not counted until the observation is comparable, and the
  quarterly history keeps its existing limitation label.
- The latest quarter and other eligible current facts cannot be scored but an older quarter can.
  The current score stays unavailable. History does not promote the older quarter to "current".
- The price chart fails and the company score succeeds, or the reverse. Each state stays
  visible. Neither success hides the other failure.
- The Discovery list score fails or is insufficient. Opening detail does not turn that failure
  into a successful Total Score, and it does not block a valid company score.
- A narrow phone width cannot keep a 16px gap beside the chart. The score stacks fully under
  the chart rather than overlapping it.
- The investor changes the chart range among 1m, 3m, 6m, 12m, 18m, and 24m. Consolidation
  shading does not appear at any range.
- Two details are opened in sequence. The second stock's score, history, and chart do not keep
  the first stock's values.
- A provider returns an empty or ambiguous result instead of raising an error. It is not treated
  as proof that the instrument has no data; the affected result is explicitly unavailable.
- A retained result is older than 24 hours, belongs to another request or no longer has valid
  permissions. It is not shown as the failed request's fallback.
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

- **FR-001**: Stock detail MUST show one company-score reading when at least one pillar can be
  counted, without a separate score action, whether the stock was opened from the Discovery
  list or from Find a stock. The reading MUST identify the company and selected listing symbol
  and show the financial as-of period when established. Otherwise it MUST display "financial
  period unavailable" without inferring a fiscal period, alongside any retrieved-current
  provenance.
- **FR-002**: The detail MUST NOT show the peer Total Score card or the fundamental pillar card
  specified by 017 User Story 4. It MUST NOT show a market-regime card. The company score MUST
  NOT use peer percentiles, MUST NOT change peer-score formulas, and MUST NOT be presented as
  the Discovery list's Total Score.
- **FR-003**: The company score MUST be an integer from 0 to 100, calculated as the exact earned
  points divided by the counted pillar budgets, multiplied by 100, and rounded half up. Half up
  means a non-negative value ending in exactly .5 rounds away from zero. If no pillar can be
  counted, the score MUST be unavailable rather than 0.
- **FR-004**: The reading MUST show the rounded-half-up earned points, the counted budget, and
  the resulting score in one visible statement of the form "{earned} of {counted} counted
  points = Company score {score}". The displayed earned integer is for explanation. The score
  itself MUST use the exact earned sum before that display rounding.
- **FR-005**: Counted pillars MUST use these nominal budgets: Quality 30, Growth 20, Cash flow
  10, Stability 10, Valuation 10, Ownership 15, and Dividends 10. A pillar with no usable
  component is "Not counted" and MUST be omitted from both earned points and the counted
  budget. A missing component MUST NOT be scored as zero.
- **FR-006**: Within a counted pillar, the available components MUST share the nominal budget
  equally. Each component score MUST be a straight line from 0 points at its low end to its
  full component budget at its high end. A value at or beyond an end MUST stay at 0 or at the
  full component budget. The pillar's exact earned points are the sum of those component scores. The pillar
  display MUST round that sum half up to an integer. The overall score MUST continue to use
  the exact sum. Completeness MUST show available facts out of defined facts beside the
  pillar points and MUST be visible without hover.
- **FR-007**: Component ends, where the first value scores 0 and the second scores full points,
  MUST be: gross margin 0% and 70%; operating margin 0% and 30%; net margin 0% and 20%; return
  on equity or invested capital 0% and 30%; revenue growth and diluted-EPS growth −10% and 35%;
  free-cash-flow margin −10% and 25%; current ratio 0.6 and 2.5; interest cover 1x and 8x;
  free-cash-flow yield 0% and 8%; dividend yield 0% and 6%; insider ownership 0% and 10%.
  These ends are reversed because lower is better: debt-to-equity 2.0 scores 0 and 0.2 scores
  full points; price-to-earnings 55 scores 0 and 8 scores full points; price-to-sales 10 scores
  0 and 1 scores full points; enterprise-value-to-EBITDA 30 scores 0 and 8 scores full points;
  dividend payout 90% scores 0 and 25% scores full points. Positive free or operating cash flow
  scores full points for that sign component, and a non-positive reported value scores 0.
  Debt-to-equity uses a ratio, not a percent.
- **FR-008**: Defined components MUST be: Quality — gross margin, operating margin, net margin,
  and return on equity or else return on invested capital; Growth — revenue growth, diluted-EPS
  growth, and EPS consistency; Cash flow — free-cash-flow margin and the sign of free or
  operating cash flow; Stability — debt-to-equity, current ratio, and interest cover;
  Valuation — price-to-earnings, price-to-sales, enterprise-value-to-EBITDA, and
  free-cash-flow yield; Ownership — insider ownership percent, only when the selected source
  provides usable evidence; Dividends — dividend yield and payout, subject to FR-009.
  EPS consistency is the share of up to eight comparable quarters with positive year-over-year
  diluted-EPS growth. Zero of those quarters scores 0 and all of them score full points. If
  fewer than four comparable quarters exist, EPS consistency is not counted.
- **FR-009**: A price-to-earnings value on negative or missing earnings is not meaningful and
  MUST NOT be counted. Dividends MUST be uncounted if the company is explicitly a non-payer or
  neither eligible dividend yield nor eligible payout is positive. Otherwise the pillar MUST
  count its eligible components, including a reported zero yield when payout is positive.
  Missing insider ownership MUST leave Ownership uncounted. The feature MUST NOT add an insider
  transaction ledger to fill that gap.
- **FR-010**: Overall and pillar labels MUST follow the exact earned share of the applicable
  budget, before display rounding:
  below 40% Weak, from 40% up to but not including 60% Mixed, from 60% up to but not including
  80% Good, and 80% or more Strong. Uncounted pillars use "Not counted" rather than a strength
  label. The reading MUST also name the strongest and weakest counted pillars by earned share,
  including ties, and MUST state that the reading describes reported facts and is not a
  recommendation. It MUST NOT predict price, a breakout, or a future return.
- **FR-011**: Each available component MUST show its latest value, unit, period, plain-language
  label, and scoring ends in secondary text beside that component. A retrieved-current multiple
  instead shows its actual retrieval time and any known observation date, or states that the
  observation date is unknown, without presenting a fiscal period as its observation date.
  Reported zero, negative,
  missing, and not-meaningful states MUST remain distinguishable. Up to eight available
  quarterly values MAY be shown oldest to newest. They MUST NOT be imputed.
- **FR-012**: When more than one fiscal quarter can be scored, the reading MUST show up to five
  most recent scoreable quarters from oldest to newest and the integer change from the oldest
  shown score to the latest. A quarter that cannot be scored MUST be omitted, not zero-filled.
  A past quarter MUST NOT use a later valuation snapshot. If only one quarter can be scored,
  the change MUST be explicitly unavailable. This history MUST NOT be drawn on the price chart.
- **FR-013**: The detail price chart MUST keep 017 User Story 1: one price and volume chart,
  the 50-session and 150-session averages when available, the same red and green session
  treatment, the same six ranges with 6m initial, and the same explicit gaps and failures.
  Changing stocks MUST NOT leave the previous stock's chart or score visible.
- **FR-014**: The detail chart MUST NOT shade, bracket, or label consolidation windows, and
  MUST NOT present "none detected" or "insufficient evidence" as chart text. This feature MUST
  NOT change the screening consolidation rule, its pass/fail result, or its evidence states.
- **FR-015**: The Discovery contained-stock list MUST keep its peer Total Score, one cohort
  result per list, industry-first and sector-fallback behavior, and explicit non-score state.
  Existing fundamental loads needed for that cohort remain permitted only for verified,
  authorized identities and uses; they are distinct from additional financial acquisition
  for the open detail. Preserve a peer-score result only while its underlying uses remain
  permitted. Denied or revoked uses MUST NOT authorize affected acquisition, cache reuse or
  scoring; this includes every score dependent on an affected input in the shared cohort,
  even if the score's own row remains permitted. An affected score without permitted required
  inputs MUST have an explicit non-score state. A denial limited to CAP display MUST NOT by
  itself suppress an independently permitted peer score.
  The company score MUST NOT appear on that list, replace a row's Total Score, or be written
  back to the list when a detail opens or closes. Find a stock has no multi-stock score list
  and MUST NOT gain one.
- **FR-016**: A company-score failure MUST remain explicit and MUST NOT hide a valid chart,
  profile, or quarterly history. A chart, profile, or quarterly failure MUST remain explicit
  and MUST NOT hide a valid company score. A list-score failure MUST NOT be presented as a
  successful company score, and a company score MUST NOT be presented as a repaired list score.
- **FR-017**: At 1440px and 390px widths, the price chart and the company-score reading MUST
  share no pixels and keep at least a 16px gap, or the reading MUST stack fully under the
  chart. Essential values and explanations MUST be readable without hover and operable by
  touch. The page MUST NOT require horizontal scrolling. A wide quarterly series MAY scroll
  inside its own visible region.
- **FR-018**: Company-score inputs MUST use accepted financial facts and eligible valuation
  observations from the application's currently selected permitted source. A source-provided
  current multiple MAY be used in the current score when its definition and other eligibility
  rules are established; it MUST be labeled retrieved-current with its retrieval time and
  disclose an unknown observation date when applicable. Retrieval time is not its observation
  date. Historical use requires an observation dated no later than the cutoff and proof of
  availability by that cutoff. Bounded additional requests for the active view are allowed.
  Missing coverage MUST be disclosed. Another source MUST NOT be silently substituted to fill
  a pillar.
- **FR-019**: Stock and ETF price acquisition MUST request only active-view symbols and periods,
  reuse equivalent fresh data, bound concurrency and retries, and preserve existing price,
  adjustment, volume, identity and listing-continuity semantics. Active-view requests include
  reviewed basket constituents and benchmarks as well as directly displayed stocks and ETFs;
  each requested symbol MUST retain its verified listing identity through acquisition.
- **FR-020**: Batch acquisition MUST retain each independently successful symbol and explicitly
  identify each failed, missing or ambiguous symbol. An ambiguous empty response MUST NOT be
  reported as confirmed business absence or cached as a successful result.
- **FR-021**: Stock financial acquisition MUST expose available source facts needed by FR-008,
  including current assets, cash flow, interest expense, valuation, ownership and dividend
  facts where supported, with identity, units and period, observation or retrieval provenance
  as applicable. Derive only from comparable, documented inputs; absent or invalid facts remain
  excluded.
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
- **FR-023**: After a failed refresh, a previously successful, permitted result for the exact
  same request MAY be displayed for up to 24 hours after retrieval, only with a visible stale
  label, retrieval time and failure reason. It MUST NOT be represented as a successful refresh,
  silently substituted into a fresh calculation, or reused across identities or permissions.
- **FR-024**: Historical scores MUST exclude any fact for which availability by the historical
  cutoff cannot be established. Fetch time, a fiscal period end, and a nearby chart close alone
  MUST NOT be treated as proof of the observation or publication date of a current multiple.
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

- **Company Score Reading**: The selected listing's current 0–100 company score, label, earned
  points, counted budget, as-of period, and non-advisory sentence.
- **Score Pillar**: One of Quality, Growth, Cash flow, Stability, Valuation, Ownership, or
  Dividends, with a nominal budget, earned points, completeness, label, and counted or
  not-counted status.
- **Score Component**: One defined fact inside a pillar, with its period, unit, value,
  scoring ends, and availability. A reported zero is a value. A missing or not-meaningful fact
  is not a value.
- **Score History Point**: The same company score recomputed at an earlier fiscal quarter
  using only facts and valuation snapshots available for that quarter.
- **List Total Score**: The existing peer score shown on a Discovery stock row. It is a
  different result from the company score and stays on the list.
- **Detail Price Chart**: The existing single price, moving-average, and volume chart. It no
  longer carries consolidation interval annotations.

## Success Criteria *(mandatory)*

### Measurable Outcomes

These outcomes remain release gates until their required tests and reviews provide evidence.
An unperformed or inconclusive check is not a pass. Any criterion requiring review before a
specific action, such as operator enablement, must also be satisfied before that action.

- **SC-001**: In a scripted review of 10 verified stock details with mixed complete and missing
  facts, reviewers identify the company score, its label, and every counted or uncounted pillar
  within 60 seconds on at least 9 details.
- **SC-002**: For those same 10 details, the displayed earned points, counted budget, pillar
  completeness, and 0–100 score match the scoring rules with no missing fact treated as zero.
- **SC-003**: In a scripted task with 10 investors unfamiliar with this detail, at least 9 can
  correctly say that the Discovery list Total Score stayed on the list, that the detail no
  longer shows two score cards, and that the company score is not the list's peer score.
- **SC-004**: On 10 stocks with at least one qualifying consolidation window, the detail chart
  shows price, both averages when available, and volume, and shows no consolidation shade or
  consolidation label at any of the six ranges.
- **SC-005**: At both 1440px and 390px, the chart and company score do not overlap on 10
  sampled details. Phone users can read the score, a pillar explanation, and the chart range
  control without hover and without page-wide horizontal scrolling.
- **SC-006**: When score history has five scoreable quarters, the shown change equals the
  latest score minus the oldest shown score on every sampled detail. No sampled history point
  uses a valuation snapshot dated after that quarter.
- **SC-007**: In a five-symbol mixed stock/ETF fixture, a failed symbol is explicitly identified
  and every other successful symbol remains available; an unchanged fresh rerun makes zero
  additional remote calls.
- **SC-008**: For fixture inputs with all required derivation inputs, each newly supported score
  fact has the expected value, unit and provenance; with missing or invalid inputs it is excluded.
- **SC-009**: In refresh-failure fixtures, only a matching, permitted last success no more than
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

- The dual-card replacement applies to every stock detail, including Find a stock, because
  017 User Story 4 applied to stock detail rather than only to Discovery. The peer Total Score
  remains on the Discovery list only.
- Removing consolidation from the detail chart does not remove it from screening. Investors
  who need that screening result still use the screening workflow, not the detail chart.
- Nominal pillar budgets follow the visible structure of the saved reference page. Dividend's
  budget was not shown there because it was uncounted, so this feature uses 10, matching the
  other small pillars. Component ends reuse the thresholds already accepted for stock-detail
  fundamentals, mapped from a 1–10 display onto 0 through full points. Interest-cover ends are
  1x and 8x. Insider-ownership ends are 0% and 10%. These are product defaults, not a copy of
  the reference site's unpublished formula.
- A missing fact is excluded, even where the reference example showed an unavailable valuation
  pillar as 0 out of 10. Excluding gaps matches the existing rule that missing evidence must
  not be zero-filled. Completeness makes the gap visible.
- Ownership is scored only from an eligible insider-ownership percentage supplied by the
  selected source. A bounded request for that percentage is allowed; an insider-transaction
  ledger remains out of scope.
- Score history uses up to five fiscal quarters. Component trends use up to eight quarters
  when the selected source supplies comparable evidence. Coverage is not guaranteed.
- The company score does not replace company profile, market capitalization, or the quarterly
  financial table. Those remain visible and keep their existing limitation labels.
- Labels Weak, Mixed, Good, and Strong are product defaults chosen so a score of 23 is Weak,
  as in the reference example's overall reading. They are not that site's per-pillar labels.
- The reading is descriptive evidence, not investment advice, a forecast, or a trading
  instruction.
