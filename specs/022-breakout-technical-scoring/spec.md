# Feature Specification: Stock and Industry Breakout Scoring

**Feature Branch**: `022-scoring-system-and-filtering`

**Created**: 2026-12-13

**Status**: Draft — design reconciliation required

**Input**: Score stocks and industries using volatility-adaptive consolidation, consolidation
duration, recent price breakouts above resistance, the 50- and 150-session simple moving averages,
unusually high volume, and an upward-sloping 50-session average.

## Clarifications

### Session 2026-12-13

- Technical scores appear separately in stock and industry detail views; the stock table's
  Total Score remains unavailable.
- A breakout is worth 50% of the score, a recent volume spike 25%, and a rising 50-session
  average 25%; recency is the last five days.
- Longer consolidation breaks ties rather than changing the component weights. Consolidations
  may last from one week to one year.
- Use the existing industry-relative consolidation windows rather than the retired heartbeat
  detector. Keep existing screening unchanged.
- For an industry representation, compare its windows with the exact industry's reviewed
  member-stock median, requiring at least five valid members.
- For a stock, use the selected verified industry. If the stock has multiple verified
  memberships and no industry is selected, let the user choose one; if none is available,
  show the score as unavailable.
- Evaluate qualifying windows at historical cutoffs before the breakout and retain the
  five-trading-session breakout and recency limits. Load the reviewed peer history required
  for those historical medians.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assess a Stock's Technical Setup (Priority: P1)

As an investor, I want a stock's technical score and its supporting chart evidence so I can
compare breakout setups without mistaking the score for a prediction.

**Why this priority**: An explainable stock assessment is the core value of the feature.

**Independent Test**: Assess controlled stock histories with and without each signal and verify
the total, component contributions, evidence dates and unavailable states.

**Acceptance Scenarios**:

1. **Given** complete daily price and volume history with a detected consolidation and a recent
   breakout, **When** the user inspects the stock, **Then** a 0–100 technical score and all
   component contributions and observations are visible.
2. **Given** equally scored assessments with different qualifying consolidation durations,
   **When** their scores are compared, **Then** the longer consolidation is identified as the
   stronger tie-breaker without changing either score.
3. **Given** a stock with insufficient or invalid required evidence, **When** it is assessed,
   **Then** no total is presented, the affected evidence and reason are identified, and any
   independently valid evidence remains visible.

### User Story 2 - Assess an Industry's Technical Setup (Priority: P1)

As an investor, I want the same understandable assessment for an industry's approved
representation, so I can compare industry setups before investigating individual stocks.

**Why this priority**: The requested scoring applies to industries as well as stocks.

**Independent Test**: Assess an approved industry ETF with controlled history, an industry
without an approved representation and an approved basket lacking comparable volume.

**Acceptance Scenarios**:

1. **Given** an approved effective industry ETF with complete evidence, **When** its industry is
   assessed, **Then** the same scoring rules apply and the ETF and observation date are identified.
2. **Given** no approved effective representation or insufficient comparable evidence,
   **When** the industry is assessed, **Then** its total is unavailable with the reason and no
   other instrument is silently substituted.

### User Story 3 - Understand and Compare Signals (Priority: P2)

As an investor, I want to see which conditions contributed to a score, so I can distinguish
consolidation, resistance, breakout, moving-average trend and volume evidence.

**Why this priority**: A number without its supporting conditions can mislead.

**Independent Test**: Compare known pass, fail and boundary cases, and inspect results on desktop
and phone without depending on hover.

**Acceptance Scenarios**:

1. **Given** an assessment in a stock or industry detail view, **When** the user examines its
   evidence, **Then** the detected
   interval, duration and corridor, breakout date and resistance when present, moving averages,
   slope, volume ratio and component points are labeled.
2. **Given** the same complete evidence, **When** stock and industry assessments are compared,
   **Then** equal signal inputs produce equal component points, irrespective of representation type.
3. **Given** a phone-width screen, **When** the user accesses an assessment and its explanation,
   **Then** text and controls remain readable and touch-operable without clipping or page-wide
   horizontal scrolling; a wide table may scroll within its own container.

### Edge Cases

- Short histories, missing sessions or invalid prices or volumes make affected evidence
  insufficient; unknown evidence is not treated as a failed signal or a zero score.
- A flat or suspended instrument is not automatically a valid consolidation; use the existing
  industry-relative window rules and expose insufficient or truncated history.
- A stock with no verified industry or a window with fewer than five valid peer histories is
  insufficient. Multiple memberships without a selected industry require a user choice.
- A close exactly at resistance is not a breakout; a close exactly at either moving average is
  not above it and does not qualify for breakout points. A flat 50-session average is not rising.
- A volume ratio of exactly 2.0 qualifies; a missing or nonpositive baseline does not.
- A previously detected breakout followed by a latest close at or below resistance is not an
  active recent breakout, even if its historical event remains visible.
- Splits and other corporate actions must not create spurious signals from inconsistent price
  adjustments or volume units.
- An approved basket without valid, comparable price and volume evidence has no total score.
  Do not invent a basket-volume proxy or substitute an ETF.
- Missing, stale, failed or mismatched data and a changed representation must not produce a
  fresh-looking assessment using unrelated or obsolete evidence.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Assess individual verified stock listings and exact, effective approved industry
  representations using the same transparent 0–100 technical score. Identify the assessed
  listing or representation, its source, observation date, and freshness.
- **FR-002**: Show technical scores and their explanations separately in existing stock and
  industry detail views. The stock comparison table's Total Score remains unavailable as required
  by [021](../021-company-evidence-reset/spec.md); do not replace it or restore a financial score.
- **FR-003**: Reuse the `industry-range-windows-v1` rule in
  [017](../017-stock-detail-analysis/contracts/consolidation-windows.md), including its six
  calendar windows, peer medians, evidence requirements and longest-checkable-window rule.
  At each historical cutoff, calculate the applicable median using all computable reviewed
  member-stock histories for the exact selected industry at that cutoff; at least five must
  be valid. Apply the same window rule to an industry's exact approved representation against
  its own member-stock medians. No fixed-percent, parent, sector or stock-only fallback is
  permitted.
- **FR-004**: Use only completed daily sessions and, for each historical window cutoff,
  information available by that cutoff. A qualifying base is the longest checkable window
  only when that window qualifies under the existing rule. For equal scores, prefer the
  assessment whose qualifying window contains more observed sessions; an assessment with no
  relevant window sorts after one with a window. If duration is also tied, preserve a
  deterministic identity order. Display duration as tie-breaking evidence; it does not change
  component points.
- **FR-005**: Define a breakout event as a completed close strictly above a preceding detected
  interval's upper corridor within five sessions after the interval ends, where the preceding
  completed close was at or below that corridor. Count only the first such crossing after each
  interval. A breakout is recent if its event is among the latest five completed sessions,
  inclusive, and the latest close
  remains strictly above that corridor and above both the 50- and 150-session averages. Award
  50 points for a qualifying recent breakout, otherwise zero. If multiple intervals and events
  qualify, use the most recent event and then the latest-ending interval; show its date,
  resistance and interval. If none qualify, use the most recent interval ending on the
  assessment session or within the preceding five sessions for duration context, if one exists.
- **FR-006**: Compare the latest completed close with the 50- and 150-session simple moving
  averages including that close; report whether it is strictly above each average as part of the
  breakout evidence. The averages do not carry separate points.
- **FR-007**: Evaluate volume on each of the latest five completed sessions against the mean of
  the preceding 20 completed sessions, excluding the evaluated session. Award 25 points if at
  least one ratio is at least 2.0; otherwise zero. Show the largest ratio and its date.
- **FR-008**: Compare the latest 50-session simple moving average to the corresponding average
  five completed sessions earlier. Award 25 points if it is strictly higher, otherwise zero.
- **FR-009**: Sum the three component contributions and display the total and component points.
  A total is available only when all required
  evidence is sufficient, valid, current and internally comparable. Distinguish an observed
  absent signal from an unassessable signal.
- **FR-010**: Show the evidence underlying each available contribution, and identify missing
  observations and actionable failure or freshness limitations. Do not label volume as proof of
  institutional buying, a score as a forecast, or any result as personalized trading advice.
- **FR-011**: Use the exact industry ETF or approved basket and effective dates governed by
  [008](../008-industry-representation-tools/spec.md); no parent, sector, arbitrary stock or
  unapproved candidate may stand in. A basket is scored only when comparable required evidence,
  including volume, is available for that exact approved representation.
- **FR-012**: Preserve existing price charts, company evidence, navigation, independent technical
  filters, and industry membership. Changes to existing score-related contracts must be explicitly
  reconciled during planning; no retired financial score is restored.
- **FR-013**: Make the assessment and explanatory evidence usable on desktop and phone, with
  touch-operable controls and no clipping or hover-only essential content. Limit horizontal
  scrolling to the container of a wide table.
- **FR-014**: For a stock reached through a selected industry, use that verified membership
  for scoring. Otherwise, automatically use its sole verified membership, allow the user to
  select among multiple verified memberships, and show unavailable when none is available.
  Membership and peer evidence must be effective at the historical cutoff; identify the
  chosen industry and report insufficient coverage without guessing.

### Key Entities

- **Technical assessment**: An as-of, source-bound stock or industry result containing a total,
  component points, evidence and sufficiency/freshness states.
- **Consolidation window**: Instrument-specific start, end, duration, corridor and coverage
  context compared with its verified industry's peer median at the window's cutoff.
- **Breakout event**: A dated close above the prior interval's upper corridor, with recent and
  still-above-resistance status.
- **Industry representation**: The exact approved, effective ETF or basket supplying industry
  evidence and its identity and provenance.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In controlled complete histories, 100% of totals and component contributions
  match FR-004 through FR-009, including all stated equality boundaries.
- **SC-002**: In controlled incomplete, invalid, stale and representation-mismatch cases, 100%
  show an explicit limitation and no numeric total; independently valid evidence remains visible.
- **SC-003**: For identical signal inputs, 100% of stock and eligible industry results have
  identical component contributions and totals.
- **SC-004**: At least 90% of representative users can identify the consolidation duration,
  breakout status, strongest recent volume ratio and score limitations within two minutes.
- **SC-005**: At representative desktop and phone widths, all tested assessment evidence and
  essential controls are readable and operable without clipping or hover-only interaction.

## Assumptions

- Daily completed sessions, adjustment-consistent price and comparable volume are available from
  the application's existing selected market-data source where supported.
- "Last five days" means the latest five completed trading sessions, not calendar days. Five
  sessions after consolidation is the initial maximum gap for relating a breakout to its base;
  comparing SMA50 to its value five sessions earlier is the initial slope rule.
- The existing windows range from one week to 1.5 years; duration tie-breaking uses the
  observed number of sessions in the selected qualifying window. These rules and the 50/25/25
  weights are product heuristics, not validated predictions of future returns.
- Industry scores describe their approved representation, not every constituent or actual fund
  flows. Basket scoring is unavailable when the required comparable evidence is not available.
- This feature adds technical scoring only; company and fundamental evidence remain governed by
  [021](../021-company-evidence-reset/spec.md). Data rights and existing loading safeguards apply.
