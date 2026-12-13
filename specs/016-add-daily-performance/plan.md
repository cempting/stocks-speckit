# Implementation Plan: Daily Sector and Industry Performance

**Feature**: `016-add-daily-performance` | **Working branch**: `016-add-daily-performance` | **Date**: 2026-11-12
**Authority**: [spec.md](spec.md), [UI contract](contracts/daily-performance-ui.md), constitution 4.1.0.

> **2026-12-13 Discovery layout amendment:** The heading/control placement described below
> is historical and is superseded by the [004 Discovery layout plan](../004-sector-stock-explorer/plan.md#2026-12-13-discovery-navigation-layout-plan).
> Preserve the daily calculations, controls, state, accessibility and remaining responsive
> table requirements. The amendment is planned, not yet implemented.

## Summary

Retain the approved daily calculations, caption migration, phone table scrolling and evidence
access work. Preserve WCAG AA contrast and color-independent return meaning in both themes,
and make the 390px chart and table-local scrolling acceptance measurable. Keep the clarified
FR-012 heading/control layout on both entity tapes: through 640 CSS pixels, heading left beside
Thumbnail period above Performance basis on the right. Above 640px, retain the existing
three-column arrangement, including on wider tablets. This is separate from the Discovery
title/date/refresh/theme header.

## Technical Context

Extend existing Python 3.12/Streamlit code using pandas, exchange-calendars, yfinance and the
workspace `market-data` package. No dependency, catalog, persistence, cache-schema, or provider change.
Reuse loaded histories and existing native widgets/state. The six display horizons, responsive
header/rows and full-text details are defined by the UI contract; stock tapes remain five columns.

| Context | Decision |
|---|---|
| Language/version | Python 3.12, as constrained by the existing workspace. |
| Primary dependencies | Existing Streamlit, pandas, Altair, exchange-calendars, yfinance and `market-data`; no additions or upgrades. |
| Storage | Existing local catalog and caches; new layout is presentation-only, with no persisted data or schema changes. |
| Testing | Existing pytest/AppTest, Ruff and strict Pyright; automated return-palette contrast checks; measured browser geometry plus touch/keyboard acceptance. |
| Target platform | Browser-based desktop and phone/tablet screens; not a new native mobile application. |
| Project type | Existing Streamlit application with shared domain package. |
| Performance goals | No acquisition on viewport-only changes; no added requests beyond the existing widget-rerun baseline. |
| Constraints | Inclusive 640px cutoff; return-text contrast at WCAG AA; 84px unclipped phone charts; discoverable table-local scrolling; no clipped options, overlap, page scrolling, duplicate widgets or lost valid selections. |
| Scale/scope | Two entity heading/control groups; existing stock views, navigation, domain arithmetic and four tabs remain unchanged. |

Daily calculations, the `1 year` caption, and shared heading/control layout are implemented.
The focused automated suite passes, and both entity tapes have measured geometry at
390/640/641/1440px in both themes. T035's automated contrast regression passes; T034 touch-dependent
acceptance and T029 final cross-surface acceptance remain pending.

## Design

1. **Session boundary**: Resolve one pair per table context from `requested_as_of` and a timezone-aware
   clock: `latest_completed_us_session(..., now=...)`, then the calendar's `previous_session`.
   Retain future-date/clock validation. Never derive endpoints from prices or `observed_as_of`.
2. **Pure arithmetic**: `calculate_daily_return` receives explicit dates and returns a fraction.
   Require distinct ordered sessions, unique observation dates, and exact finite positive endpoint closes.
   Missing/invalid evidence raises `InsufficientHistoryError`; malformed dates/indexes raise contextual
   `ValueError`. Unrelated old prices must not invalidate usable daily endpoints.
3. **Independent periods**: `calculate_performance_periods` prepares calendar history once per series
   and returns six typed value/reason entries. `representation_performance` handles approved ETFs and
   exact baskets with independent availability. Every constituent retains approved membership, weights
   and alignment; no dropping or renormalization. Daily activity uses the requested date; longer activity
   and calendar cutoffs use the existing observed-date context.
4. **Workflow projection**: `_build_entity_tape` calls the shared representation API once per row;
   retain the symbol-only path. Reuse benchmark results across rows. Absolute daily needs no benchmark;
   relative daily requires identical entity/benchmark session dates. Read daily endpoints from loaded
   histories before legacy/chart observed-date cropping. Convert fractions to percentages once;
   use nullable numeric cells plus contextual reasons, never fabricated values or silent fallbacks.
5. **Display mapping and contrast**: Use `1 day` for `1d` and `1 year` for `12m` in entity tapes.
   The latter is caption-only: preserve calendar offsets, numerical values, ranking/snapshot keys
   and legacy-frame formatting. Reuse `PERFORMANCE_COLUMNS`, shared palettes, hidden identity
   metadata and stock projection. Test every foreground/background pair generated by the gain,
   loss and neutral return styles in both themes against 4.5:1 for normal text and 3:1 for large
   text. Preserve signed numeric values and zero so return direction remains clear without color.
6. **Scoped layout**: Keep native keyed `discovery_header` and entity-tape containers, not page-global CSS.
   Preserve desktop header weights 4:3:3:2 and chart height 84px. At 390/640px, title stays left beside
   date above refresh/theme; retain the narrow theme button's minimum 40px click width and existing keys/callbacks.
   Charts stack above the ticker/six-value strip: fitting at 640px, unwrapped local scrolling at 390px.
   At 390px, chart thumbnails remain 84 CSS pixels high without clipping plotted content; show a persistent,
   table-local cue when the strip overflows, and verify touch and keyboard can reach its final field without
   page-level horizontal overflow.
7. **Evidence access**: Reuse native controls for an explicit full-name/evidence detail action.
   Detail text wraps freely and is usable by touch/keyboard, without entity callbacks or data requests.
   Compact 84px labels and supplementary tooltips are allowed only with complete non-hover access.
8. **Preservation**: Keep chart cropping, thumbnail options, sorting, selections, breadcrumbs, stock
   detail/loading safeguards and remote request parameters. Daily tape projection does not invalidate
   `_calculate_discovery` caches or add requests.
9. **Entity heading/control group (FR-012)**: In `discovery_page.py`, place the existing
   heading/period/basis columns inside one native keyed `entity_performance_controls` container
   only at the Sector performance and Industry momentum stages. Retain the three column weights
   2:2:2, widget order, labels, options, defaults and namespaced selection keys.
   Reuse the scoped CSS-grid approach of `_DISCOVERY_HEADER_STYLE`: at `max-width: 640px`,
   use two shrinkable columns, with the heading spanning both rows on the left, period upper
   right and basis lower right. Allow heading text and native control contents to wrap within
   their own cells without hiding labels/options or moving either group below the heading.
   Scope selectors to the new container's direct layout children; do not restyle global columns,
   the main Discovery header, table-local scrolling, other tabs or Contained stocks.
   Above 640px, the new narrow rules do not apply. Resizing is CSS-only: no viewport callback,
   JavaScript sizing, new session data or data requests.
10. **Accessibility acceptance (FR-005/FR-009)**: Keep numeric return signs and zero meaningful without
    color. Add an automated contrast regression over the generated gain/loss/neutral foreground/background
    pairs in both themes. Browser-check the 390px strip cue, 84px charts and unclipped plotted content,
    table-contained touch/keyboard scrolling, and zero page overflow; CSS assertions alone are insufficient.

Rejected alternatives and rationale are in [research.md](research.md):
observed-date daily fallback, constituent renormalization, all-or-nothing display results,
new period infrastructure, wrapping the phone strip, and page-wide horizontal scrolling.

## Python API Migration

`representation_performance(...)[period]` is now `RepresentationPeriodResult`, not a float.
Read `.value`; when it is `None`, expose `.reason`. Valid representation contexts return the
ordered keys `1d`, `1w`, `1m`, `3m`, `6m`, `12m`.

Invalid shared approval evidence always raises a domain error. Activity is evaluated independently
for the requested daily date and longer-period date. Inactivity in one context makes its periods
unavailable; inactivity in both raises an error. Supply explicit `start_session`/`end_session`;
omitted dates produce an unavailable daily entry, not inferred sessions.

`calculate_absolute_performance` accepts one period, including explicit-session `1d`; its default
remains five all-required periods with unchanged arithmetic/error behavior.
Ranking/snapshot callers require and project only those five float results.
Repository callers were migrated; external Python consumers must adapt to the backward-incompatible
return shape. No release version or persisted/snapshot schema change was made.

## Constitution Check

| Gate | Design compliance |
|---|---|
| I-III: simplicity, lean delivery, YAGNI | Existing modules/native controls; only approved daily, caption and responsive work. |
| IV: avoid waste | Reuse loaded histories, one preparation per series, reused benchmark results, zero added requests. |
| V-VI: separation/cohesion | Application resolves dates; domain validates/calculates; UI projects/formats/exposes reasons. |
| Native architecture/state | Existing four tabs, callbacks, namespaced state and explicit loading remain. |
| Evidence/observable failure | Exact approved evidence, explicit unavailable reasons, no stale success or substitute data. |
| Migration/type safety | Typed six-period results; explicit legacy caller adaptation; no stored schema migration. |
| Test-first/quality | Failing focused regressions before fixes, pytest, Ruff and strict Pyright. |
| Phone/desktop usability and contrast, 4.1.0 | Existing six width/theme cases plus eight heading/control cases at 390/640/641/1440px; automated contrast checks for every generated return-text pair in both themes. Industry geometry is measured; 390px chart/scroll and touch-dependent final cross-surface acceptance remain pending. |

Pre-research and post-design gate assessments pass at the design level: no unresolved
technical decisions or constitutional exceptions. Existing palette endpoints and interpolated
colors were sampled in both themes and exceed the specified WCAG AA normal-text threshold.
The new automated regression and 390px browser acceptance are still required; this does not
claim those criteria have passed.
This feature validates affected Discovery surfaces,
not app-wide responsive compliance.

## Project Structure

### Documentation (this feature)

```text
specs/016-add-daily-performance/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── daily-performance-ui.md
└── tasks.md
```

The existing application/shared-package structure remains; no new service, layout framework or
source module is needed. `tasks.md` is a subsequent task-generation artifact, not regenerated
by this planning pass.

### Source Code (repository root)

| Responsibility | Existing repository-root-relative files |
|---|---|
| Domain arithmetic/callers | `packages/market-data/src/market_data/domain/{sector_performance,industry_representations,industry_momentum}.py` |
| Calendar/ranking boundary | `src/market_leadership/application/{market_sessions,exchange_calendar,discover_sectors}.py` |
| Workflow/renderer | `src/market_leadership/ui/workflows/discovery_page.py`, `src/market_leadership/ui/performance_table.py`, `src/market_leadership/ui/components/progressive_tape.py` |
| Domain tests | `tests/unit/domain/test_sector_performance.py`, `tests/unit/test_industry_representations.py`, `tests/unit/test_industry_momentum.py` |
| UI tests | `tests/unit/ui/test_performance_table.py`, `tests/unit/ui/test_progressive_tape.py` |
| App tests | `tests/app/test_sector_stock_explorer.py`, `tests/app/test_discovery.py`, `tests/app/test_market_selection.py`, `tests/app/test_scoreboard.py` |
| Integration tests | `tests/integration/test_build_snapshot.py`, `tests/integration/test_industry_representations.py` |

## Execution and Validation

### Phase 0 - Research

Resolve layout decisions from the 2026-11-08 clarifications and existing native header pattern.
[Research](research.md) records the scoped container/grid decision, inclusive 640px cutoff,
state/request preservation and rejected alternatives. No new technical unknowns remain.

### Phase 1 - Design and Contracts

The [data model](data-model.md), [UI contract](contracts/daily-performance-ui.md), and
[quickstart](quickstart.md) now include the contrast and 390px chart/scroll criteria. Task coverage
has been reconciled: T035 covers the SC-009 regression, while T034 covers touch/keyboard and
390px browser acceptance. No new technical decisions or dependencies are required.

### Implementation Handoff

[Tasks](tasks.md) preserve the completed foundation, unified-API migration, and shared layout.
T001-T033 are complete. T034 covers control/state, touch/keyboard, and the 390px chart/scroll acceptance; T035 covers
the automated contrast regression. T035 now passes in both themes, including intermediate ramp
colors; no palette adjustment was required. The 390px browser check verified the charts, local
scroll cue, page overflow, and keyboard access, but the integrated browser has no touch support,
so T034 remains open for touch-dependent acceptance. T029 runs the final gates after T034.
T031-T033 and T035 have recorded outcomes; T034 and T029 remain pending.



Use [quickstart.md](quickstart.md) for commands and measured history. Test exact session math,
independent availability, literal captions/nine fields/24 cells for four rows, themes, state,
requests and stock preservation. Browser acceptance measures actual 390/640/1440 CSS pixels
for the existing surfaces, plus 641px for the new heading/control boundary, in both themes.
Exercise real touch and keyboard; DOM clicks, CSS assertions or hover alone are not phone proof.
The integrated browser used for current measurements has no touch-enabled context.

Supporting artifacts: [data model](data-model.md), [research](research.md),
[UI contract](contracts/daily-performance-ui.md), [requirements checklist](checklists/requirements.md).
