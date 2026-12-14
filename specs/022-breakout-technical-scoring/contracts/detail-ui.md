# Contract: Technical Assessment Detail Views

## Placement and scope

- **Discovery**: after selecting an industry, show its technical assessment in the existing
  selected-industry/member stage, even when membership is empty; insufficient peer coverage
  must be explicit. Use the reviewed mapping, not a user-set ETF override. Selecting a stock
  shows its own technical assessment in the existing stock detail.
- **Find a stock**: show the same stock assessment component for the selected verified
  listing. Use its only verified industry or let the user select among multiple memberships;
  no verified membership means unavailable. Keep independent navigation and selection context.
- Preserve the existing root tabs, current stock chart and company evidence. The stock
  comparison table remains exactly the five existing columns; its Total Score stays
  `Unavailable`. No technical score is written to that field.

## Display

Show the title **Technical score**, a total out of 100 only when available, and separate
50-point breakout, 25-point volume and 25-point SMA50-slope contributions. Show identity,
exact ETF/basket and selected industry, provider, requested/observed session, peer coverage,
freshness, and a concise historical-screening/not-a-prediction notice.

Expose, without hover: window dates, session duration, corridor and coverage limitations; breakout
date/resistance and current confirmation; latest close, SMA50, SMA150 and both comparisons;
current and five-sessions-earlier SMA50; highest volume ratio and its session; component
state/reason. Explicitly label no detected signal versus insufficient evidence. State that
duration is a score tie-break and that insufficient window coverage cannot qualify.
Never describe a spike as confirmed institutional buying or a guarantee of breakout.

While loading, failed, stale, unsupported or context-mismatched, show the relevant status
and actionable reason instead of a total. Available independent evidence may remain visible
only when tied to the current identity and explicitly labeled. A failed refresh must not
relabel previously successful evidence as current. Preserve existing independent chart,
company-evidence and membership displays on assessment failure.

## Interaction, privacy and accessibility

Reuse existing selection and refresh interactions; no new root tab or bulk scoring action.
Score history must not change when the chart range changes. Entity, as-of, provider,
authorization, mapping or catalog changes invalidate mismatched results. Any new selection
state is namespaced and session-local. Fetch only the selected instrument or representation
and reviewed member histories needed for the selected industry's historical medians; do not
prefetch unrelated industries.

At 1440px and 390px, display and controls must remain readable, touch-operable and free
of overlap/clipping; essential evidence is not hover-only. Ordinary page content must not
need horizontal scrolling. Any existing wide table may scroll in its own discoverable
container. Validate both stock entry paths and selected industry, including missing evidence,
in a real browser and record viewport, interactions, findings and unresolved gaps.
