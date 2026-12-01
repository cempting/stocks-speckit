# Technical Specification: `yfinance` Bulk Data Ingestion Interface

## 1. Overview
This specification defines the operational interfaces, parameters, concurrency patterns, and rate-limit mitigation protocols for bulk retrieval of historical market data (OHLCV) and fundamental metadata using the `yfinance` Python library.

---

## 2. Historical Market Data Interface (`yf.download`)

### 2.1 Purpose
Retrieves historical Open, High, Low, Close, and Volume (OHLCV) time-series data for multiple ticker symbols concurrently via internal multithreading.

### 2.2 Function Signature & Parameters
```python
yf.download(
    tickers: list[str] | str,
    start: str | None = None,
    end: str | None = None,
    interval: str = "1d",
    group_by: str = "column",
    auto_adjust: bool = True,
    threads: bool | int = True,
    progress: bool = True
) -> pandas.DataFrame
```

| Parameter | Type | Default | Operational Specification |
| :--- | :--- | :--- | :--- |
| `tickers` | `list[str]` or `str` | Required | List of ticker symbols (e.g., `["AAPL", "MSFT"]`) or space-delimited string. |
| `start` | `str` (`YYYY-MM-DD`) | `None` | Inclusive start date for historical query. |
| `end` | `str` (`YYYY-MM-DD`) | `None` | Exclusive end date for historical query. |
| `interval` | `str` | `"1d"` | Data granularity (e.g., `"1m"`, `"1h"`, `"1d"`, `"1wk"`, `"1mo"`). |
| `group_by` | `str` | `"column"` | MultiIndex hierarchy ordering: `"ticker"` places symbols at level 0; `"column"` places OHLCV fields at level 0. |
| `auto_adjust` | `bool` | `True` | Automatically adjusts OHLC prices for corporate actions (splits and dividends). |
| `threads` | `bool` or `int` | `True` | Enables concurrent HTTP requests. Pass an integer (e.g., `4`) to cap active worker threads. |
| `progress` | `bool` | `True` | Displays or suppresses the CLI download progress bar. |

### 2.3 Output Schema & Access Pattern
When `group_by="ticker"` is specified with multiple tickers, `yf.download()` returns a `pandas.DataFrame` indexed by `DatetimeIndex` with a two-level column `MultiIndex`: `(Ticker, Field)`.

```python
import yfinance as yf

tickers = ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA"]

data = yf.download(
    tickers=tickers,
    start="2024-01-01",
    end="2026-01-01",
    interval="1d",
    group_by="ticker",
    auto_adjust=True,
    threads=True,
)

# Slice an individual ticker's OHLCV DataFrame
aapl_df = data["AAPL"]
```

> **Edge Case Note:** When passing a single-element list (`len(tickers) == 1`), `yfinance` may return a single-level column `DataFrame` rather than a `MultiIndex` depending on library version.

---

## 3. Rate-Limit Mitigation & Batch Processing Protocol

### 3.1 Operational Constraints
Upstream endpoints enforce strict request quotas and raise `YFRateLimitError` or connection timeouts when queried with large symbol universes (hundreds or thousands of tickers) or unrestricted thread pools.

### 3.2 Mitigation Requirements
1. **Chunking:** Partition ticker universes into batches of `50` to `100` symbols per API invocation.
2. **Thread Capping:** Restrict `threads` to a low integer value (e.g., `threads=4`) rather than unrestricted `True`.
3. **Inter-Batch Throttling:** Enforce a deterministic sleep delay (`time.sleep()`) between consecutive batch executions.
4. **Empty Row Pruning:** Strip all-`NaN` rows (`dropna(how="all")`) per ticker to handle misaligned trading calendars or delisted symbols.

### 3.3 Reference Implementation
```python
import time
import yfinance as yf


def bulk_download_chunked(
    tickers: list[str],
    start: str,
    end: str,
    chunk_size: int = 50,
    pause: float = 2.0,
) -> dict:
  results = {}
  for i in range(0, len(tickers), chunk_size):
    chunk = tickers[i : i + chunk_size]
    df = yf.download(
        tickers=chunk,
        start=start,
        end=end,
        group_by="ticker",
        threads=4,
        progress=False,
    )
    for ticker in chunk:
      if len(chunk) == 1:
        results[ticker] = df.dropna(how="all")
      elif ticker in df.columns.get_level_values(0):
        results[ticker] = df[ticker].dropna(how="all")
    time.sleep(pause)
  return results
```

---

## 4. Fundamentals & Metadata Interface (`yf.Tickers`)

### 4.1 Purpose
`yf.download()` strictly retrieves time-series price and volume data. Non-time-series attributes—such as company profiles, valuation ratios, corporate calendars, and financial statements—must be queried through the `yf.Tickers` container interface.

### 4.2 Class & Method Specification
* **Initialization:** `yf.Tickers(tickers: str | list[str])` — Instantiates a container mapping each symbol to an underlying `yf.Ticker` object under `.tickers[SYMBOL]`.
* **Parallel Metadata Retrieval:** `tickers.get_info(threads: int = 2, progress: bool = True) -> dict` — Fetches `.info` metadata dictionaries across all initialized tickers concurrently.

### 4.3 Reference Implementation
```python
import yfinance as yf

tickers = yf.Tickers("AAPL MSFT GOOGL")

# Fetch metadata dictionaries in parallel (keep thread count low to prevent rate limits)
info_dict = tickers.get_info(threads=2, progress=True)

# Access individual financial statements via the underlying Ticker registry
msft_balance_sheet = tickers.tickers["MSFT"].balance_sheet
```

---

## 5. Interface Selection Matrix

| Data Requirement | Target Interface | Concurrency Control | Primary Output Structure |
| :--- | :--- | :--- | :--- |
| Historical OHLCV Prices & Volume | `yf.download()` | `threads=4` + Batch Chunking | `pandas.DataFrame` (MultiIndex) |
| Company Metadata & Ratios | `yf.Tickers.get_info()` | `threads=2` | `dict[str, dict]` |
| Financial Statements (Balance Sheet, Income, Cash Flow) | `yf.Tickers.tickers[SYM]` | Sequential / Low-Thread Iteration | `pandas.DataFrame` |
