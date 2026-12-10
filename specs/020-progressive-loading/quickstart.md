# Quickstart: Validate Progressive Loading

## Prerequisites

- Python 3.12, `uv`, the repository's existing dependencies and reviewed default catalog;
  see [repository setup](../../README.md#prepare-and-run-locally).
- Implementation must provide deterministic delayed/partial/rate-limited provider fixtures
  and a browser-accessible controlled run. Do not depend on live provider limits or issue
  uncontrolled requests to demonstrate throttling.

## Pre-change baseline

Recorded against Git revision `bb2aadd917b21dea6d439ba99d4626b49951667d` with existing
uncommitted feature 019 changes. These are counts asserted by the listed AppTest fixtures,
not observed network or HTTP counts. Each test uses its own controlled catalog and mocks.

- Sector Discovery: `test_discovery_uses_one_yfinance_path_and_discloses_dates` asserts one
  fake provider invocation for `TEST_ETF`.
- Industry/contained stocks: `test_contained_list_scores_once_and_reuses_listing_history`
  asserts one mocked cohort-score invocation and two mocked verified-listing history
  invocations; an unchanged rerun adds neither. It does not report a total provider or
  Streamlit-cache invocation count.
- Discovery detail: the same test asserts one additional mocked listing-history invocation
  for `AAA`; an unchanged shorter-range selection adds none.
- Find a stock: `test_lookup_requires_explicit_identity_and_listing_before_automatic_loading`
  asserts one mocked listing-history invocation and zero company-evidence invocations; its
  fake provider is called, but the exact count is not asserted.
- Separate industry-view provider counts, complete cache-layer counts, detail rerun provider
  counts and actual HTTP counts were not measured and must not be inferred from these mocks.

Verification:

```bash
uv run --no-sync pytest -m "not live" -q \
  tests/app/test_discovery.py::test_discovery_uses_one_yfinance_path_and_discloses_dates \
  tests/app/test_discovery.py::test_contained_list_scores_once_and_reuses_listing_history \
  tests/app/test_stock_lookup.py::test_lookup_requires_explicit_identity_and_listing_before_automatic_loading
```

Result: 3 passed; four dependency deprecation warnings. A later comparison must use the same
fixtures and identify any changes since this dirty-worktree baseline.

## Safety tests before implementation

The Phase 2 combined pytest command in [tasks.md](tasks.md) was run before implementation and
stopped at collection because `progressive_state` and `progressive_loading` did not exist.
Separately, the new provider tests produced 10 failures and one passing invalid-negative-limit
case: the failures expose missing batch limits, timeout, normalization, retry-limit validation
and injectable delays. The new cache tests failed because an ambiguous partial response was
published and a two-hour-old cached response was reused. These are pre-change observations,
not passing implementation results.

## Foundation progress

The state and coordinator checks plus the fixture tests currently pass:

```bash
uv run --no-sync pytest -q tests/unit/ui/test_progressive_state.py \
  tests/integration/test_progressive_coordinator.py tests/unit/test_progressive_fixture.py
```

Result: 34 passed. Focused Ruff and Pyright checks for the new state and coordinator modules
also passed. The cancelled-work capacity regression was confirmed failing before its fix.
The state model rejects stale values without a valid retrieval time within 24 hours, but
callers must still establish exact-request price authorization where applicable and check
expiry at presentation time. Company evidence follows 021's identity and cache rules.
The state and coordinator are not yet wired to the application.

The current provider/cache suite has 14 failing tests and 34 passing tests; batch/retry and
partial/expired-cache behavior remain unimplemented. These results do not satisfy the Phase 2
checkpoint or any browser acceptance gate.

### Interim Discovery row placeholders

The existing synchronous Discovery flow now displays temporary rows for known sector/industry
representations and contained stocks. These rows remain until the corresponding existing
whole-request load and rendering finish; they do **not** yet update independently per item.
The catalog and market-context stages show activity messages before row identities are known.
An unresolved stock is labeled `Not requested`, not `Loading...`; uncovered or invalid
representations are also distinguished.

On 2026-11-24, the local controlled fixture held `TEST_ETF` and then `TEST_STOCK_1`.
Browser observations at 1440px and 390px showed the corresponding ETF and stock loading rows,
including the unresolved stock; both placeholder tables fit the measured 390px viewport.
Releasing each request removed its placeholder and showed the existing tape. The synthetic
financial fixture did not produce scoreable facts. This check covers the interim placeholders
only, not independent completion, batching, responsive detail views, or the feature release gate.

## Controlled quote-summary and slow-stock validation

The 2026-11-24 planning addition requires new deterministic tests; no TBC request count or
elapsed-time baseline has been recorded yet. Use a synthetic `TBC`, not live market data or
a claim about the real listing. Extend the existing local fixture with independent profile,
statement and price outcomes and a fake clock/controlled holds. Before changing acquisition,
record fixture and worktree revision, an initial mixed-list load, an unchanged rerun and a
selected retry. For each symbol/component record application-controlled calls and attempts,
injected delays and elapsed time. Record actual HTTP requests only if separately instrumented,
otherwise mark their counts unavailable. Repeat the identical scenario after implementation.

The focused tests to add must prove:

1. A typed 404 returned by a supported acquisition boundary receives exactly one automatic
   attempt, while an internally swallowed/logged error, an empty profile and a fallback success
   are not falsely classified as confirmed 404s.
2. A 404/profile failure does not suppress requested financial statements, price history or
   another symbol's successful outcomes. Attach company facts only with a still-valid
   confirmed association under 021; financial score cohorts are retired by 021.
3. An unchanged session rerun adds zero identical component calls; explicit retry adds one
   selected new acquisition subject to the normal bounded policy. Other completed results
   remain intact. Changed listing, mapping, permission or view context rejects stale outcomes.
4. With one stock held, an independent peer becomes visible before the hold is released; the
   queue and active fundamentals requests stay within their documented process-wide bounds.
   The test must prove actual provider timeout and concurrency guarantees rather than treating
   a caller-side future timeout as cancellation of a running operation. For company
   profile, annual and quarterly operations, also follow 021's 10-second whole-request
   and confirmed-local-stop validation in [its quickstart](../021-company-evidence-reset/quickstart.md).
5. On 1440px and 390px browser viewports, observe pending, ready, failure and retry states;
   switch selection while a request is held and verify old outcomes never appear in the new
   view. This is separate from the interim synchronous placeholder observation above.

Until those tests and the provider-boundary feasibility checks exist and pass, the 404-specific
and independent-progress behavior is not implemented or validated. A controlled-fixture result
does not establish real provider latency, an account-wide request limit or a diagnosis of TBC.

For the selected documented-Yahoo-access investigation, record the official product-specific
documentation, supported data scope, access and use rights, cost, status/timeout/retry
semantics, and rate constraints before proposing integration. Review compatibility with the
constitution and feature 019; generic Yahoo API terms are not proof that this particular
Finance access exists or is authorized. This research step must not make live market-data
calls, register accounts, accept agreements or place credentials in the repository.

## Automated checks

From the repository root, after implementation:

```bash
uv run pytest -m "not live" -q tests/app/test_discovery.py tests/app/test_sector_stock_explorer.py tests/app/test_stock_detail.py tests/app/test_stock_lookup.py tests/app/test_progressive_tabs.py tests/unit/infrastructure/test_market_data_providers.py tests/unit/infrastructure/test_market_data_cache.py tests/integration/test_refresh_market_data.py
uv run ruff check src packages services tests
uv run pyright
uv run pytest -m "not live" -q
```

Add targeted tests for the new fixture and contracts to the test command when implemented.
The tests must exercise known row/cell and section transitions, both entry points, partial
success, exact cache reuse, fresh/failed refresh, obsolete context fencing, batch boundaries
(1, 5, 6), maximum concurrent calls, retry and timeout limits, `Retry-After`, and exhausted
or non-retryable failures. Test with injected clock/sleeper/downloader; report invocation
counts separately from actual HTTP counts.

## Browser checks

Run the local-only controlled fixture:

```bash
PYTHONPATH=. uv run --no-sync streamlit run tests/fixtures/progressive_loading_app.py \
  --server.address=127.0.0.1 --server.headless=true --server.port=18776
```

Open `http://127.0.0.1:18776/?fixture=control` in one tab and
`http://127.0.0.1:18776/` in another. In the controller choose `catalog` and `catalog`,
or `history`/`evidence` and a synthetic symbol such as `TEST_STOCK_1`; hold an item before
triggering that workflow, then release, fail, or rate-limit it from the controller. Request
invocations are listed there. Once resolved, an item can be held again. The fixture uses an
isolated temporary catalog/evidence store and synthetic prices; extend its company-evidence
fixtures for the cash-flow and profile states required by 021. Stop the fixture server after
the checks.

At 1440px and 390px, record the viewport, fixture settings, workflow, observed results and
any unresolved gaps:

1. Enter Discovery and hold catalog or market-data responses. Confirm a table placeholder
   appears first; after identities are known, each pending sector row and cell has a loading
   state. Release one result while another remains blocked; verify the former renders.
2. Select a sector and repeat for industry rows, then select an industry and repeat for
   contained-stock rows and mini-charts. Verify Total Score stays unavailable without a
   financial cohort request. Inject an item failure and confirm successful rows remain.
3. Open a stock from Discovery and Find a stock. Delay chart and company evidence separately;
   verify each requested section shows and exits its own placeholder, ready sections remain
   visible, and automatic company-evidence requests are limited to the selected stock.
4. Change sector, industry, stock and chart range during a delayed load; verify old-context
   results never appear as current, including before a queued rerun is processed. Refresh
   with failure and verify the exact-request stale/failed state if eligible.
5. Verify touch-accessible navigation, readable labels and state explanations, no overlapping
   content, and discoverable table-local scrolling on the phone viewport.

Use the [UI](contracts/progressive-ui.md), [acquisition](contracts/acquisition.md) and
[data model](data-model.md) for precise acceptance conditions. Browser evidence is required;
automated component snapshots alone do not satisfy responsive usability.
