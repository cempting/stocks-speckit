"""Reproducible offline Discovery stock/ETF workflow measurement."""

# pyright: reportPrivateUsage=false

from collections import Counter
from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path
from time import perf_counter
from typing import Any, NoReturn

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

import market_leadership.application.discover_sectors as discovery
import market_leadership.bootstrap as bootstrap
import market_leadership.ui.cache as ui_cache
from market_leadership.application.request_market_data import RequestedDailyHistoryProvider
from market_leadership.infrastructure.market_data_cache import CachedMarketDataProvider, _CacheMiss
from market_leadership.infrastructure.yfinance_provider import YFinanceProvider
from tests.fixtures.catalogs.ui import configure_ui, detail_release, edit_csv

APP = Path(__file__).parents[2] / "src/market_leadership/ui/workflows/discovery_page.py"
PREFIX = "market_leadership.progressive_discovery."
AS_OF = date(2026, 10, 23)


def test_offline_active_view_workflow_baseline(
    monkeypatch: pytest.MonkeyPatch, catalog_release: Path
) -> None:
    manifest = detail_release(catalog_release)

    def four_stocks(rows: list[dict[str, str]]) -> None:
        for row in rows:
            row["IndustryId"] = "test-cloud"
        rows.append(
            dict(
                rows[0],
                RowId="benchmark-row-d",
                MembershipId="benchmark-membership-d",
                InstrumentId="instrument-ddd",
                ListingId="benchmark-listing-d",
                Ticker="DDD",
                ProviderSymbol="DDD",
                Name="Delta",
            )
        )

    def hierarchy(rows: list[dict[str, str]]) -> None:
        for row in rows:
            if row["NodeId"] == "test-empty":
                row["SectorId"] = "test-financials"

    edit_csv(manifest, "stocks", four_stocks)
    edit_csv(manifest, "hierarchy", hierarchy)
    original_builder = bootstrap.build_request_provider
    configure_ui(monkeypatch, manifest)
    monkeypatch.setattr(bootstrap, "build_request_provider", original_builder)

    counts: Counter[str] = Counter()
    requests: list[tuple[tuple[str, ...], str, str]] = []

    def download(**kwargs: Any) -> pd.DataFrame:
        counts["downloader"] += 1
        symbols = tuple(kwargs["tickers"])
        requests.append((symbols, kwargs["start"], kwargs["end"]))
        index = pd.date_range(kwargs["start"], pd.Timestamp(kwargs["end"]) - timedelta(days=1))
        columns = pd.MultiIndex.from_product(
            [symbols, ["Open", "High", "Low", "Close", "Volume", "Stock Splits"]]
        )
        values = [value for _ in symbols for value in (100, 102, 99, 101, 1000, 0)]
        return pd.DataFrame([values] * len(index), index=index, columns=columns)

    def adapter(provider_id: str, retry_limit: int) -> YFinanceProvider:
        assert provider_id == "yfinance"
        return YFinanceProvider(downloader=download, retry_limit=retry_limit)

    monkeypatch.setattr(bootstrap, "_build_provider_adapter", adapter)

    original_provider_fetch = YFinanceProvider.fetch_daily_history
    original_request_fetch = RequestedDailyHistoryProvider.fetch_daily_history
    original_cache_fetch = CachedMarketDataProvider.fetch_daily_history
    original_cache_load = CachedMarketDataProvider._load

    def provider_fetch(
        self: YFinanceProvider, *args: Any, **kwargs: Any
    ) -> dict[str, pd.DataFrame]:
        counts["provider"] += 1
        return original_provider_fetch(self, *args, **kwargs)

    def request_fetch(
        self: RequestedDailyHistoryProvider, *args: Any, **kwargs: Any
    ) -> dict[str, pd.DataFrame]:
        counts["request_adapter"] += 1
        return original_request_fetch(self, *args, **kwargs)

    def cache_fetch(
        self: CachedMarketDataProvider, *args: Any, **kwargs: Any
    ) -> dict[str, pd.DataFrame]:
        counts["disk_cache_calls"] += 1
        return original_cache_fetch(self, *args, **kwargs)

    def cache_load(*args: Any, **kwargs: Any) -> dict[str, pd.DataFrame]:
        try:
            result = original_cache_load(*args, **kwargs)
        except _CacheMiss:
            counts["disk_cache_misses"] += 1
            raise
        counts["disk_cache_hits"] += 1
        return result

    monkeypatch.setattr(YFinanceProvider, "fetch_daily_history", provider_fetch)
    monkeypatch.setattr(RequestedDailyHistoryProvider, "fetch_daily_history", request_fetch)
    monkeypatch.setattr(CachedMarketDataProvider, "fetch_daily_history", cache_fetch)
    monkeypatch.setattr(CachedMarketDataProvider, "_load", staticmethod(cache_load))

    original_member = ui_cache._cached_member_series

    class MemberCache:
        def __call__(self, *args: Any, **kwargs: Any) -> Any:
            if kwargs.get("_seed") is not None:
                counts["member_cache_seeds"] += 1
                return original_member(*args, **kwargs)
            counts["member_cache_lookups"] += 1
            try:
                result = original_member(*args, **kwargs)
            except ui_cache._HistoryCacheMiss:
                counts["member_cache_misses"] += 1
                raise
            counts["member_cache_hits"] += 1
            return result

        def clear(self, *args: Any, **kwargs: Any) -> Any:
            return original_member.clear(*args, **kwargs)

    monkeypatch.setattr(ui_cache, "_cached_member_series", MemberCache())
    original_member_request = ui_cache._request_member_history

    def member_request(*args: Any, **kwargs: Any) -> Any:
        counts["member_batch_requests"] += 1
        return original_member_request(*args, **kwargs)

    monkeypatch.setattr(ui_cache, "_request_member_history", member_request)

    original_snapshot = ui_cache.load_catalog_snapshot
    original_calculation = discovery.discover_sectors_from_history

    def snapshot(*args: Any, **kwargs: Any) -> Any:
        counts["workflow_renders"] += 1
        return original_snapshot(*args, **kwargs)

    def calculation(*args: Any, **kwargs: Any) -> Any:
        counts["discovery_calculation_misses"] += 1
        return original_calculation(*args, **kwargs)

    monkeypatch.setattr(ui_cache, "load_catalog_snapshot", snapshot)
    monkeypatch.setattr(discovery, "discover_sectors_from_history", calculation)

    import market_leadership.application.load_stock_history as stock_history

    original_verified = stock_history.load_verified_listing_history

    def verified(*args: Any, **kwargs: Any) -> Any:
        counts["verified_window_loads"] += 1
        return original_verified(*args, **kwargs)

    monkeypatch.setattr(stock_history, "load_verified_listing_history", verified)

    def no_financial_score(*args: Any, **kwargs: Any) -> NoReturn:
        raise RuntimeError("Offline benchmark excludes financial evidence")

    monkeypatch.setattr(
        "market_leadership.application.score_industry.score_contained_list", no_financial_score
    )
    app = AppTest.from_file(APP)
    app.session_state[PREFIX + "as_of"] = AS_OF

    class ListingCache(dict[Any, Any]):
        def get(self, key: Any, default: Any = None) -> Any:
            counts["listing_cache_lookups"] += 1
            counts["listing_cache_hits" if key in self else "listing_cache_misses"] += 1
            return super().get(key, default)

        def __setitem__(self, key: Any, value: Any) -> None:
            counts["listing_cache_writes"] += 1
            return super().__setitem__(key, value)

    app.session_state[PREFIX + "verified_listing_history"] = ListingCache()

    def step(label: str, action: Callable[[], AppTest]) -> Counter[str]:
        before = counts.copy()
        start = perf_counter()
        action()
        elapsed = perf_counter() - start
        assert not app.exception, list(app.exception)
        delta = counts - before
        print(f"{label}: elapsed={elapsed:.6f}s counts={dict(sorted(delta.items()))}")
        return delta

    step("ETF sectors", lambda: app.run(timeout=30))
    step(
        "ETF industry",
        lambda: app.button(PREFIX + "sector_tape_select_test-technology").click().run(timeout=30),
    )
    step(
        "A stock list",
        lambda: app.button(PREFIX + "industry_tape_select_test-cloud").click().run(timeout=30),
    )
    for symbol in ("aaa", "bbb", "ccc", "ddd"):
        assert app.button(PREFIX + f"stock_tape_select_instrument-{symbol}")
    assert step("A unchanged", lambda: app.run(timeout=30))["downloader"] == 0
    step(
        "B stock detail",
        lambda: app.button(PREFIX + "stock_tape_select_instrument-aaa").click().run(timeout=30),
    )
    assert app.get("vega_lite_chart") or app.get("arrow_vega_lite_chart")
    step(
        "A return",
        lambda: app.button("market_leadership.stock_detail.back").click().run(timeout=30),
    )
    assert app.button(PREFIX + "stock_tape_select_instrument-aaa")
    print(f"total counts={dict(sorted(counts.items()))}")
    print(f"downloader requests={requests!r}")
    assert {symbol for symbols, _, _ in requests for symbol in symbols} == {
        "AAA",
        "BBB",
        "CCC",
        "DDD",
        "TEST_ETF",
    }
