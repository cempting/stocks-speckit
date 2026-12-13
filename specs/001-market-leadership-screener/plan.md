# Implementation Plan: Progressive Stock Screener

## Active Execution Reconciliation (2026-11-06)

This plan and the current [spec](spec.md)/[tasks](tasks.md) govern new work.
The obsolete historical planning body has been removed; original completed/retired
IDs and Git evidence remain in the [consolidated ledger](../task-history.md).
Use an explicit feature-001 context for its work; the current feature pointer selects 021.

- Scope: tri-state technical criteria and adaptive consolidation. 004/006/008 own
  navigation, columns and representations; 010/012 own catalog/membership;
  021 owns the replacement company evidence and retires financial scores;
  015 owns dedicated lookup placement. Respect 013's shared service context on adoption.
- Stack: existing constrained Python/Streamlit/yfinance workspace. Pure calculation
  changes belong in `packages/market-data/src/market_data/domain/`; reuse `stock_chart.py`,
  adding `screening.py`/`consolidation.py` only where required.
  Application/provider/cache/UI changes remain in `src/market_leadership/`.
- Storage: no new catalog or observation store in 001. Consume the current validated
  snapshot or 013's pinned context on adoption; preserve identity and applicable
  price-source gates while company evidence follows 021.
  Do not recreate moved domain modules, SQL catalogs or runtime fixtures.
- Delivery: T099 baseline -> criteria/reference tests -> pure calculations and verified
  OHLC/volume handoff -> chart tests -> existing workflow integration ->
  explicit-load/cache regressions -> measured browser/user acceptance and quality gates.
  The dependency graph in [tasks](tasks.md) controls shared-file ordering.
- Evidence: all current FR/SC IDs have an explicit task or active-owner mapping.
  The ledger retains completed T001-T048 and identifies T049-T098 as superseded,
  not complete. Neither documentation reconciliation nor existing results prove
  the new adaptive detector or acceptance thresholds.
- Gates: one source, cache/selection isolation, explicit failures, source/display rights,
  reviewed migration boundaries, exact heuristic tests and visible-update p95 <=2 seconds
  over 2,500 loaded stocks. Reuse existing behavior before adding another implementation.
  This work adds no exception; constitution 4.1.0 permits the four-tab layout and
  [issue #2](https://github.com/cempting/stocks-speckit/issues/2) is closed.

Affected screening and detail surfaces follow the responsive contracts in
[016](../016-add-daily-performance/contracts/daily-performance-ui.md) and
[021](../021-company-evidence-reset/contracts/company-evidence-ui.md): reflow without
page-wide horizontal scrolling, allow local table scrolling, keep controls touch-operable
and essential evidence accessible without hover. Browser validation at 1440px and 390px
remains required; existing documentation is not acceptance evidence.

## Protected Application Baseline

Retain Discovery, Industry Deep-Dive, Yahoo Classification Preview and Find a stock.
Preserve one progressive tape at a time, 006's five-column stock table, 004's chart
geometry/palettes/controls, applicable history loading, and independent
workflow state. Do not restore weekly leadership, index selectors, provider modes
or automatic proxies. This cleanup changes documentation only.

## Validation and Execution

Follow [quickstart](quickstart.md), [contracts](contracts/) and T099-T115.
Tests must fail before the corresponding behavior is changed; run the smallest
affected selectors and existing Ruff/strict Pyright gates. Measure the spec's
actual heuristic and user-visible thresholds, not a proxy benchmark.
Completed historical IDs do not certify acceptance of revised requirements.
