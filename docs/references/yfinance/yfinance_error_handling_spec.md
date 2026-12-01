# Technical Specification: `yfinance` Error Handling, Symbol Normalization & Quarantine Protocol

## 1. Overview
This specification defines the diagnostic taxonomy, pre-flight ticker normalization rules, programmatic error capture mechanisms, and quarantine lifecycle required to handle symbol-level failures during bulk data ingestion via `yfinance`.

---

## 2. Error Taxonomy & Root-Cause Classification

During bulk execution (`yf.download()`), individual symbol failures do not raise blocking Python exceptions. Instead, `yfinance` emits stderr log warnings, populates the affected ticker columns with `NaN`, and registers the failure reason inside `yf.shared._ERRORS`.

| Upstream Error Message | Failure Classification | Root Causes | Remediation Strategy |
| :--- | :--- | :--- | :--- |
| `possibly delisted; no timezone found` | **Metadata Resolution Failure (Permanent / Formatting)** | • Entity delisted, acquired, or bankrupt.<br>• Ticker symbol renamed (e.g., `FB` → `META`).<br>• Incorrect class-share delimiter (e.g., `BRK.B` instead of `BRK-B`).<br>• Missing or invalid exchange suffix (e.g., `VOE` instead of `VOE.VI`). | Apply pre-flight symbol normalization. If failure persists, classify as permanently inactive and move to quarantine list. |
| `possibly delisted; no price data found` | **Range / Coverage Failure (Temporal)** | • Symbol exists in directory, but zero trades occurred within `[start, end)`.<br>• Query window precedes IPO date or post-dates delisting date.<br>• Date range spans only non-trading days (weekends/exchange holidays). | Validate listing active dates against query bounds; isolate from active daily ingestion if delisted prior to window. |

---

## 3. Pre-Flight Symbol Normalization Rules

Upstream Yahoo Finance endpoints enforce strict formatting conventions that differ from standard exchange feeds (e.g., Bloomberg, Reuters, or ISO MIC formats):

1. **Case Standardization:** All ticker strings must be stripped of whitespace and converted to uppercase.
2. **Share-Class Delimiter Conversion:** Single-character share classes separated by a dot (`.`) must be converted to a hyphen (`-`) (e.g., `BRK.B` → `BRK-B`, `BF.A` → `BF-A`).
3. **Exchange Suffix Preservation:** Multi-character exchange suffixes separated by a dot (`.`) must be preserved intact (e.g., `VOE.VI` for Vienna Stock Exchange, `SAP.DE` for XETRA, `NESN.SW` for SIX).

### 3.1 Reference Normalization Function
```python
def normalize_ticker(symbol: str) -> str:
  """
    Normalizes ticker symbols to Yahoo Finance conventions:
    - Converts single-letter share classes (e.g., BRK.B -> BRK-B).
    - Preserves multi-character exchange suffixes (e.g., VOE.VI -> VOE.VI).
    """
  cleaned = symbol.strip().upper()
  parts = cleaned.split(".")
  if len(parts) == 2 and len(parts[1]) == 1:
    return f"{parts[0]}-{parts[1]}"
  return cleaned
```

---

## 4. Programmatic Error Capture Interface

### 4.1 Operational Requirements
1. **State Reset:** Clear `yf.shared._ERRORS` immediately prior to each `yf.download()` batch invocation to prevent stale error bleed-over from prior batches.
2. **Log Suppression (Optional):** Set the `yfinance` logger level to `logging.CRITICAL` when structured programmatic error tracking replaces console output.
3. **Dual-Condition Validation:** A ticker shall be marked as valid if and only if:
   * It is absent from `yf.shared._ERRORS`.
   * Its extracted `DataFrame` slice contains at least one non-`NaN` observation (`not sub_df.dropna(how="all").empty`).

### 4.2 Reference Implementation
```python
import logging
import pandas as pd
import yfinance as yf

# Suppress redundant console warnings when structured error capture is active
logging.getLogger("yfinance").setLevel(logging.CRITICAL)


def download_with_error_tracking(
    tickers: list[str], start: str, end: str, threads: int = 4
) -> tuple[dict[str, pd.DataFrame], dict[str, str]]:
  """
    Executes bulk OHLCV download while isolating and classifying failed symbols.

    Returns:
        valid_data: Mapping of ticker -> cleaned OHLCV DataFrame.
        failed_tickers: Mapping of ticker -> diagnostic error string.
    """
  normalized_tickers = [normalize_ticker(t) for t in tickers]
  yf.shared._ERRORS.clear()

  df = yf.download(
      tickers=normalized_tickers,
      start=start,
      end=end,
      group_by="ticker",
      threads=threads,
      progress=False,
  )

  valid_data: dict[str, pd.DataFrame] = {}
  failed_tickers: dict[str, str] = {}

  for ticker in normalized_tickers:
    # 1. Inspect internal yfinance error registry
    if ticker in yf.shared._ERRORS:
      failed_tickers[ticker] = str(yf.shared._ERRORS[ticker])
      continue

    # 2. Extract ticker slice and verify non-empty payload
    if len(normalized_tickers) == 1:
      sub_df = df
    else:
      sub_df = df[ticker] if ticker in df.columns.get_level_values(0) else None

    if sub_df is None or sub_df.dropna(how="all").empty:
      failed_tickers[ticker] = "No price data returned in requested date range"
    else:
      valid_data[ticker] = sub_df.dropna(how="all")

  return valid_data, failed_tickers
```

---

## 5. Quarantine & Skip-List Lifecycle Protocol

To conserve upstream API rate-limit quotas and eliminate redundant failed requests in recurring pipelines:

1. **Failure Persistence:** Serialize `failed_tickers` (symbol, error message, timestamp, and query range) to persistent storage (JSON, CSV, or database table) after each batch run.
2. **Quarantine Classification:**
   * **Hard Quarantine (`no timezone found`):** Exclude symbol from automated daily ingestion schedules unless manually re-mapped (e.g., ticker rename or suffix correction).
   * **Soft Quarantine (`no price data found`):** Exclude symbol from historical backfills prior to its verified listing date, or flag for delisting verification if failure occurs on current trading dates.
3. **Pre-Ingestion Filtering:** Subtract quarantined symbols from the target universe prior to batch chunking (`yf.download()`).
