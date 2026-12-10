# Validation Guide: Stock Detail Analysis

Use Python 3.12 and the existing `uv` environment with deterministic offline fixtures.
Preserve the active catalog, price-source authorization, caches and unrelated work.
Do not use synthetic identities for live-provider requests.

## Focused Checks

```bash
uv run pytest -m "not live" -q \
  tests/unit/domain/test_stock_chart.py \
  tests/unit/domain/test_consolidation.py \
  tests/app/test_stock_detail.py
```

Exercise both detail entry points, all six chart ranges, warm-up and history reuse,
missing/incomplete price or volume, stock switching, ticker-box labels and independent
company-evidence failures. Validate the six screening windows and longest-checkable-window
rule separately. Apply [019](../019-detail-score-reading/spec.md) to detail annotations
and [021](../021-company-evidence-reset/quickstart.md) to company evidence and scores.
Some existing tests may still assert the pre-reset application and must be reconciled during
implementation; a documentation edit does not establish a passing result.

## Browser and Release Gates

The human [T012](tasks.md) check remains open: at 1440px and 390px, verify chart,
controls and company evidence without overlap, clipping, page-wide horizontal scroll or
hover-only disclosure, including both entry points. Record the results before closing
the gate. Provider terms and display/derived-use rights require review before publication
or hosting.

The [historical validation record](https://github.com/cempting/stocks-speckit/blob/f535385a1cfa28aa19937600f187a5e721aac161/specs/017-stock-detail-analysis/quickstart.md)
retains earlier commands, results, limitations and visual observations; they do not prove
the post-reset behavior.
