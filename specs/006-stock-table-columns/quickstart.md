# Quickstart: Stock Table Columns

## Prerequisites

- Python 3.12 and the repository's `uv` environment.
- Deterministic stock-table fixtures for XL, L, M, S, missing, invalid, unloaded, failed,
  and placeholder capitalization evidence.

## Focused Validation

Run the relevant checks:

```bash
uv run pytest \
  tests/unit/test_fundamentals.py \
  tests/unit/ui/test_progressive_tape.py \
  tests/integration/test_stock_evidence.py \
  tests/app/test_sector_stock_explorer.py -q

uv run ruff check src/market_leadership tests
uv run pyright
```

Expected outcomes:

- The table shows exactly Price chart + 50 MA, Volume chart, Ticker, CAP Type, and Total
  Score, in that order. The Ticker button includes the company name; no separate Name column appears.
- Under the 019 amendment, capitalization boundaries display XL at $50B, L at $10B through
  below $50B, M at $2B through below $10B, and S for positive values below $2B. Verify USD
  denomination and the listing binding; absent or invalid cases display Unavailable.
- CAP Type shows Unavailable without valid current capitalization; table rendering does not
  invoke a provider request. Its post-score-retirement acquisition path remains unresolved.
- Total Score is always Unavailable; chart-cell and placeholder disclosures remain visible.

## Manual End-to-End Validation

1. Start the application with controlled stock and capitalization fixtures, then select an industry.
2. Confirm the table shows the five required columns.
3. Confirm eligible stocks at $50B, $10B, $2B, and below $2B show XL, L, M, and S respectively.
4. Confirm missing, invalid, failed, and placeholder capitalization evidence shows Unavailable.
5. Confirm Total Score is Unavailable and the price/50 MA and volume evidence
   cells retain their disclosures.

These are target checks following the [021 reset](../021-company-evidence-reset/quickstart.md),
not a claim that the current application has already changed.
