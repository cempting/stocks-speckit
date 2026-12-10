# Quickstart: Validate Company Evidence Reset

These are implementation and release checks, not results from the planning phase. The new
fixtures and tests described here must be added before the feature can pass. Use Python 3.12
and the existing development environment; see [repository setup](../../README.md).

## Documentation reconciliation

T044 reconciled the superseded company-evidence and financial-score documentation and
responsive requirements before implementation. Completed historical work is not reset
acceptance; the later issuer-matching and ETF-preview clarifications require the additional
pre-implementation reconciliation tracked in T004 of the regenerated task backlog.
Unchecked prior work and the human browser gates remain open. The documentation
link scan found 13 missing source targets in unchanged 009/010 research and one unresolved
anchor in the unchanged 008 quickstart; these pre-existing links are outside this cleanup.
Historical Git targets were verified locally, and `git diff --check` passed.

## Pre-implementation inventory

T001 inventory baseline: Git revision `b35a35ac95cafba6d02282ee8cfc890209bf3ac2` on
`21-reboot-stock-data`, with the feature-021 planning and feature-012 reconciliation
changes uncommitted. This describes existing code, not completed reset behavior.

- **Entry points and consumers**: Discovery and Find a stock call the shared stock-detail
  and company-evidence controls in `src/market_leadership/ui/workflows/discovery_page.py`,
  `src/market_leadership/ui/workflows/stock_lookup.py`,
  `src/market_leadership/ui/components/stock_detail.py`, and
  `src/market_leadership/ui/components/company_evidence.py`. Financial grading and peer
  scores also use `src/market_leadership/ui/workflows/fundamental_grading.py`,
  `src/market_leadership/application/score_industry.py`, and
  `packages/market-data/src/market_data/domain/{fundamentals,peer_scores}.py`.
- **Acquisition and administration**: `src/market_leadership/bootstrap.py` wires the
  current loader `src/market_leadership/application/load_company_evidence.py`, provider
  adapter `src/market_leadership/infrastructure/yfinance_fundamentals.py` and file
  adapter `src/market_leadership/infrastructure/company_evidence_files.py`. The
  `src/market_leadership/company_evidence_admin.py` entry delegates to
  `services/market-structure/src/market_data_tools/company_evidence_admin.py`.
- **Shared authority boundary**: `packages/market-data/src/market_data/domain/company_evidence.py`
  and `packages/market-data/src/market_data/company_evidence.py` contain both issuer and
  source-assessment records; `src/market_leadership/application/ports.py`,
  `src/market_leadership/application/request_market_data.py`, and
  `src/market_leadership/application/load_stock_history.py` use price authority. Preserve
  price assessments, exact listing/issuer continuity, and their administration and cache
  checks while retiring company-only financial/research permissions and snapshots.
- **Stored files and schemas**: `COMPANY_EVIDENCE_ROOT` defaults to
  `.data/company-evidence`; `sources/`, `price-sources/`, and `bindings/` have hashed
  identities and revision pointers, while `entries/`, `snapshots/`, and `locks/` hold
  snapshot references, immutable evidence and writer locks. Formats are
  `company-source-assessments-1`, `company-issuer-bindings-1`,
  `company-evidence-entry-1`, and `company-evidence-snapshot-1`. Never delete the shared
  root or assume existing financial snapshots satisfy the replacement contract.
- **Caches**: `src/market_leadership/ui/cache.py` has one-hour fundamentals and
  company-financial caches, a 24-hour stored-snapshot cache, and a scorecard cache.
  Listing-history cache schema is 3; `src/market_leadership/infrastructure/market_data_cache.py`
  uses schema 6 and Discovery's cache schema is 6. Preserve authorized price keys and
  keep new company results in a separate namespace.
- **Tests and fixtures**: Existing coverage includes `tests/unit/domain/test_company_evidence.py`,
  `tests/unit/test_price_request_context.py`, `tests/unit/infrastructure/test_market_data_cache.py`,
  `tests/integration/test_company_evidence*.py`, `tests/integration/test_stock_membership.py`,
  `tests/integration/test_yfinance_fundamentals.py`, `tests/app/test_discovery.py`,
  `tests/app/test_stock_lookup.py`, `tests/app/test_stock_detail.py`,
  `tests/app/test_fundamental_grading.py`, and `tests/app/test_score_industry.py`.
  Existing synthetic support is in `tests/company_evidence_helpers.py` and
  `tests/fixtures/progressive_loading.py`.
- **Prior open work**: Features 002, 011 and 014 are historical redirects, not new
  implementation backlogs; 001 and 006 retain unrelated screening/table requirements.
  Feature 012 retains membership, lookup and listing continuity; 013 retains structure,
  issuer-registry and price authorization work; 017 retains technical detail; 019 retains
  price authority, quarantine and responsive checks; 020 retains independent progressive
  updates, bounded requests, exact-context retry and browser gates. In particular 020
  T019/T023/T028/T031/T032/T039/T041/T044/T045 are still open. Feature 021 supersedes
  only conflicting company-evidence and financial-score portions; none of those prior
  open tasks are marked complete by this inventory.

### Preservation baseline

At the T001 revision with only documentation and synthetic fixture changes,
`uv run --no-sync pytest -m 'not live' -q tests/unit/test_price_request_context.py tests/integration/test_stock_membership.py tests/app/test_discovery.py tests/app/test_stock_lookup.py`
passed: **52 passed, 4 deprecation warnings**. No reset application code had been
implemented. Separately, the new fixture and existing progressive fixture passed six
focused tests; this is fixture validation, not feature acceptance.

### Later clarification reconciliation

T004 reconciled feature 012's issuer specification, data model, plan and task guidance
with automatic or developer-confirmed associations under 021 while retaining independent
listing-history continuity. Feature 020's acquisition, model, plan, task guidance and
validation guide now refer to confirmed-association and partial-outcome rules instead of
requiring provider corroboration in every case or retaining score cohorts. Features 008
and 010 now distinguish 021's isolated ETF preview from representation approval and
catalog publication. Existing task markers in those four features remain unchanged; local
file links and `git diff --check` passed. No implementation or browser acceptance is
implied by this reconciliation.

### Provider execution risk

Local inspection of installed yfinance 0.2.66 found that the public `Ticker.get_info()`
and `Ticker.get_cash_flow()` signatures do not expose a timeout argument. Its internal
transport uses per-request timeouts and shared singleton session/cookie state; this does
not establish a bound for an entire getter or safe concurrent access. No real-provider
timeout or concurrency guarantee has been demonstrated. A local offline spawn experiment
terminated and reaped held real getter invocations after synthetic responses, with a ready
peer completing independently; it excluded worker startup and did not exercise the app,
real network, shared disk cache or platform lifecycle. This is feasibility evidence, not
acceptance. T007 and T016 must establish the required behavior at the actual boundary before
concurrent company requests are enabled; do not treat a waiting future's timeout as proof
of cancellation. T016 provides profile, annual and quarterly getter entry points for the
T019 foundation gate; story tasks later map the returned evidence.

## Deterministic automated checks

Add focused offline tests for the contracts in [the data model](data-model.md),
[acquisition](contracts/company-evidence-acquisition.md), and
[UI](contracts/company-evidence-ui.md), including the
[ETF preview](contracts/etf-preview.md), then run them alongside affected existing suites:

```bash
uv run --no-sync pytest -m "not live" -q \
  tests/unit/test_company_evidence_reset.py \
  tests/integration/test_company_evidence_reset.py \
  tests/app/test_company_evidence_reset.py
uv run --no-sync ruff check src packages services tests
uv run --no-sync pyright
uv run --no-sync pytest -m "not live" -q
```

The three `test_company_evidence_reset.py` files above are planned, not present or passing
by virtue of this document. Keep their tests deterministic with synthetic provider responses,
a fake clock, controlled failures, independent issuer references and held responses.
Prove at least:

1. Both detail entry points start automatic acquisition of only the selected company's
   required data; unchanged rerun and A-to-B-to-A return to a fresh result make no
   equivalent new provider call. Changing the association or mapping prevents reuse.
2. Latest interpretable quarterly/annual positive, zero, negative, missing, invalid-period,
   missing-currency, and failing statements produce the correct indication and provenance.
   Annual failure with a valid quarter and quarterly failure with a valid year each show the
   valid period as partial and not confirmed latest. Targeted retry preserves the successful
   result and recomputes. Identity mismatch or insufficient continuity prevents attribution.
3. Profile and statement successes, unavailable fields, failures and delays remain independent
   when each result has a still-valid confirmed issuer association;
   moat and orders are unavailable rather than fabricated when no explicit claim exists.
   Ambiguous empty responses are indeterminate failures. A selection change while a request
   is held cannot publish the old company's result.
4. Old stored evidence and scores are ignored; every list Total Score is `Unavailable`;
   detail scores and broad financial metrics/history are absent, while supporting cash-flow
   facts, company size, charts, other stock-list columns and technical screening remain.
5. Company evidence does not require source-rights assessment records. Price acquisition
   and cache reuse still enforce their unchanged source checks and catalog identity rules.
   Retire only old company-specific machinery; exercise shared price-source administration,
   persistence, and rollback.
6. Confirm matching regulator IDs and independently verified domains automatically; test
   missing and conflicting evidence, failed provider identity responses, eligible manual
   confirmation after successful provider responses with neither, one, or both identity
   fields, rejected conflict overrides, cross-session persistence, changed evidence,
   duplicate decisions and revision-checked writes. Verify no reference obtained solely
   from the provider or ticker/name can establish a match.
7. Test a mapped and unmapped industry, resolved ETF and unverified candidate, price and
   authorization failure, holdings with weights, established matches and nonmatches,
   unknown identities/coverage, ambiguous emptiness, targeted retry and stale generations.
   Verify listing-verification guidance and unchanged mapping in every preview outcome.
8. Test CAP Type at each 019 threshold with existing eligible values and unavailable for
   absent, non-USD, unknown-currency, mismatched and unverified values; assert zero
   label-only requests and conversions. Do not retain score loading to populate the label.
9. Fresh cache hits, targeted retry/refresh, same-session terminal-failure reuse, failure
   non-caching and bounded provider attempts behave as contracted without silent provider
   switching. Prove the one-history/two-company limits and actual timeout/concurrent-access
   behavior rather than inferring it from a future timeout. Report provider-invocation
   counts separately from HTTP counts.
10. For each of profile, annual cash flow and quarterly cash flow, start the actual adapter
    boundary against a controlled held operation and verify the deadline is 10 seconds from
    execution start, not enqueue. Verify timeout reporting and stop initiation at 10 seconds;
    when stop confirmation remains absent at 12 seconds, verify cleanup failure reporting,
    continuing cleanup and no slot reuse before confirmation. Verify local termination,
    independently ready peer progress, rejection of late results, targeted retry and
    preserved independent successes. Exercise cancellation/termination
    failure and escalation, queue saturation, worker startup, broken/blocked IPC, shared
    provider-managed disk state and cleanup at shutdown; report any inability to stop work
    explicitly. Include worker startup and response transfer in the execution budget.
    Validate supported platforms and orphan prevention. A controlled test does not establish
    a remote provider guarantee.

Run the repository's existing relevant price, catalog, identity and UI regression suites
as identified during implementation. A passing new suite is not evidence that these other
surfaces are preserved.

## Controlled browser validation

Extend the local-only progressive fixture to provide the new synthetic company-evidence
results and controls, then launch it:

```bash
PYTHONPATH=. uv run --no-sync streamlit run tests/fixtures/progressive_loading_app.py \
  --server.address=127.0.0.1 --server.headless=true --server.port=18776
```

Open `http://127.0.0.1:18776/?fixture=control` and
`http://127.0.0.1:18776/`. Use the fixture controller to hold/release and fail individual
synthetic evidence components; see the [existing fixture guide](../020-progressive-loading/quickstart.md#browser-checks).
At **1440px** and **390px**, exercise both Discovery and Find a stock, each evidence state,
a partial failure, a targeted retry, switching stock during a held request, issuer review
and ETF preview including incomplete holdings. Check actual
intermediate browser frames, readable provenance, touch/keyboard actions, no clipping or
hover-only information, preserved charts and list columns, and `Unavailable` scores.
Record viewport, fixture settings, workflow, request counts, observations and gaps. Stop
the fixture server afterwards. AppTest's final snapshot alone does not prove intermediate
browser rendering.

## Publication and migration

Before hosting or publishing, review and document applicable provider terms and rights.
Keep old evidence files and shared price/identity authority intact during cutover; verify
that old company records cannot supply the new evidence or scores. Document backup,
rollback and any optional individually scoped cleanup before an operator takes action.
