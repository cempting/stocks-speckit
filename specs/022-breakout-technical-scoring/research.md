# Research: Stock and Industry Breakout Scoring

## Existing consolidation rule

**Decision**: Use `industry-range-windows-v1` at historical cutoffs; do not reintroduce
`quiet-sideways-v1`. Keep current screening behavior unchanged.

**Rationale**: Feature 017 explicitly replaced the older heartbeat rule, and
[001's former contract](../001-market-leadership-screener/contracts/consolidation.md)
states that it is retired and must not be implemented as an alternate detector. The prior
feature 022 plan missed this conflict; on 2026-12-13 the user selected the existing windows.

**Alternatives considered**: Score-specific heartbeat (conflicts with 017); replacing the
whole screening system (unrequested behavioral change).

## Historical baseline and membership

**Decision**: Apply the existing six windows and longest-checkable-window rule at each
relevant past cutoff. For each window compute the median of all computable reviewed
member-stock windows effective at that cutoff, requiring at least five valid members.
Use the chosen verified industry for stock scoring. An industry representation uses its own
exact industry's stock-member median; unapproved overrides and substitutes do not qualify.

**Rationale**: The user approved historical windows, the member-stock median for industry
representations, and explicit membership selection when a stock has multiple industries.
Evaluating only today's window could include the breakout itself and cannot reliably
establish prior resistance. Each historical cutoff must avoid future prices and memberships.

**Alternatives considered**: Today's window only (not the requested prior breakout);
using five arbitrary stocks rather than all computable members (not the existing rule);
parent or sector substitutions (unreviewed and prohibited).

## Data, cache and UI

**Decision**: Load only the selected instrument or exact approved representation plus
the selected industry's relevant reviewed peers, with authorized listing contexts and
bounded historical range. Reuse exact-context successful caches and explicitly identify
insufficient members, missing, stale, unauthorized, non-comparable or failed history.
Use the existing stock detail and selected-industry Discovery stage; no new tab or table
score column.

**Rationale**: Historical peer data is essential to the chosen existing rule, so the former
plan's selected-instrument-only acquisition is superseded. The yfinance provider currently
flags questionable split-volume comparability; no adjustment may be fabricated.

**Alternatives considered**: Score without verified medians or volume comparability (false
confidence); fetch every industry (unnecessary); persist scores (not required).

## Open Research

No unresolved user-choice question is known. Implementation must test historical membership,
provider authorization and existing cache behavior instead of assuming they are satisfied.
