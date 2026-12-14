# Contract: Technical Assessment

## Eligible inputs

Use the selected verified stock listing and verified industry, or the exact approved,
effective industry representation and its industry. For stock details reached with an
industry context, use that membership; otherwise use the sole membership, allow selection
among multiple memberships, or report unavailable when none exists. The industry and each
peer membership/listing must be valid at the historical cutoff. The representation must be
approved, effective and price-authorized; no override, parent, sector or arbitrary member
substitution is permitted. An approved basket requires genuine comparable representation
OHLC and volume; do not invent basket volume.

## Historical consolidation windows

Use [017's existing window contract](../../017-stock-detail-analysis/contracts/consolidation-windows.md)
and `detect_consolidation`, not the retired heartbeat rule. For each candidate prior cutoff
calculate all six windows ending at that cutoff. Median range for each window is computed
from all computable exact-industry member-stock windows effective then; at least five valid
members are required. The selected stock is included when computable. For an industry
representation, evaluate its own range and drift against those member-stock medians.
The longest checkable window must qualify; a shorter qualifying window cannot override a
failing longer checkable window. Insufficient peer or price evidence is not a known absence.

Consider cutoffs whose subsequent five completed sessions could contain one of the latest
five completed sessions, plus current/recent cutoffs for duration context. At each cutoff
use only information available by that cutoff. A breakout is the first upward close above
the qualifying window's upper bound within the next five completed sessions, with the
preceding close at or below that bound. The event must be among the latest five sessions;
the latest close must remain strictly above the bound, SMA50 and SMA150. Select the most
recent qualifying event, then latest cutoff. If none qualifies, use the latest qualifying
window ending at the assessment session or one of the five preceding sessions as duration
context. Award 50 points for a qualifying breakout, otherwise zero only when its absence
is assessable.

## Other components and result

- Current SMA50/SMA150 are means of the latest 50/150 closes; equality does not pass.
- Compare volume for each of the latest five sessions with the preceding 20-session mean,
  excluding that session. All five ratios must be assessable; a finite positive baseline is
  required. A maximum of at least 2.0 earns 25 points; show its date, choosing the latest
  on equal maxima.
- Latest SMA50 strictly greater than SMA50 five completed sessions earlier earns 25 points.
- Sum the three contributions only when every required component and global context are
  valid and current. Display independent valid evidence with explicit limitations.
- For equal totals prefer more observed sessions in the qualifying window, then stable
  identity; no window sorts after a window. Disclose coverage limitations.

## Freshness and failure

Use the exchange calendar for expected completed sessions, validate adjusted price and
comparable volume and never include future data. Limit history to the selected entity and
required exact-industry members and dates, respecting existing source authorization and
provider rate limits. Cache successful exact-context requests and deterministic results,
including provider, identity, dates, ruleset and catalog/authority/membership revisions.
Target refresh to the affected context. Surface insufficient members, missing data,
unauthorized access, mapping changes, stale data and failures without a fresh-looking total.
