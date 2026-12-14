# Implementation Plan: Stock and Industry Breakout Scoring

**Branch**: `022-scoring-system-and-filtering` | **Date**: 2026-12-13 |
**Spec**: [spec.md](spec.md)

**Status**: Revised during implementation after the user selected the existing consolidation
windows. Earlier heartbeat-based planning and tasks are superseded.

## Summary

Score verified stocks and exact approved industry representations with 50 points for a
qualifying recent breakout, 25 for recent volume, and 25 for rising SMA50. Reuse
`industry-range-windows-v1`, including the longest-checkable-window rule and verified
industry-member medians, at historical cutoffs before the breakout. Score industry ETF or
eligible basket windows against the exact industry's reviewed stock members. Let the user
choose among multiple verified memberships for a stock without an active industry context.

Preserve current screening and the unavailable stock-table Total Score. Use a shared
deterministic scorer, independently verified selected-instrument and member histories,
explicit data sufficiency, and reusable detail presentation. Retired heartbeat rules must
not be reintroduced.

## Technical Context

- Python 3.12; existing pandas, NumPy, Streamlit, exchange-calendars and selected yfinance
  source. No new dependency or provider.
- Reuse `market_data.domain.consolidation` and
  `market_leadership.application.consolidation_windows`; adapt exact-industry resolution
  without changing existing screening semantics.
- Request the selected listing or representation and all eligible verified member histories
  required to calculate exact historical peer medians; batch and reuse existing
  `st.cache_data` requests. At least five computable members are required per window.
  Bound history to the longest 1.5-year window at the earliest needed cutoff plus the
  sessions needed for breakout, volume and moving averages. Do not fetch unrelated industries.
- Preserve request identity, authorization, catalog and membership revision, dates,
  ruleset, data identity, explicit freshness and targeted refresh. Never represent a
  failed or stale calculation as current.
- Test first using controlled data; run pytest, Ruff, Pyright and actual desktop/phone
  browser validation. User-comprehension and provider-rights review remain release gates.

## Constitution Check

| Gate | Design |
|---|---|
| Simplicity and separation | Reuse the existing detector and provider; isolate pure scoring, peer acquisition and UI. |
| Avoid waste | Limit peer requests to the selected industry's reviewed members, required dates and eligible listings; reuse successful caches. |
| Data and identity | Validate exact historical membership, cutoff, price authorization, provider and representation; insufficient or mismatched evidence cannot produce a total. |
| UX and state | Existing tabs and table remain; membership choice is session-local and namespaced. Validate 1440px and 390px. |
| Compatibility | Existing screening rule, chart, company evidence and Total Score are unchanged; no financial score is restored. |
| Verification | Tests first; boundary, historical no-look-ahead, peer coverage, parity, failure, browser and comprehension checks are release gates. |

These are design assessments, not evidence that implementation or validation is complete.

## Project Structure

```text
packages/market-data/src/market_data/domain/
  consolidation.py              # existing fixed-window rule
  technical_assessment.py       # new pure scoring
src/market_leadership/application/
  consolidation_windows.py      # existing exact-industry medians; extend carefully
  technical_assessment.py       # verified context/history orchestration
src/market_leadership/ui/
  cache.py
  components/technical_assessment.py
  components/stock_detail.py
  workflows/discovery_page.py
  workflows/stock_lookup.py
tests/{unit/domain,contract,integration,app}/
```

See [research](research.md), [data model](data-model.md),
[calculation contract](contracts/technical-assessment.md),
[UI contract](contracts/detail-ui.md), [quickstart](quickstart.md), and
[tasks](tasks.md). No additional tab, data store, or financial score is planned.

## Implementation Sequence

1. Reconcile design and tasks with the existing industry-relative rule and add failing
   no-look-ahead, window, peer-median and score tests.
2. Implement pure scoring over per-cutoff existing detector results and validated daily bars.
3. Implement exact-industry historical peer acquisition, verified selected history, cache and
   freshness fencing; expose missing membership and insufficient peer coverage.
4. Wire stock and industry details and membership choice without altering existing screening.
5. Execute targeted and regression suites, responsive browser checks and documented release
   gates. The user-comprehension and rights checks cannot be marked complete without evidence.
