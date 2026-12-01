# Contract: Progressive UI

## Discovery tables

1. While catalog identities are unavailable, show a labeled table-level loading placeholder.
   Once known, keep each sector, industry or contained-stock row's stable identity, label,
   ordering, and selection action. For each requested pending row and independently loading
   metric/mini-chart, show a recognizable labeled loading placeholder.
2. Replace each placeholder as soon as its own result is ready; another pending row or cell
   must not block it. A cohort score remains pending until the complete existing cohort result
   is valid. Partial cohort results must not masquerade as final scores.
3. An empty table, unresolved catalog identity, unavailable value, failure and not-requested
   operation have distinct terminal or idle presentation. Do not show a default zero.
4. Preserve valid data during refresh where existing stale policy permits and label its
   timestamp and failed refresh. Never imply stale data is a successful refresh.

## Stock details

Discovery and Find a stock use the same semantics for independent chart, company score,
profile and requested financial/research sections. Show a labeled placeholder for each
requested pending section, then its own ready or terminal outcome. One failed section does not
hide another. Unrequested optional evidence remains not loaded with its existing action.
Respect listing identity and existing data/provenance and score contracts.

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
relevant context. While one stock is held, another independently ready stock must render; peer
scores remain pending until the existing complete eligible cohort computation is valid.
