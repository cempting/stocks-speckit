# Validation Guide: Detail Company Score Reading

**Status**: The original offline selectors passed on 2026-11-18. The 2026-11-23 fetching
amendment is not yet implemented or validated. This guide does not authorize live-provider tests
or public data publication. Browser and usability gates remain open.

See the [implementation plan](plan.md), [data model](data-model.md),
[company score contract](contracts/company-score.md), and
[stock detail reading contract](contracts/stock-detail-reading.md), and
[fetching contract](contracts/yfinance-fetching.md).

## Prerequisites

- Run from the repository root with Python 3.12 and the existing `uv` environment.
- If the environment is unavailable, restore the checked-in dependency set with
  `uv sync --all-packages`. Do not add a dependency for this feature.
- Use injected fixtures. Do not request live company or market data from a synthetic catalog.
- Provider display and derived-use permissions remain a release gate before public deployment.

## Focused Automated Checks

Run these selectors after the domain and detail slices. They are the default offline proof for
this feature.

```bash
uv run pytest -m "not live" -q \
  tests/unit/domain/test_fundamental_pillars.py \
  tests/unit/domain/test_consolidation.py \
  tests/unit/ui/test_sector_chart.py \
  tests/app/test_stock_detail.py \
  tests/app/test_stock_lookup.py \
  tests/app/test_discovery.py
```

Then run Ruff and Pyright on the touched domain, detail, lookup, and test files. Run the relevant
unit and integration suites, followed by the full test suite when practical. Record the outcome
or, if a full run is impractical, the reason it was not run.

## Expected Outcomes

- The company-score fixture tests prove nominal budgets, equal sharing of a counted pillar,
  exclusion of missing facts, not-meaningful P/E, dividends uncounted when zero yield is the
  only dividend fact, half-up
  rounding, labels from exact shares, and five-quarter history without later valuation.
- A fixture with no counted pillar returns an unavailable reading and does not emit score 0.
- Detail AppTests show "Company score" and do not show "Peer scorecard", "Fundamental pillars",
  or a consolidation interval control.
- The detail chart still shows price, both moving averages when the fixture has history, aligned
  volume, and the six ranges. No consolidation shade is passed to the chart.
- Discovery AppTests still show each contained-stock row's peer Total Score from one cohort.
  Opening a row and returning leaves that list result in place. The list does not show the
  company score.
- Find a stock AppTests open a detail without calling the peer-score function for that detail.
- Screening consolidation unit tests still pass without a detail-chart annotation assertion.
- Chart, score, profile, and quarterly fixture failures remain independently visible.

## Selector Result

Recorded after the detail company-score implementation. No dependency was added. No live-provider
test was run.

```text
uv run pytest -m "not live" -q \
  tests/unit/domain/test_fundamental_pillars.py \
  tests/unit/domain/test_consolidation.py \
  tests/unit/ui/test_sector_chart.py \
  tests/app/test_stock_detail.py \
  tests/app/test_stock_lookup.py \
  tests/app/test_discovery.py
79 passed
```

Ruff reported no issues on the touched domain, detail, lookup, Discovery, and test files. Pyright
reported 0 errors on the touched production files. One failed financial load is turned into an
error outcome in `src/market_leadership/ui/components/company_evidence.py` so the detail can show
"Company score could not be read" without hiding the chart.

## Release Gates Not Proved by the Selectors

- T048: SC-001 and SC-002 review of 10 verified details with mixed complete and missing facts;
  record identification times and scoring correctness. For SC-006, check all sampled history
  points for absence of later valuation and each sample with five scoreable quarters for the
  change; if history or a qualifying five-quarter sample is unavailable, leave that check open.
- T049: SC-003 task with 10 investors unfamiliar with the detail; record correct responses.
- T050: SC-004 check of 10 qualifying stocks at all six chart ranges.
- T051: SC-005 check of 10 sampled details at both 1440px and 390px, including touch,
  no-hover readability and page-wide scrolling.
- Provider display and derived-use rights review before hosted publication.

These gates remain open until their specified checks are performed and their results recorded.

## Fetching Amendment Validation (Pending)

### Partial T028 authority and provenance work

The request and cache boundaries now require current reviewed price authority. Discovery and
Find a stock pass reviewed contexts through their history paths, and industry-median reuse
rechecks the current catalog and permission. The persistent cache schema is now 6; older
entries are not reused because their publication timestamps did not establish the acquisition
time. Successful newly acquired frames retain their acquisition-completion timestamp on a
cache hit. The remaining typed per-symbol outcomes, overlapping-batch reuse, freshness,
snapshot migration and compatibility work are not complete.

Offline checks with synthetic assessments and no live requests:

- The targeted authority, cache timestamp and industry-median regressions passed: 85 tests.
  The timestamp regression failed first with `KeyError: 'retrieved_at'` before the cache change.
- A further in-flight revocation regression failed first because the derived medians were returned
  after permission was revoked during acquisition; the subsequent focused four-test
  authority/provenance selector passed after revalidation was added.
- Discovery, Find a stock and stock-history tests passed: 33 tests. These use mocked providers,
  not real provider-rights evidence.
- The broader provider and cache compatibility selectors
  `tests/contract/test_runtime_market_data_providers.py`,
  `tests/contract/test_market_data_provider.py`, and
  `tests/unit/infrastructure/test_market_data_cache.py` had 128 passes and 29 failures. Their
  legacy direct request/cache fixtures do not yet provide the required authority; they must be
  migrated rather than bypassing authorization. This run preceded the schema-6 bump and the
  additional timestamp regression.
- Authorized disk-cache fixtures now verify the one-hour fresh boundary, future timestamps,
  expiry during authority revalidation, unchanged acquisition timestamps on reuse, and that an
  ambiguous mixed response does not publish a success or replace a prior successful generation.
  The controlled-time and partial-response cases failed before the change. The current batch
  cache still does not reuse individual successes across overlapping batches; T032 remains open.
- Ruff and Pyright passed on the touched authority and UI production files; Ruff passed on the
  updated test fixtures.

The daily-history snapshot CLI resolves reviewed contexts from the configured current catalog
and price assessments, and the request path revalidates them. Each snapshot source entry uses
`daily_history:<provider-symbol>` and retains that symbol's actual UTC acquisition time; missing
or invalid times prevent publication. This changes the source dataset labels from the former
single `daily_history` entry, so external manifest consumers must account for per-symbol source
entries. Cached timestamps are not reset to snapshot publication time.

T028 remains unchecked: typed per-symbol outcomes, further provider compatibility and the
other outstanding contract requirements still need implementation and validation. Browser,
human review, provider-rights and security gates remain open.

If Discovery reports a missing reviewed price-source assessment, check that
`COMPANY_EVIDENCE_ROOT` points to the intended readable evidence store and that it contains an
approved, current `yfinance` price assessment for collection, normalized retention, display and
derived use. A financial assessment does not grant price permissions. Discovery reports this
condition without displaying a traceback and does not request prices.

### Recording reviewed price permissions

A trusted deployment owner must review the source terms, coverage and intended uses before
recording an assessment. Recording an assessment does **not** establish or verify provider
rights. Do not copy synthetic test evidence into a real store. Restrict command and evidence
store access to trusted operators; the optional quarantine workflow is not required.

The existing maintenance tools must be installed (`uv sync --all-packages` for development or
the app's `maintenance` extra). Run the following from the project root, replacing **every**
angle-bracketed value with actual review details. Ensure the evidence root matches the
`COMPANY_EVIDENCE_ROOT` used by the running application (default `.data/company-evidence`):

```bash
uv run --no-sync python -m market_leadership.company_evidence_admin review-source \
  --source-id yfinance --role price \
  --publisher "<reviewed publisher>" \
  --terms-url "<reviewed public terms URL>" \
  --coverage-reference "<reviewed coverage evidence>" \
  --authority "<review authority>" \
  --status approved --reviewed-at "<YYYY-MM-DD>" \
  --review-reference "<review evidence reference>" \
  --expires-at "<YYYY-MM-DD>" \
  --structured-capability "<reviewed daily-history capability>" \
  --allowed-host "<reviewed data host>" \
  --permission collection --permission normalized_retention \
  --permission display --permission derived_use \
  --evidence-root "<same evidence root as the app>" \
  --expected-revision none
```

Only record uses the review actually permits; Discovery currently requires all four shown. The
expiry flag is optional, but use one if the review expires. `none` is valid only for a new price
assessment. The command prints a revision: use it as `--expected-revision` for an update or
revocation. For revocation, rerun with the current revision, `--status revoked` and **no**
`--permission` flags; retain the provenance and review arguments. A stale revision is rejected.
Restart the app after changing its environment. Permission changes in the same store are checked
again before cached prices are reused.

The synthetic command-to-runtime regression initially failed because `price` was not accepted by
the command parser; after adding price and derived-use options, the full administration selector
passed 14 tests. This narrow administration repair was made while T028 remains incomplete; it
does not complete the remaining T082/T083 feature validation or other release gates.

T077 added regression fixtures for a zero dividend yield with a positive eligible payout:
both components count unless an explicit non-payer status excludes the pillar. On the existing
scorer, `uv run --no-sync pytest -m 'not live' -q tests/unit/domain/test_fundamental_pillars.py`
passed all 9 tests, and Ruff passed on that file. No production behavior was changed and no
failing baseline is claimed. The original selector result above did not include these fixtures.

### Unmodified baseline (T025)

The original baseline ran `uv run --no-sync python tests/benchmarks/active_view_fetch.py`
offline before the fixture is enriched. The deterministic downloader returns one valid bar on
2026-10-23 for each requested symbol. Both views request
the same 2026-10-01 through 2026-10-23 window through `CachedMarketDataProvider` and
`YFinanceProvider`. View A contains AAPL, MSFT, NVDA, SPY and XLF; view B contains the
overlapping AAPL, SPY and XLF subset. The sequence is A, unchanged A rerun, B, A return.
A new temporary cache is used per run; no live provider is contacted.

| Request | Mocked downloader calls | Elapsed |
|---|---:|---:|
| A | 1 | 0.311347 s |
| Unchanged A rerun | 0 | 0.252036 s |
| B | 1 | 0.043782 s |
| Return to A | 0 | 0.007220 s |
| Total | 2 | 0.614525 s |

There were four cache-wrapper calls, of which two were served entirely by the existing cache.
The two downloader calls match the provider invocations in this all-success fixture; no
per-symbol HTTP requests within yfinance are modeled. Durations are diagnostic and depend on
the local environment. This baseline used symbols and dates only: it did not model reviewed
listing identities, mapping revisions or permissions.

After the request boundary supports verified context, extend the T025 fixture using explicitly
synthetic reviewed listings `fixture:AAPL`, `fixture:MSFT`, `fixture:NVDA`, `fixture:SPY`
and `fixture:XLF`, a catalog-computed revision from a valid synthetic reviewed catalog, and
matching test-only permissions for each listing. Preserve the authoritative symbols, windows and A, unchanged A,
B, A-return sequence above under one unchanged current reviewed catalog revision. These
permissions are synthetic test inputs, not evidence of live
provider or listing rights. Require exactly one provider invocation overall and zero additional
mocked downloader calls on the unchanged fresh rerun. The subset B must reuse matching
validated per-symbol successes from A; test missing, denied and mismatched identities, windows,
parameters and permissions and targeted refresh without invalidating unrelated symbols.
Separately test changed bindings, superseded revisions and unavailable catalog authority
against warm-cache and forced requests; an unrelated catalog revision change makes all
old-revision price entries ineligible even if their mappings are unchanged.
Compare request counts for the preserved workload, explicitly disclose the added test context
and retain the original baseline unchanged; do not claim an identity-aware pre-change
measurement. Record counts and timings; timing is diagnostic and not a provider SLA.
Once the fixture is enriched, the same command runs the post-change fixture, not a reconstruction
of the historical baseline.

### Workflow-level baseline (T045; T046 comparison pending)

Run `uv run --no-sync pytest -m "not live" -q -s tests/benchmarks/test_active_view_workflow.py`
in a fresh process. The fixture uses the actual Discovery ETF sector/industry views, stock list,
and stock detail, with A = stock list, B = AAA detail, and A = return to list. Four synthetic
verified stocks AAA, BBB, CCC, DDD and one synthetic verified ETF TEST_ETF have reviewed fixture
catalog identities and mappings. No company association or financial permission is invented;
the cohort score is deliberately replaced with an explicit offline error so financial acquisition
is excluded. Price responses are mocked at the yfinance downloader. Its synthetic daily bars include weekends
to make the requested date coverage deterministic; this is not market-session validation.

The cutoff is 2026-10-23. The provider requests use inclusive application windows 2025-04-21
through 2026-10-23 (ETF and stock batch), 2025-12-17 through 2026-10-23 (four individual list
windows), 2025-04-23 through 2025-12-16 (AAA detail gap), and 2025-04-23 through 2026-10-23
(industry comparison batch). The mocked downloader receives the exclusive end one day later.
The benchmark starts with an empty temporary disk cache, empty session listing cache and a fresh
process's Streamlit caches. It uses no live provider.

Source revision `bb2aadd917b21dea6d439ba99d4626b49951667d` had substantial existing uncommitted
feature changes, including the previously implemented download lock and `threads=False`. This
is a **post-concurrency-change** baseline, not a verified pre-amendment workflow baseline. No
earlier workflow baseline was measured; improvement against one cannot be claimed.

| Step | Workflow renders | Disk lookups (hits/misses) | Provider | Mock downloader | Elapsed |
|---|---:|---:|---:|---:|---:|
| ETF sector view | 1 | 1 (0/1) | 1 | 1 | 0.543193 s |
| ETF industry view | 1 | 1 (1/0) | 0 | 0 | 0.082619 s |
| A stock list | 1 | 6 (1/5) | 5 | 5 | 0.257035 s |
| A unchanged rerun | 1 | 1 (1/0) | 0 | 0 | 0.105866 s |
| B stock detail | 2 | 4 (2/2) | 2 | 2 | 0.302063 s |
| A return | 1 | 1 (1/0) | 0 | 0 | 0.101153 s |
| Total | 7 | 14 (6/8) | 8 | 8 | 1.391929 s |

The seven renders each enter the Discovery workflow; there are **14** calls to
`RequestedDailyHistoryProvider` in total because a render may also issue stock-history or
industry-comparison requests. The Streamlit per-member price cache
had 20 lookups (16 hits, 4 misses), 4 seed calls and 1 batch request. The session verified-listing
cache had 21 dictionary lookups (17 key hits, 4 misses) and 5 writes; a key hit can still require
an older-window gap, so it is not necessarily a complete reuse. Five verified-window loads
occurred. Discovery's cached deterministic calculation executed twice across seven workflow
renders; the other five calls reused its result. That calculation cache is **not** a Streamlit
price-response cache: Discovery fetches ETF price history through the request adapter and disk
cache on each render. The stock-detail path also uses the session listing cache described above,
not the separate selected-listing Streamlit cache. No cache was added for this measurement.

Mocked downloader calls are not HTTP measurements and the timing is diagnostic. The B click
caused two Streamlit renders; both are counted. After the port change, T076 adapts the fixture's
provider/cache instrumentation and supplies any required test-only identity and permission
context without changing its synthetic listings, cutoff, views, navigation, requested workload,
initial cache state or exclusion of financial acquisition; T046 then reruns it. The recorded baseline remains
unchanged. Record the fixture and instrumentation changes, identify any measurements or cache
layers that are no longer directly comparable, and include zero downloader calls on the
unchanged rerun. Do not infer live permissions from test-only context.

### Provider compatibility baseline (T053: post-change verification pending)

Before changing the provider port, the offline command below passed 48 tests. The added
regressions exercise both concrete adapters through provider selection and the disk cache,
verify that a selected-provider failure does not call an alternative, and verify that
provider-specific cache entries and targeted refresh remain separate.

```bash
uv run --no-sync pytest -m "not live" -q \
  tests/contract/test_runtime_market_data_providers.py \
  tests/unit/infrastructure/test_market_data_cache.py
```

T053 covers the pre-change baseline and additionally requires
`tests/contract/test_market_data_provider.py` for the Parquet snapshot contract; record the
additional selector separately rather than altering the 48-test result above. T028 inventories
the yfinance, Massive, Parquet, request-wrapper and cache implementations; T074 separately
requires their compatibility tests and affected test doubles to be reconciled and rerun after
the provider-port and cache changes. T054 records any needed migration and versioning guidance.
A behavior change to ambiguous empty results must not be hidden as an unchanged compatibility
claim.

On 2026-11-24, before T028, the three T053 selectors were run separately in the current
worktree:

| Selector | Result |
|---|---|
| `tests/contract/test_runtime_market_data_providers.py` | 22 passed |
| `tests/contract/test_market_data_provider.py` | 22 passed |
| `tests/unit/infrastructure/test_market_data_cache.py` | 26 passed, 3 failed |

The cache failures concern publication of an ambiguous partial response, reuse of a two-hour-old
history cache entry, and preservation of the prior generation after an ambiguous forced refresh.
They were already present in the worktree when this baseline was run. A combined pre-change
rerun of all three selectors on 2026-11-24 returned 70 passed and the same three failures.
The existing batch cache publishes a generation even when a symbol is empty, does not enforce
the one-hour lifetime, and replaces the previous generation on an ambiguous forced refresh.
Those are baseline failures, not successful behavior. The first test currently expects no
batch generation at all; after the planned per-symbol cache change, T074 must reconcile that
expectation with the contract allowing validated individual successes to be cached while
excluding ambiguous failures. The other two expectations continue to require expiry and
preservation of the prior success. This completes the T053 baseline, not T074 verification,
and does not replace the earlier 48-test result.

The existing provider-policy selector before implementation returned 8 passed and 11 failed.
The existing process-wide isolation test passed; the failures include missing explicit timeout,
batching, bounded retry configuration and injected retry delays. Subsequent targeted tests
confirmed that an ambiguous empty neighbor does not currently trigger a retry (1 passed), while
six delay, classification and single-symbol retry cases fail because the adapter does not yet
accept an injected sleeper. A directly raised typed 404 is covered by the new test; this does not
establish that a yfinance-internal quote-summary 404 reaches the public adapter.
These are offline test outcomes, not live provider measurements. T052 remains open until its
explicit single-symbol retry fallback is covered and the complete fail-first baseline is recorded.

On 2026-11-24, the expanded provider selector
`uv run --no-sync pytest tests/unit/infrastructure/test_market_data_providers.py -q` returned
9 passed and 20 failed before the selected-retry fixture was refined. A focused rerun of the
selected-retry, ambiguous-neighbor and cross-instance isolation cases returned 2 passed and
3 failed: the zero-retry case exposed the missing retry-intent argument, and the other two
exposed the missing injected sleeper. The new request-boundary test
`test_missing_identity_context_is_rejected_before_cache_or_acquisition` also failed because
the current wrapper accepted a request without identity context. These are fail-first results,
not passing implementation or proof of the complete T052/T075 contracts; both tasks remain open.
After adding `Retry-After` boundary cases and an ordinary-refresh batch check, the focused
provider selector returned 2 passed and 8 failed: the existing empty-neighbor and ordinary
refresh cases passed; the failures still report missing injected sleeper or retry intent.
Ruff lint passed for both affected test files. Ruff format reports pre-existing formatting
differences in the provider test file.

HTTP-date `Retry-After` boundary fixtures use an injectable wall clock, and the integer
`Retry-After` fixtures now use valid HTTP delay-seconds values. The full offline provider selector
`uv run --no-sync pytest tests/unit/infrastructure/test_market_data_providers.py -q --tb=no`
returned **10 passed, 26 failed** before policy implementation; failures include missing batching,
timeout, retry bounds, injected sleeper and retry intent. The HTTP-date cases also require an
injectable wall clock. These are fail-first results, not a passing implementation.

The expanded T052 provider selector
`uv run --no-sync pytest tests/unit/infrastructure/test_market_data_providers.py -q --tb=short`
returned **10 passed, 39 failed** before policy implementation. It adds absent and unreadable
`Retry-After` instructions, finite fractional delays, two 10-second waits, selected-retry
exhaustion for all retry limits, and a diagnostic-versus-retry case. The current adapter lacks
the injected sleeper, clock and intent interfaces, so these failures do not yet demonstrate
the downstream policy assertions. The cross-instance isolation test passed using synchronization
events rather than a timed sleep; the ambiguous-neighbor and ordinary-refresh tests also passed.
T057 will exercise diagnostic classifications and request semantics in detail. These are
deterministic offline results, not provider or HTTP measurements.

After the header-exposure policy was clarified, the same provider selector with `--tb=no`
returned **10 passed, 53 failed**. Added cases cover direct and response-attached headers,
case-insensitive names, unavailable versus inspectably empty headers, and a surfaced public
`YFRateLimitError`; injected responses do not establish that yfinance exposes live headers.
The isolated public-rate-limit regression reached its assertion and failed because the current
adapter reports `retryable=False`. The three existing isolation, ambiguous-neighbor and
ordinary-refresh cases passed. The other new policy tests primarily fail on the missing sleeper,
UTC clock or intent interfaces, before exercising their downstream assertions. No production
policy has been implemented by this test task.

The T075 fail-first selector across `tests/unit/domain/test_company_evidence.py`,
`tests/integration/test_company_evidence.py` and
`tests/contract/test_runtime_market_data_providers.py` returned **43 failed, 49 deselected**
before T028 and T078. The missing-context regression reached its assertion: the current wrapper
accepted a request without identity context. Existing source assessments reject the proposed
price role, the legacy store has no role-specific lookup, and the request service has no injected
clock or assessment authority; most new cases therefore do not yet reach their downstream
authorization assertions. The existing financial-role permission and versioned-store round-trip
regressions passed (2 passed). All new approvals and identifiers are synthetic; this does not
establish provider rights. Ruff passed for the affected tests.

The T081 offline administration selector
`uv run --no-sync pytest tests/integration/test_company_evidence_admin.py -q
-k 'price_review or review_price_permissions' --tb=no` returned **9 failed, 4 deselected** before
T078/T082. The existing command rejects `price` as a role, so the new create/update/revoke and
negative cases do not yet reach their persistence assertions. The existing source-administration
selector passed (2 passed). The fixtures remove quarantine configuration from the test
environment and use only synthetic evidence; they do not establish provider rights. Ruff passed.

The T026/T027 outcome selector
`uv run --no-sync pytest tests/unit/infrastructure/test_market_data_providers.py -q
-k 'flat_single_stock_or_etf or mixed_stock_etf_multiindex or flat_multi_symbol_response or explicit_retries_keep_success' --tb=no`
returned **5 failed, 63 deselected** before T028/T029. Four cases reached the absent per-symbol
state on the existing DataFrame results; the mixed selected-retry case stopped at the missing
intent argument. Existing concurrency isolation, adjusted batch normalization and ambiguous
neighbor controls passed (3 passed); the bounded retry controls are recorded under T052 above.
Ruff passed. The new outcome assertions remain to be verified after the port migration.

The T085 selector
`uv run --no-sync pytest -q tests/unit/infrastructure/test_market_data_providers.py
-k 'combined_retry_after_metadata_and_deliberate_retry or empty_exception_headers_and_inaccessible_response_headers or conflicting_or_unreadable_metadata_never_retries_immediately' --tb=short`
returned **18 failed, 68 deselected** before T029. Four direct regressions reached their
assertions and showed a second immediate downloader attempt for conflicting or unreadable
instructions on both 429 and 503 responses. The other 14 cases stopped at the missing injected
sleeper interface, before the metadata and retry assertions. Ruff passed. The fixtures inject
public-style metadata and do not establish that live yfinance exposes these responses; passing
policy behavior remains to be verified after implementation.

The T089 partial-metadata selector
`uv run --no-sync pytest -q tests/unit/infrastructure/test_market_data_providers.py
-k '503_partial_unavailable_headers_never_retries_immediately or empty_exception_headers_and_inaccessible_response_headers or response_status_uses_default_when_allowed or combined_retry_after_metadata_and_deliberate_retry' --tb=short`
returned **20 failed** before T029. Both direct 503 cases reached the assertion and showed that
the current provider retried immediately instead of surfacing the first failure. The other
18 cases stopped at the missing injected `sleeper` interface; their delay, unavailable-header
and deliberate-retry assertions remain to be verified after T029. The existing partial-header
fixture now expects the clarified stop policy for 503 as well as 429. Ruff passed for the test
file. Injected metadata does not establish that live yfinance exposes these shapes.

The T090 selector
`uv run --no-sync pytest -q tests/unit/infrastructure/test_market_data_providers.py -k 'visible_retry_after_with_inaccessible_other_mapping or rate_limit_with_visible_and_inaccessible_headers_never_retries_immediately' --tb=no`
returned **16 failed** before T029. Two direct 429 cases reached the assertion and showed
immediate retries instead of an explicit failure. All 14 clock-injected cases stopped at the
missing `sleeper` constructor argument; their 429, 503, wait-boundary and deliberate-retry
assertions remain unverified until T029. Ruff passed for the test file. These injected
metadata shapes do not establish live yfinance behavior.

The earlier T075 request-boundary fixtures now use a published reviewed catalog and its current
listing and revision, matching the later T088 authority requirement. Running
`uv run --no-sync pytest -q tests/contract/test_runtime_market_data_providers.py -k 'price_context_and_intent_cross_selection_and_cache_without_private_values or price_context_requires_only_permissions_for_intended_uses or price_authority_revocation_blocks_cached_and_forced_requests or t088_synthetic_catalog_changes_are_valid_and_reviewed' --tb=short`
produced **3 passed, 3 failed**: catalog revision fixtures passed, while the three
request-boundary tests stopped at the missing `RequestMarketData` `utcnow` constructor
argument. Their authorization and cache assertions have not yet been reached.

T078 adds the `price` source-assessment role and the `derived_use` permission. Reviewed price
assessments use the existing version-1 record envelope in the separate `price-sources/` category;
legacy financial/disclosure records remain under `sources/` and are not promoted to price
approval. Callers must request the price role explicitly; role mismatch and a missing record fail
explicitly. Price and financial records for the same source have independent revisions.
The assessment and company-evidence suites passed **38 tests**, and the existing source-admin
selector passed **2 tests**. Ruff and Pyright passed for the affected production files.
The combined assessment, evidence composition and fundamental-cache regression selector passed
**47 tests** (one dependency deprecation warning).
The T075 request-boundary checks remain open for T028/T031–T032 and T084; no price approval
was created for a real provider. T054 still owns final compatibility and cache migration guidance.
The separate T088 selector
`uv run --no-sync pytest -q tests/contract/test_runtime_market_data_providers.py -k t088 --tb=short`
returned **37 failed, 3 passed, 56 deselected** before the remaining T028 work. The three
passing cases verified that synthetic reviewed catalogs can represent a changed binding,
missing listing and unrelated revision change while retaining unchanged stock/ETF mappings
where applicable. All 37 boundary cases stopped at the missing `RequestMarketData` `utcnow`
constructor argument, before warming a cache or reaching the authority and acquisition
assertions. That historical result did not prove production boundary enforcement. Ruff passed
for the test file. These results do not alter the historical T075 baseline. T039–T042 cover
retained stale-price behavior.

T028 remains in progress. Isolated request-identity, outcome, and current-catalog authority
checks passed **44 tests** using synthetic assessments and catalogs, including revoked
assessments, changed or missing listings, unavailable/invalid catalog entries, and a stock/ETF
pair. Ruff and Pyright passed for the touched production files. Those isolated checks did **not**
exercise the production request, disk-cache or Streamlit-cache boundaries. After subsequent
request and disk-cache integration, the T088 selector passed **40 tests**; T084 still owns the
complete verification after the downstream request, cache and stale-display work.
The broader `tests/unit/infrastructure/test_market_data_cache.py` and
`tests/unit/infrastructure/test_market_data_providers.py` run returned **79 failed, 36 passed**.
Failures included unpublished cache/outcome behavior and the not-yet-implemented yfinance
batching, timeout, and retry interfaces; this run is not evidence that T028 or its downstream
tasks are complete.

The current targeted snapshot, cache, provider and T088 selector passed **90 tests**, including
the current-catalog snapshot path and mixed acquisition timestamps. A separate snapshot/cache
compatibility selector passed **50 tests**. Ruff and Pyright passed on the touched snapshot and
cache production files; no live provider was contacted.

The combined benchmark, provider and cache selector passed 56 tests. Ruff and strict Pyright
passed for the new workflow benchmark. A direct strict Pyright run on the two existing
provider/cache test files reported 404 diagnostics; the amendment-wide T043 type-check remains
open. Repository-wide `git diff --check` also reports trailing whitespace in the unrelated,
already-modified `specs/001-market-leadership-screener/contracts/consolidation.md`; the touched
tracked test diffs pass that check.

Run the existing focused selectors above plus the affected tests:

```bash
uv run pytest -m "not live" -q \
  tests/unit/infrastructure/test_market_data_providers.py \
  tests/unit/infrastructure/test_market_data_cache.py \
  tests/contract/test_runtime_market_data_providers.py \
  tests/integration/test_yfinance_fundamentals.py \
  tests/integration/test_fundamental_cache.py \
  tests/integration/test_company_evidence.py \
  tests/unit/test_load_stock_history.py \
  tests/app/test_discovery.py \
  tests/app/test_stock_lookup.py
```

Fixtures must verify all available/missing financial mappings and units, mixed stock/ETF
single- and multi-symbol responses, ambiguous empty results, partial batch failure, bounded
retries, independent requests and failures, cache identity, targeted refresh, and permission
changes. Inject a clock for the 24-hour stale boundary: show an eligible exact-match last
success with stale label, retrieval time and failure at the boundary, but never for older,
unmatched or unauthorized data. Verify that stale results are not silently used as fresh
scoring or screening inputs and that current snapshots cannot prove past availability.
Run Ruff and Pyright on all changed Python files. Browser-check changed workflows at 1440px
and 390px; record results separately. Default validation remains offline.

## Out of Scope for This Check

- Changing feature 014 peer formulas or feature 017 list-cohort fallback.
- Adding an insider transaction ledger, ETF metadata workflow, or second provider.
- Live yfinance requests.

## Stock-List and Local Quarantine Amendment (In Progress)

The CAP label presentation is implemented, but verified listing and USD eligibility remain
open under T086–T087. No failure-diagnostic, quarantine, or operator-authentication
implementation is claimed by this section. Implement and test the remaining behavior in the
[stock-list and quarantine contract](contracts/stock-list-quarantine.md); its additional UI,
storage and deployment security gates remain open.

T055's CAP selector returned **10 failed, 9 passed** before T056, including failures for the
new label boundaries, visible legend and Discovery rendering. After T056, the focused selector
passed **19 tests**. The wider unit tape and Discovery run, excluding the existing long-entity
name test, passed **81 tests, 2 deselected**. Ruff and production Pyright passed.
A broader run including `tests/app/test_sector_stock_explorer.py` returned **166 passed and
6 failed**: one long-industry-name expectation, three stock-list state expectations, one
hidden-proxy request assertion and one region session-state assertion. Those failures did not
assert CAP labels; their baseline and causes were not established in this run.

A separate synthetic single-row browser fixture, not the full Discovery workflow, showed a
24px ticker and 24px XL label at measured CSS viewports **1440×800** and **390×844**, with
the label inside the viewport and no page-wide horizontal overflow. The legend was readable
without hover. This narrow check does not complete the broader T072 browser release gate.

After implementation, run the existing offline provider, cache and Discovery selectors above,
plus focused unit and AppTests for the new CAP, diagnostic, quarantine and operator surfaces.
Use synthetic provider responses and an isolated temporary database. Verify:

1. CAP values immediately below and exactly at $2B, $10B and $50B map to S/M/L/XL;
   absent, invalid and ineligible evidence stays unavailable and the peer list score is intact
   where its underlying uses remain permitted.
   Verify direct USD designation and documented source-rule cases, missing, unknown and non-USD
   denomination, unsupported currency assumptions, and missing, mismatched or unverified
   listing binding. Use synthetic evidence and verify no currency conversion or extra CAP fetch;
   synthetic source rules do not establish actual provider behavior. Test CAP-display denial
   separately from denial or revocation affecting peer-score inputs: block affected acquisition,
   cache reuse and scoring, expose non-score states when required inputs are not permitted, and
   reject cached or session-held scores dependent on a revoked cohort input. Retain independently
   permitted scores and unrelated row actions.
2. Mixed batches retain valid symbols. Empty data remains ambiguous; injected typed timezone
   and no-price errors are distinguished from other errors without private global state. An
   individual diagnostic is deliberate and bounded; verify provider parameters and failure
   isolation, collisions, verified class-share equivalence and suffix preservation. Verify
   each displayed stock, ETF or benchmark with unverified dotted equivalence exposes a notice
   beside its symbol in the active view without turning a successful result into a failure,
   including stock details opened from Discovery and Find a stock. An identical dotted
   ticker/provider-symbol pair without reviewed dot-to-hyphen equivalence retains the notice;
   an explicitly reviewed same-listing dotted-to-hyphen pairing does not show it. Do not add
   symbol displays solely for this check.
3. With an injected UTC clock, candidates never block, only reviewed exact-scope approvals block,
   approval expiry is no more than seven days, and release, expiry, manual retry, updated
   mapping and different windows behave as specified. Check explicit retry intent reaches the
   provider separately from refresh and diagnostic, uses one-symbol yfinance calls with T047's
   retry limits, and preserves unrelated successes. In a controlled UI-to-provider fixture,
   verify that a selected retry reaches the downloader despite an eligible matching cached
   value while an unrelated cached success remains usable. A quarantine retry is one logical
   request, potentially containing bounded provider attempts, not an automatic release. Check concurrent
   writes, corrupt or unavailable storage, atomic audit and no secrets in persistent data.
4. An unconfigured or unauthorized operator cannot mutate. Test missing/empty secrets and
   invalid, outdated, wrong-deployment or listener-fingerprint-mismatched verification/review
   records; test five failures in a rolling 15 minutes, the resulting 15-minute deployment-wide
   lock across concurrent and new sessions and restarts, limiter failure, both the 15-minute
   idle and one-hour total authorization expiry boundaries across new sessions and concurrent
   attempts before restart and after a new sign-in,
   and invalidation of existing authorization on restart with reauthentication required. Verify
   secret-free logs and targeted actions. Before enablement, the
   deployment owner
   verifies and records loopback binding and absence of external proxies/tunnels; security review
   checks the evidence. The trusted owner prevents external tunnels, disables operator access
   before planned deployment/network changes and immediately upon discovering exposure, and
   reverifies with review before re-enabling. Test owner revocation during an authorized session
   and failure to read the verification record. A flag or record alone is not proof of network
   isolation; the application does not claim continuous detection of an independently added
   tunnel.
5. In a real browser at 1440px and 390px, measure that the CAP label and ticker have matching
   rendered font sizes. Verify readable list failures and operator controls, touch use, no
   page-wide scrolling, normal four-tab behavior when disabled, and the optional fifth tab when
   enabled. Check SC-015's notice beside each affected displayed stock, ETF and benchmark
   symbol without hover in the affected active views, including stock details opened from
   Discovery and Find a stock, using verified and unverified fixtures.
   Record actual results; AppTests alone do not close this gate.

Repeat the recorded T025 and T045 workflows after the shared retrieval changes. Report the
counts, any diagnostic requests, and timings separately; do not describe mock calls as HTTP.
