# Quickstart: Validate Simplified Live Discovery

> **Superseded validation workflow (2026-11-06):** Retained as historical evidence,
> not executable setup for the current app. Use [004's validation guide](../004-sector-stock-explorer/quickstart.md)
> and current four-tab contracts. Completion evidence is in the [ledger](../task-history.md);
> do not restore old catalogs, modes or selectors.

> **2026-10-31 alignment:** Independent JSON/environment catalog setup below is historical.
> Feature 004's current pre-cutover runtime uses reviewed database membership;
> [feature 010](../010-manifest-csv-catalogs/spec.md) targets one validated manifest-backed
> regional stock CSV/hierarchy release for both tabs. Preserve live/no-fallback checks, but do
> not restore obsolete settings or treat these old steps as file-only migration validation.

## Prerequisites

- Python 3.12 and development dependencies installed with `uv sync`.
- Network access to yfinance.
- `STOCK_MEMBERSHIP_CATALOG` pointing to a reviewed live membership catalog.
- Former company-display approval configuration is superseded by 021; this historical
  workflow is not an executable setup guide.

## Run

```bash
uv run streamlit run streamlit_app.py
```

## Manual Validation

1. Confirm the root interface has only **Discovery** and **Industry Deep-Dive** tabs.
2. Open Discovery and confirm no evidence-mode or provider selector is present.
3. Confirm the page identifies yfinance and the requested/observed data dates.
4. Disconnect the provider or enter an unavailable condition; confirm an explicit error appears
   and that no snapshot, fixture, comparison, or alternate-provider result is shown.
5. Open Industry Deep-Dive with valid catalog configuration. Confirm the catalog identifies itself
   as live and allows dated sector/industry/member selection.
6. Remove or invalidate the catalog configuration. Confirm member display is blocked and dependent
   selected stocks are cleared without showing synthetic data.

## Automated Validation

```bash
uv run pytest tests/app/test_discovery.py tests/app/test_progressive_tabs.py
uv run ruff check src tests
uv run pyright
```

Tests must use deterministic doubles for yfinance responses; no automated test may depend on live
market availability.
