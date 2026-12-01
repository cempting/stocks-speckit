"""Offline active-view cache benchmark for feature 019."""

from datetime import date
from tempfile import TemporaryDirectory
from time import perf_counter
from typing import Any

import pandas as pd

from market_leadership.infrastructure.market_data_cache import CachedMarketDataProvider
from market_leadership.infrastructure.yfinance_provider import YFinanceProvider


def main() -> None:
    remote_calls: list[tuple[str, ...]] = []

    def download(**kwargs: Any) -> pd.DataFrame:
        symbols = tuple(kwargs["tickers"])
        remote_calls.append(symbols)
        columns = pd.MultiIndex.from_product([symbols, ["Close", "Volume"]])
        values = [value for symbol in symbols for value in (float(len(symbol) + 100), 1000.0)]
        return pd.DataFrame([values], index=pd.to_datetime(["2026-10-23"]), columns=columns)

    view_a = ("AAPL", "MSFT", "NVDA", "SPY", "XLF")
    view_b = ("AAPL", "SPY", "XLF")
    start, end = date(2026, 10, 1), date(2026, 10, 23)

    with TemporaryDirectory(prefix="feature-019-benchmark-") as directory:
        provider = CachedMarketDataProvider(YFinanceProvider(downloader=download), directory)
        total_start = perf_counter()
        for label, symbols in (
            ("A", view_a),
            ("A rerun", view_a),
            ("B", view_b),
            ("A return", view_a),
        ):
            before = len(remote_calls)
            operation_start = perf_counter()
            result = provider.fetch_daily_history(symbols, start=start, end=end)
            elapsed = perf_counter() - operation_start
            assert set(result) == set(symbols)
            assert all(not frame.empty for frame in result.values())
            print(f"{label}: remote={len(remote_calls) - before}, elapsed={elapsed:.6f}s")
        print(
            f"total: requests=4, remote={len(remote_calls)}, "
            f"cache_served={4 - len(remote_calls)}, elapsed={perf_counter() - total_start:.6f}s"
        )
        print(f"remote symbols: {remote_calls}")


if __name__ == "__main__":
    main()
