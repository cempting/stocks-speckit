# Quickstart: Validate Technical Assessments

This is a validation guide for the future implementation, not evidence that it is already
available. Use the repository root and its existing Python 3.12/uv environment. The active
catalog and price-source authority must be configured as described in the
[project README](../../README.md); live data is optional for deterministic tests and provider
rights must be reviewed before publication or hosting.

### Implementation environment

On 2026-12-13, `.venv/bin/python --version` reported Python 3.12.15,
`.venv/bin/python -m pytest --version` reported pytest 8.4.2, and `uv` was available at
`/opt/homebrew/bin/uv`. No dependency installation was needed for these checks.

### Design revision during implementation

On 2026-12-13 the user chose the existing industry-relative windows instead of the retired
heartbeat detector, historical peer medians for breakouts, the exact industry's members as
an industry-representation baseline, and membership selection for stocks with multiple
verified industries. The earlier heartbeat-specific plan and tasks are superseded. The
specification-quality checklist was reviewed before this revision and was not changed by
the implementation workflow; it does not certify the revised specification.

The initial test-first run on 2026-12-13,
`.venv/bin/python -m pytest -q tests/contract/test_technical_assessment.py tests/integration/test_historical_consolidation.py`,
failed at collection because `market_data.domain.technical_assessment` and
`historical_industry_medians` did not yet exist. This is expected absence, not passing
implementation validation.

An intermediate run of the two new suites plus the existing consolidation and chart
unit suites passed 53 tests. Targeted Ruff and Pyright checks also passed using the
project interpreter. This does not establish integration, UI, browser, comprehension or
release readiness; the remaining tasks are tracked in [tasks.md](tasks.md).

The latest foundation regression run used:

```bash
.venv/bin/python -m pytest -q tests/contract/test_technical_assessment.py tests/integration/test_historical_consolidation.py tests/unit/domain/test_consolidation.py tests/unit/domain/test_stock_chart.py
.venv/bin/ruff check packages/market-data/src/market_data/domain/technical_assessment.py src/market_leadership/application/consolidation_windows.py tests/contract/test_technical_assessment.py tests/integration/test_historical_consolidation.py tests/support/technical_assessment_fixtures.py
.venv/bin/pyright --pythonpath .venv/bin/python packages/market-data/src/market_data/domain/technical_assessment.py src/market_leadership/application/consolidation_windows.py
```

The commands passed: 62 tests, Ruff, and production-source Pyright. The real catalog fixture
now exercises historical listing and membership boundaries. Additional scorer tests reject
invalid resistance evidence and count observed, rather than expected, sessions.

The existing price request authority intentionally bypasses source-permission checks and the
legacy industry-median loader does not revalidate after acquisition. The new scoring path
must independently enforce and revalidate source authorization and mapping revisions before
its results can be displayed or cached; the passing foundation tests do not establish this.

On 2026-12-19, added regression cases for truncated, stale, gapped and invalid peer histories
and incomplete or reordered detector windows. The first four regression cases failed before
the fix. The foundation command above then passed 71 tests; targeted Ruff and production-source
Pyright also passed. Historical medians now require complete valid sessions for each peer window.
Assessment orchestration, cache fencing and the detail panels remain unimplemented.

Additional controlled tests verify that historical detector results require matching
industry-specific peer medians and at least five peers, and that truncated, stale, gapped,
invalid and missing member histories have per-window exclusion reasons. A real existing
detector result is also checked against the scorer. These checks do not yet establish that
the application has acquired or authorized the peer evidence.

On 2026-12-20, source-mismatch tests initially failed because historical median acquisition
did not accept an expected provider. The loader now excludes nonempty peer histories with
missing or mismatched source identity, records the exclusion per window and binds the expected
source to median evidence; the in-memory assessment rejects a different source. This does not
establish that those histories were authorized or acquired through the production path. The
five focused scoring, peer, consolidation and chart suites passed 90 tests; targeted Ruff and
production-source Pyright also passed.

The historical median loader now reuses a bounded request across consecutive cutoffs with
identical eligible member and listing records. A separate authority guard checks reviewed
price-source permissions and catalog revision before and after a supplied operation. It is
not yet connected to a production acquisition path and cannot by itself validate membership,
listing identity, provenance, or cache writes.

The previous focused run passed 86 tests across the stock-assessment integration, historical
median, scoring contract, consolidation and chart suites. The existing Discovery, stock
lookup and stock detail app suites passed 75 tests. Ruff and Pyright passed for the changed
scoring and historical-median production sources. These results do not complete T047 or its
dependent cache, UI and release-validation tasks.

On 2026-12-22, stock details in Discovery and Find a stock, and selected-industry details,
were wired to the shared panel. The runtime verifies the exact selected listing, historical
industry peers and reviewed price-source permissions, rechecking catalog and authority during
acquisition and cache reuse. Successful exact-context histories and deterministic assessments
use one-hour caches; refresh creates a new generation and does not fall back to an old result.
Incomplete histories are not cached as successful requests. A missing approval or comparable
evidence produces an unavailable total, while independently valid components remain visible.

The new cache and detail tests initially failed because their interfaces and UI were absent.
The regression run below passed **284 tests** (12 dependency deprecation warnings):

```bash
.venv/bin/python -m pytest -q tests/integration/test_technical_history_cache.py tests/integration/test_stock_technical_assessment.py tests/integration/test_industry_technical_assessment.py tests/app/test_technical_assessment_panel.py tests/app/test_stock_technical_assessment.py tests/app/test_industry_technical_assessment.py tests/contract/test_technical_assessment.py tests/integration/test_historical_consolidation.py tests/unit/domain/test_consolidation.py tests/unit/domain/test_stock_chart.py tests/integration/test_industry_representations.py tests/integration/test_stock_evidence.py tests/app/test_stock_detail.py tests/app/test_stock_lookup.py tests/app/test_sector_stock_explorer.py
```

The following targeted checks also passed; Pyright reported zero errors and warnings:

```bash
.venv/bin/ruff check src/market_leadership/application/technical_assessment.py src/market_leadership/ui/cache.py src/market_leadership/ui/components/technical_assessment.py src/market_leadership/ui/components/stock_detail.py src/market_leadership/ui/workflows/stock_lookup.py src/market_leadership/ui/workflows/discovery_page.py tests/fixtures/catalogs/ui.py tests/integration/test_technical_history_cache.py tests/integration/test_stock_technical_assessment.py tests/integration/test_industry_technical_assessment.py tests/app/test_technical_assessment_panel.py tests/app/test_stock_technical_assessment.py tests/app/test_industry_technical_assessment.py tests/app/test_sector_stock_explorer.py
.venv/bin/pyright --pythonpath .venv/bin/python src/market_leadership/application/technical_assessment.py src/market_leadership/ui/cache.py src/market_leadership/ui/components/technical_assessment.py src/market_leadership/ui/components/stock_detail.py src/market_leadership/ui/workflows/stock_lookup.py src/market_leadership/ui/workflows/discovery_page.py
```

In an isolated Streamlit browser fixture, the selected industry showed a 25/100 score with
five peers at 1440×900 and 390×844; the Discovery stock showed a score at 390×844; Find a
stock showed an insufficient-peer result with independent components at both widths. At
390px the inspected stock and industry pages had a document and main width of 390px.
The refresh button and navigation were exercised with mouse clicks. This is not a complete
touch, stale/failure-state or desktop/phone acceptance run; the browser tasks remain open.
Real-participant comprehension and provider-rights review remain open release gates.

## 1. Run targeted controlled checks after implementation

Implementation must add domain, integration and app tests for the contracts. Run the new
test files together with relevant existing regression suites (use the actual names chosen
by the implementation):

```bash
uv run pytest -q tests/unit/domain/test_consolidation.py \
  tests/unit/domain/test_stock_chart.py \
  tests/integration/test_industry_representations.py \
  tests/integration/test_stock_evidence.py \
  tests/app/test_stock_detail.py tests/app/test_stock_lookup.py \
  tests/app/test_sector_stock_explorer.py
```

Additionally run the new targeted historical-window, technical-assessment and detail-view tests.
They must cover all inputs and outcomes in the
[assessment contract](contracts/technical-assessment.md), including 50/25/25, SMA and
resistance equality, 2x volume, five-session edges, first crossing, six historical windows,
longest-checkable-window semantics, cutoff-correct membership, peer counts and medians,
no-look-ahead, missing sessions, stale/failing data, split evidence, exact approved mapping,
unsupported basket and stock/industry parity. Confirm tests initially fail against absent behavior.
For caching, verify unchanged reruns do not fetch again; refresh or a changed identity,
mapping, authority, ruleset, date or input does not reuse an unrelated result.

Then run the repository quality checks:

```bash
uv run ruff check src packages services tests
uv run pyright
uv run pytest -m "not live" -q
```

Record failures and pre-existing baseline gaps rather than treating an incomplete run as a
pass.

## 2. Validate real views

```bash
uv run streamlit run streamlit_app.py
```

In a browser:

1. In **Discovery**, select an industry with an approved ETF and open its assessment. Confirm
   approved identity, dates, three components, supporting interval and limitations. Repeat
   for an unrepresented industry and a basket without comparable volume; neither may show a
   numeric total or substitute a different ETF. Check an industry with no members.
2. Open a stock from Discovery, then open a verified stock through **Find a stock**. Confirm
   score and evidence match the controlled data and remain stable across chart-range changes.
   Confirm the stock table's Total Score remains unavailable and company evidence survives.
3. Exercise a stale, incomplete and failing response with a controlled local fixture. Confirm
   the total disappears, the reason is visible, independent current evidence stays labeled,
   and retry does not silently show a prior score as fresh.
4. Repeat the affected views at 1440px and 390px widths. Record dimensions, actions, results,
   any clipping, touch/hover issues, and unresolved gaps. Table-only scrolling must be
   discoverable; ordinary page content must not require horizontal scrolling.
5. In a representative comprehension check, at least 90% of participants must identify the
   duration, breakout status, strongest recent volume ratio and limitations within two
   minutes. Record sample size and results; do not infer this from automated tests.

Expected exact states and identity rules are in [detail-ui.md](contracts/detail-ui.md) and
[data-model.md](data-model.md).
