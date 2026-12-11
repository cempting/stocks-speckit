from concurrent.futures import ThreadPoolExecutor
from datetime import date
from importlib import import_module
from multiprocessing import get_context
from pathlib import Path
from threading import Event, Lock

import pandas as pd

from market_leadership.infrastructure.yfinance_provider import YFinanceProvider


def _write_provider_cache(directory: str, value: str) -> None:
    yf = import_module("yfinance")
    yf_cache = import_module("yfinance.cache")
    yf.set_tz_cache_location(directory)
    cookie_cache = yf_cache.get_cookie_cache()
    if cookie_cache is None:
        raise AssertionError("provider cookie cache is unavailable")
    cookie_cache.store("synthetic", value)
    stored = cookie_cache.lookup("synthetic")
    if stored is None or stored["cookie"] != value:
        raise AssertionError("isolated provider cache did not retain its synthetic value")


def test_spawned_provider_processes_can_use_isolated_cookie_caches(tmp_path: Path) -> None:
    context = get_context("spawn")
    workers = [
        context.Process(target=_write_provider_cache, args=(str(tmp_path / name), name))
        for name in ("first", "second")
    ]
    try:
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join(timeout=10)
        assert all(not worker.is_alive() and worker.exitcode == 0 for worker in workers)
        assert (tmp_path / "first" / "cookies.db").is_file()
        assert (tmp_path / "second" / "cookies.db").is_file()
    finally:
        for worker in workers:
            if worker.pid is not None and worker.is_alive():
                worker.terminate()
                worker.join(timeout=5)
                if worker.is_alive():
                    worker.kill()
                    worker.join(timeout=5)
            if worker.pid is not None:
                assert not worker.is_alive(), "provider cache test worker did not stop"
                worker.close()


def test_history_downloads_remain_serialized_across_provider_instances() -> None:
    first_entered = Event()
    release_first = Event()
    second_attempted = Event()
    second_entered = Event()
    lock = Lock()
    active = 0
    maximum_active = 0
    calls: list[str] = []

    def download(*, tickers: list[str], **_kwargs: object) -> pd.DataFrame:
        nonlocal active, maximum_active
        symbol = tickers[0]
        with lock:
            active += 1
            maximum_active = max(maximum_active, active)
            calls.append(symbol)
        try:
            if symbol == "FIRST":
                first_entered.set()
                assert release_first.wait(5), "first download was not released"
            else:
                second_entered.set()
            return pd.DataFrame(
                {"Close": [100.0], "Volume": [1000]},
                index=pd.DatetimeIndex(["2026-10-23"]),
            )
        finally:
            with lock:
                active -= 1

    first = YFinanceProvider(downloader=download, retry_limit=0)
    second = YFinanceProvider(downloader=download, retry_limit=0)

    def acquire(provider: YFinanceProvider, symbol: str) -> dict[str, pd.DataFrame]:
        if symbol == "SECOND":
            second_attempted.set()
        return provider.fetch_daily_history(
            (symbol,), start=date(2026, 10, 1), end=date(2026, 10, 23)
        )

    with ThreadPoolExecutor(max_workers=2) as executor:
        first_result = executor.submit(acquire, first, "FIRST")
        try:
            assert first_entered.wait(2)
            second_result = executor.submit(acquire, second, "SECOND")
            assert second_attempted.wait(2)
            assert not second_entered.wait(0.2)
        finally:
            release_first.set()
        assert first_result.result(timeout=5)["FIRST"]["close"].tolist() == [100.0]
        assert second_result.result(timeout=5)["SECOND"]["close"].tolist() == [100.0]

    assert calls == ["FIRST", "SECOND"]
    assert maximum_active == 1
