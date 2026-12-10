# Quickstart: Validate Company Evidence Reset

These are implementation and release checks, not results from the planning phase. The new
fixtures and tests described here must be added before the feature can pass. Use Python 3.12
and the existing development environment; see [repository setup](../../README.md).

## Documentation reconciliation

T044 reconciled the superseded company-evidence and financial-score documentation and
responsive requirements before implementation. Completed historical work is not reset
acceptance; unchecked prior work and the human browser gates remain open. The documentation
link scan found 13 missing source targets in unchanged 009/010 research and one unresolved
anchor in the unchanged 008 quickstart; these pre-existing links are outside this cleanup.
Historical Git targets were verified locally, and `git diff --check` passed.

## Deterministic automated checks

Add focused offline tests for the contracts in [the data model](data-model.md),
[acquisition](contracts/company-evidence-acquisition.md), and
[UI](contracts/company-evidence-ui.md), then run them alongside affected existing suites:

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
a fake clock, controlled failures, two reviewed issuer associations and a held response.
Prove at least:

1. Both detail entry points start automatic acquisition of only the selected company's
   required data; unchanged rerun and A-to-B-to-A return to a fresh result make no
   equivalent new provider call. Changing the association or mapping prevents reuse.
2. Latest interpretable quarterly/annual positive, zero, negative, missing, invalid-period,
   missing-currency, and failing statements produce the correct indication and provenance.
   An unresolved reviewed association prevents provider acquisition; provider identity
   mismatch or insufficient period continuity prevents attribution after acquisition.
3. Profile and statement successes, unavailable fields, failures and delays remain independent
   when each result has independently corroborated issuer identity;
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
6. Fresh cache hits, targeted retry/refresh, failure non-caching, explicit failure, and
   bounded provider attempts/concurrency/timeouts behave as contracted without silent
   provider switching. Report provider-invocation counts separately from HTTP counts.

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
a partial failure, a retry, and switching stock during a held request. Check actual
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
