# Implementation Plan: Sector-to-Stock Explorer

**Reconciled**: 2026-11-06 | **Spec**: [spec.md](spec.md)

## 2026-12-13 Discovery Stock Pagination Plan

**Working branch**: `21-reboot-stock-data`; this is an amendment to feature 004.

### Summary and technical context

Paginate the Discovery industry member-stock tape with `20`, `50`, `100`, `All`
(default `20`). Slice the existing deduplicated stable member order before member-chart
loading and row rendering. A size change keeps the first visible item in view. Find a
stock and all other lists are unchanged. See [research](research.md#2026-12-13-stock-pagination-decisions),
[data model](data-model.md#2026-12-13-stock-pagination-view-model),
[UI contract](contracts/progressive-discovery.md#stock-list-pagination-planned),
and [validation](quickstart.md#2026-12-13-stock-pagination-validation-planned).

| Context | Decision |
|---|---|
| Language / dependencies | Python 3.12 and existing Streamlit/pandas; no new dependencies. |
| State / storage | Two namespaced session-local pagination values plus context/size reconciliation; no persistent schema or migration. |
| Platform | Existing native-tab Streamlit UI; desktop and phone browsers. |
| Integration | `discovery_page._render_member_tape`, `load_member_history`, `_load_verified_window`, `render_selectable_stock_tape`, and existing detail and catalog membership paths. |
| Testing | Controlled membership/provider AppTests and unit tests, stock-detail/cache regression tests, CI Ruff/Pyright/offline suite, and browser validation. |
| Performance | At most the visible eligible stock symbols enter list chart acquisition; existing per-symbol cache is reused. `All` is deliberately unbounded and can be slower. No new latency guarantee is assumed for an arbitrary `All` cohort. |
| Scope | Discovery stock list and its direct detail handoff only; no lookup, sector/industry tape, new provider, source-permission, calculation, or stored-data change. |

### Constitution check

| Gate | Before research | After design |
|---|---|---|
| Simple, lean, YAGNI | PASS: reuse native widgets and membership order. | PASS: no pagination framework, persistent schema, or lookup changes. |
| Separation and stable identities | PASS subject to detail/row-index design. | PASS: pagination is a presentation projection; the full catalog remains identity authority and selection is by instrument ID. |
| Data and request safeguards | PASS subject to acquisition analysis. | PASS: list chart requests are page-scoped, existing cache/failure handling remains, and permissions are unchanged. |
| Responsive and accessible UI | PASS subject to browser checks. | PASS by design: keyboard/touch controls, boundaries and 1440/390 browser verification are specified; implementation is not yet verified. |
| Testing and migration | PASS subject to tests. | PASS: test-first fixtures cover page transitions, errors, identities and request sets; no persisted-data migration. |

Existing code currently invokes `_load_contained_score` for a full cohort, while feature 021
requires Total Score to be unavailable and forbids old cohort scoring. This pre-existing
cross-feature discrepancy is **not resolved by pagination**: do not infer that page-limited
chart loading limits other existing evidence requests, redefine scores, or claim 021
compliance. Follow 021 where applicable and track any remaining discrepancy separately.
No new constitutional exception is introduced by this design.

### Implementation boundaries

1. Reconcile scoped page state before widget construction, slice `membership_result.members`
   in its existing stable order, and use that page for stock loading placeholders, list
   chart symbol acquisition, verified-window calls, row construction and tape rendering.
   Resolve the selected stock against the **full** membership first; detail loading must
   target that stock without loading every other page row.
2. Resolve a clicked row through its page's stable instrument ID, not through the full
   membership's same numeric offset. Keep unresolved members visible and never request
   their prices. Retain the full cohort for any existing comparison identity semantics;
   never treat one page as a peer cohort or change score calculations as a pagination side effect.
3. Use page-size change callbacks/state to preserve the old first-row offset, clamp after
   dataset changes, and retain the page through detail return. Scope resets to
   region/classification/industry/date, not every ordinary rerun. Keep cache keys tied to
   existing source/symbol/date/context, not page number; explicit refresh affects the
   visible stock page rather than unseen stock charts.
4. Add failing regressions first in the existing stock-explorer, discovery and stock-detail
   tests, with controlled multi-page memberships and recorded provider calls. Exercise
   the unchanged lookup workflow and actual browser checks per quickstart.

`tasks.md` is not generated or modified by this planning phase.

## 2026-12-13 Discovery Navigation Layout Plan

**Working branch**: `21-reboot-stock-data`; this amendment extends the existing 004
feature rather than replacing its historical plan or the separate 021 company-evidence plan.

### Summary and technical context

Present the selected Discovery path as slash-separated breadcrumbs and place the existing
list controls alongside it on wide screens. Remove redundant list headings and move the
shared entity-list source caption below its list. Preserve navigation, state, data loading,
error reporting and stock-detail behavior. [Research](research.md#2026-12-13-discovery-layout-decisions),
the [view model](data-model.md#2026-12-13-discovery-navigation-view-model), and the
[UI contract](contracts/progressive-discovery.md) specify the design.

| Context | Decision |
|---|---|
| Language / dependencies | Python 3.12; existing Streamlit, pandas and app packages; no new dependencies. |
| Storage | Existing namespaced session-state selection and control keys; no schema or persistent-storage change. |
| Testing | Controlled pytest AppTest fixtures, relevant navigation/stock-detail tests, Ruff, Pyright, and real browser checks. |
| Platform | Existing Streamlit app in desktop and phone browsers, including 1440px and 390px. |
| Performance | Preserve existing cached-interaction p95 of at most 2 seconds for up to 100 displayed entities; no provider requests beyond existing active-view behavior. |
| Scope | Discovery sector, industry and member-stock lists and their breadcrumb navigation; preserve selected-stock detail control visibility. No new tabs, control choices, price calculations or permissions. |
| Responsive constraints | A single horizontal row at 1440px with controlled typical labels; wrap or stack as necessary at narrower widths without page-level scrolling or inaccessible content. |

### Constitution check

| Gate | Before research | After design |
|---|---|---|
| Simplicity, lean delivery and YAGNI | PASS: reuse the existing UI and controls. | PASS: one layout change, no new data model, configuration or dependency. |
| Separation of concerns and coupling | PASS: presentation remains in Discovery. | PASS: existing selection callbacks and data/provider boundaries remain authoritative. |
| Data, state and request safeguards | PASS: no new data or request behavior. | PASS: preserve session-local keys, selection invalidation, cache reuse, source disclosures and current permission behavior. |
| Responsive and accessible UI | PASS subject to responsive design and testing. | PASS: desktop single-row and phone wrapping, keyboard/touch access, and real-browser checks are specified; implementation remains unverified. |
| Migration and verification | PASS: no stored-data or interface migration. | PASS: update affected specs/contracts, add failing deterministic regressions first, then run focused checks and browser acceptance. |

No constitutional exception is required. This is a design assessment, not a claim that the
layout has been implemented or verified.

### Implementation boundaries

1. In `src/market_leadership/ui/workflows/discovery_page.py`, render the active path and
   the applicable existing controls as one responsive visual group. Preserve stable widget
   keys, callbacks, control options and empty-selection defaults. Render controls once per
   rerun, not separate desktop/mobile widgets. Keep the existing behavior for empty or
   unavailable hierarchy states; do not make a new loading request just to render navigation.
2. Keep the source/date caption's existing content and conditional visibility; render it
   after the sector or industry tape, including an explicit unavailable observation when
   applicable. Keep stale-data warnings and actionable acquisition errors immediately visible.
   Do not add a shared caption to stock detail or change per-row evidence.
3. Update affected AppTest assertions in `tests/app/test_sector_stock_explorer.py`,
   `tests/app/test_market_selection.py`, `tests/app/test_discovery.py`, and
   `tests/app/test_stock_detail.py`; cover each stage, empty results, ancestor navigation,
   selected controls, source ordering, errors, request reuse and long labels. Preserve
   existing chart, daily-return and feature 017 assertions.
4. Validate per [quickstart](quickstart.md#2026-12-13-discovery-layout-validation), including
   real browser observations at 1440px and 390px and the 640/641px boundary. Do not mark
   responsive acceptance complete based on AppTest alone. The 016 heading-placement rules
   are superseded only for this layout; its remaining table and data requirements still apply.

`tasks.md` remains a historical ledger and is not generated or modified by this planning phase.

## Scope and Current Authority

[016](../016-add-daily-performance/spec.md) owns the six-return/nine-field entity interface,
daily evidence, display captions and responsive header/rows/details.
Use `1 day` for display and `1d` internally. Preserve chart, thumbnail, ranking, stock and loading
behavior; its [task ledger](../016-add-daily-performance/tasks.md) tracks pending caption/phone acceptance.

004 owns Discovery and Industry Deep-Dive, progressive navigation, live industry
momentum and the accepted chart/control baseline, incorporating former 003.
015 owns Find a stock placement; retain Yahoo Classification Preview as well.
Keep the four existing root tabs in their current order, with independent widget
state. Discovery must not render the dedicated lookup workflow.
012 retains exact identity/listing and membership safeguards. On 013 adoption,
all four workflows consume one pinned validated service context. Current price-source permission
checks remain disabled for review as described in the [README](../../README.md); this layout
does not alter authorization behavior. Company evidence follows 021.

Catalog authority is the validated manifest-backed regional release under 010,
with 012's explicit reviewed version boundary for overlapping memberships/deeper
hierarchy. Do not restore SQLite catalogs, database initialization/import commands,
fixed tickers, JSON environment catalogs or provider/fixture runtime modes.
006 owns the current five-column stock table; 008 owns reviewed representations.

The obsolete database/two-tab planning body has been removed.
[Tasks](tasks.md) preserve existing completion evidence, not permission to replay
historical storage/navigation work. Former 003 IDs and original evidence are in
the [ledger](../task-history.md).

## Implemented Sector Performance Preservation Baseline

This preservation plan is amended by the approved 2026-12-13 navigation layout above.
[Spec](spec.md) FR-025-FR-032 / SC-012-SC-015,
[progressive UI contract](contracts/progressive-discovery.md) and the supporting
[live UI contract](../003-industry-momentum-table/contracts/live-discovery-ui.md)
govern subsequent work. Intentional presentation changes require explicit approval
and coordinated artifact/test updates.

The user-approved 2026-11-06 amendment under [015](../015-dedicated-stock-lookup/plan.md)
changes only entity-button labels to ticker above full wrapping name, with ticker
font size at least twice the name's. Missing sector/industry ETF tickers say `No ticker`.
The subsequent approved column amendment removes sector Ticker and industry ETF
as separate visible columns because the buttons already contain those values.
Keep the internal evidence fields, all other preservation invariants and selection behavior.

### Implementation invariants

- `discovery_page.render_discovery` uses the responsive breadcrumb/control group specified
  above instead of a separate list heading. Preserve selectors, coverage, provenance,
  refresh and insufficiency messages.
- Segmented-control keys remain
  `market_leadership.progressive_discovery.thumbnail_period` and
  `market_leadership.progressive_discovery.performance_basis`.
  Ordered period options/default: `1w, 1m, 3m, 6m, 1y` / `3m`; basis:
  `Absolute, vs S&P 500` / `Absolute`. Cleared selections use these defaults;
  parent callbacks do not reset valid controls.
- Calendar windows subtract pandas `DateOffset` from the as-of date.
  `_preview_payloads` calculates SMA/direction before inclusive cropping, without
  modifying source history. Keep `preview_start` handoff through entity/member
  tapes; selected-stock detail retains its full history.
- Keep one progressive tape at a time, stable catalog-node name-button callbacks,
  breadcrumbs and existing descendant invalidation before widget rendering.
  Preserve date, control choices and valid loaded chart context on return.
- Keep Streamlit chart rows and styled return cells, not a plain dataframe.
  Preserve desktop column weights. Price/SMA and volume remain separate charts,
  nominal width 135 and height 84, stretched to cells; narrow stacking/scrolling follows 016.
  Preserve the current `Price + 50 MA` and `Volume by price direction` headings.
- Stock tapes retain exactly five visible columns: price/50-MA chart, volume
  chart, Ticker including company name, CAP Type, Total Score. A private Name
  projection must not become a sixth visible column.
  Industry Status, Representation and Representation type stay hidden, with
  their evidence retained in name-button tooltips; sector status follows its
  existing tooltip treatment. Sector Ticker and industry ETF stay internal;
  each entity tape shows two charts, its entity button and six return periods.
  Keep current name/ID ordering and the stock Ticker label.
- `performance_column_styles` remains the shared palette producer for Styler
  and HTML cells, with independent per-column positive/negative normalization.
  Light neutral/gain/loss: `#f4f6f5` / `#5f9f75` / `#d66d65`;
  dark: `#18232d` / `#166534` / `#991b1b`;
  foregrounds: `#17212b` / `#edf3f7`.
  Return cells retain two-decimal percentages, right alignment, 0.5rem padding,
  0.25rem corners and tabular numerals. Missing cells say `Unavailable` without
  a gain/loss background. Volume direction colors remain unchanged.
- Longer-period arithmetic retains completed closes on/before calendar boundaries and
  matching-period reviewed S&P 500 subtraction; exact daily sessions and independent
  display availability use 016's shared calculation API.
  Preview selection does not change returns or provider history-range keys.
  Preserve requested/observed session, stale and insufficient states.
- Sector/industry representations use exact approved effective-dated listings
  in the active release, not automatic largest-stock, fixed ETF or parent proxies.
  Preserve the reviewed sector mapping basis without fabricating absent coverage.
  ETF representations do not create stock industry memberships.
- Price history and refresh follow their existing selected-source and active-view boundaries.
  Opening stock detail automatically starts selected-company evidence under 021; rendering a
  table does not load a financial cohort. Errors and incomplete data remain visible.

### Preservation evidence

Existing coverage includes `tests/unit/ui/test_progressive_tape.py`,
`tests/unit/ui/test_performance_table.py`,
`tests/app/test_sector_stock_explorer.py` and
`tests/integration/test_region_discovery.py`.
T034-T035 and T047 in [tasks](tasks.md) protect this baseline.
Keep the [recorded browser evidence](quickstart.md#convergence-preservation-evidence-2026-10-30)
as historical observations, not a substitute for permanent regression tests.
Use controlled catalogs and injected providers; never alter user data to satisfy tests.

## Technical Context and Delivery

Reuse constrained Python, Streamlit, pandas, NumPy, Altair and yfinance dependencies,
existing parameter-keyed successful caches and session-private stable-ID selections.
Pure calculations/catalog/schema code belongs in `packages/market-data/src/market_data/`;
app acquisition, rendering and state stay in `src/market_leadership/`.
Reviewed publication/maintenance belongs to `services/market-structure/`.
Do not recreate moved helpers or introduce another authority/store.

For accepted future changes: add failing identity/catalog/chart/state tests, change
the smallest owned boundary, integrate the current workflows, then run focused
regressions and existing Ruff/strict Pyright gates. Preserve cached interaction
p95 <=2 seconds for up to 100 displayed entities in controlled runs; remote source
latency is not guaranteed. Price source/display rights, 001 technical criteria and 012
identity/membership safeguards remain prerequisites; company evidence and pre-publication
rights review follow 021.

## Constitution and Complexity

No new exception or architectural expansion is authorized. 015's existing fourth-tab
exception remains owned, time-bounded and tracked by
[issue #2](https://github.com/cempting/stocks-speckit/issues/2).
This documentation-only cleanup changes neither application behavior/style nor
the completion status of accepted pending work.
