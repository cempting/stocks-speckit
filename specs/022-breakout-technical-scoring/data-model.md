# Data Model: Technical Assessment

All concepts are typed in-memory values; no new durable store is required.

## Assessment Context

Stable stock/listing or exact industry/representation identity; selected verified industry;
scope, catalog and membership revision; provider and authorized price context; requested
as-of, expected and observed completed sessions; freshness, price adjustment and volume
comparability. Context identity and dates must agree; stale, unauthorized, duplicate,
unverifiable or mismatched evidence cannot yield a valid total.

## Historical Window and Peer Evidence

At each candidate cutoff, each of the six existing calendar windows has instrument-specific
observed high, low, close, range, drift, coverage and a peer median. The median uses all
computable reviewed industry members effective at that cutoff; fewer than five valid members
is insufficient. Apply the existing detector's longest-checkable-window rule. Preserve the
actual cutoff, window length, session count, corridor and membership/coverage context.
Historical calculations use only prices, mappings and memberships effective by the cutoff.

## Breakout Event

The first close strictly above a qualifying historical window's high, with preceding close
at or below that high, within five completed sessions after its cutoff. The event is eligible
only in the latest five completed sessions and while the latest close remains above resistance
and both SMA50 and SMA150. Select the most recent eligible event, then latest window cutoff.
If none qualifies, use the latest qualifying window ending at the as-of session or in the
five preceding sessions as duration context; an unassessable window is not a known absence.

## Component Evidence and Result

Three components: breakout 0/50, volume 0/25 and SMA50 slope 0/25. Each carries an
`available`, `insufficient`, `unavailable`, `stale` or `error` state, observations and
reason where applicable. A known absent signal has zero points; unknown evidence does not.
The total exists only when all required components and context are valid and current.
The volume maximum compares each of the latest five sessions with its preceding 20-session
positive mean; 2.0 qualifies and equal maxima select the latest date. The SMA50 slope compares
the latest value with its value five sessions earlier.

For equal totals, prefer more observed sessions in the selected qualifying window, then
stable identity; no window sorts after a window. Clearly label any coverage limits.
An identity, industry, source, mapping, date, revision or authorization change invalidates
old results. A failed refresh must not present an earlier total as current.
