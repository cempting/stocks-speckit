# Contract: Progressive UI

## Discovery tables

1. While catalog identities are unavailable, show a labeled table-level loading placeholder.
   Once known, keep each sector, industry or contained-stock row's stable identity, label,
   ordering, and selection action. For each requested pending row and independently loading
   metric/mini-chart, show a recognizable labeled loading placeholder.
2. Replace each placeholder as soon as its own result is ready; another pending row or cell
   must not block it. The retained Total Score column is always unavailable under 021.
3. An empty table, unresolved catalog identity, unavailable value, failure and not-requested
   operation have distinct terminal or idle presentation. Do not show a default zero.
4. Preserve valid data during refresh where existing stale policy permits and label its
   timestamp and failed refresh. Never imply stale data is a successful refresh.

## Stock details

Discovery and Find a stock use the same semantics for the independent chart and 021 cash-flow
and company-context categories. Show a labeled placeholder for each pending section, then its
own ready or terminal outcome. One failed section does not hide another. Company evidence
loads automatically on detail open; respect reviewed identity and the 021 evidence contract.

## Interaction, accessibility and contexts

Loading indicators must be visible and understandable without color alone. Rows and controls
retain stable interaction keys; essential controls remain touch-operable. At 1440px and 390px,
do not clip or overlap essential content; allow discoverable scrolling inside wide tables.
An outcome associated with a prior context or refresh generation must not be presented as
current, including while a rerun is queued. A fresh unchanged rerun reuses valid results.
Validate actual intermediate frames in a browser, not just final snapshots.

## Stock quote-summary failures and retry

When a stock's profile or other component has a terminal failure, replace only that component's
placeholder with a non-color-only, actionable explanation. Keep independently available
prices, statements and other stocks visible; do not describe an unverified missing profile as
a confirmed 404 or delisting. Offer a deliberate retry for that exact affected request without
clearing unrelated rows or triggering unrequested evidence. Reuse unchanged terminal outcomes
in the owning session until the user retries, refreshes the applicable scope, or changes the
relevant context. While one operation is held, an independently ready operation must render.
