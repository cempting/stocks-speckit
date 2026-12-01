from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from email.utils import format_datetime
from threading import Barrier, Event, Lock
from types import SimpleNamespace

import pandas as pd
import pytest
from yfinance.exceptions import YFRateLimitError

from market_leadership.infrastructure import yfinance_provider as yfinance_adapter
from market_leadership.infrastructure.massive_provider import MassiveProvider
from market_leadership.infrastructure.provider_errors import ProviderRequestError
from market_leadership.infrastructure.yfinance_provider import YFinanceProvider
from tests.fixtures.progressive_loading import ControlledClock, FixtureRateLimitError


def test_yfinance_overlapping_downloads_are_isolated_and_bounded(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    start_together = Barrier(2)
    state_lock = Lock()
    second_attempt = Event()
    active = 0
    max_active = 0
    thread_settings: list[object] = []

    class ObservedLock:
        def __init__(self) -> None:
            self.lock = Lock()
            self.attempts = 0

        def __enter__(self) -> None:
            with state_lock:
                self.attempts += 1
                if self.attempts == 2:
                    second_attempt.set()
            self.lock.acquire()

        def __exit__(self, *_args: object) -> None:
            self.lock.release()

    monkeypatch.setattr(yfinance_adapter, "_download_lock", ObservedLock())

    def downloader(**kwargs: object) -> pd.DataFrame:
        nonlocal active, max_active
        with state_lock:
            active += 1
            max_active = max(active, max_active)
            thread_settings.append(kwargs["threads"])
        assert second_attempt.wait(timeout=5)
        tickers = kwargs["tickers"]
        assert isinstance(tickers, list) and len(tickers) == 1
        symbol = tickers[0]
        frame = pd.DataFrame(
            {"Close": [100.0 if symbol == "AAPL" else 200.0], "Volume": [1000.0]},
            index=pd.to_datetime(["2026-10-23"]),
        )
        with state_lock:
            active -= 1
        return frame

    def fetch(symbol: str) -> float:
        start_together.wait(timeout=5)
        result = YFinanceProvider(downloader=downloader).fetch_daily_history(
            (symbol,), start=date(2026, 10, 1), end=date(2026, 10, 23)
        )
        return float(result[symbol].iloc[0]["close"])

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(fetch, ("AAPL", "SPY")))

    assert results == [100.0, 200.0]
    assert max_active == 1
    assert thread_settings == [False, False]


def test_yfinance_provider_normalizes_adjusted_batch_download() -> None:
    columns = pd.MultiIndex.from_product(
        [["SPY", "XLB"], ["Close", "Volume"]], names=["Ticker", "Price"]
    )
    downloaded = pd.DataFrame(
        [[100.0, 1_000.0, 50.0, 500.0], [101.0, 1_100.0, 51.0, 550.0]],
        index=pd.to_datetime(["2026-10-22", "2026-10-23"]),
        columns=columns,
    )
    calls: list[dict[str, object]] = []

    def downloader(**kwargs: object) -> pd.DataFrame:
        calls.append(kwargs)
        return downloaded

    result = YFinanceProvider(downloader=downloader).fetch_daily_history(
        ("SPY", "XLB"),
        start=date(2026, 10, 1),
        end=date(2026, 10, 23),
    )

    assert calls[0]["auto_adjust"] is True
    assert calls[0]["interval"] == "1d"
    assert calls[0]["start"] == "2026-10-01"
    assert calls[0]["end"] == "2026-10-24"
    assert YFinanceProvider(downloader=lambda **kwargs: downloaded).provider_id == "yfinance"
    assert list(result["SPY"].columns) == ["close", "volume"]
    assert result["XLB"].iloc[-1].to_dict() == {"close": 51.0, "volume": 550.0}


def test_yfinance_batch_ignores_dates_with_no_observation_for_a_symbol() -> None:
    columns = pd.MultiIndex.from_product(
        [["SPY", "XLB"], ["Close", "Volume"]], names=["Ticker", "Price"]
    )
    downloaded = pd.DataFrame(
        [
            [100.0, 1_000.0, 50.0, 500.0],
            [None, None, 51.0, 550.0],
        ],
        index=pd.to_datetime(["2026-10-22", "2026-10-23"]),
        columns=columns,
    )
    provider = YFinanceProvider(downloader=lambda **kwargs: downloaded)

    result = provider.fetch_daily_history(
        ("SPY", "XLB"),
        start=date(2026, 10, 22),
        end=date(2026, 10, 23),
    )

    assert result["SPY"].index.strftime("%Y-%m-%d").tolist() == ["2026-10-22"]
    assert result["SPY"]["close"].tolist() == [100.0]
    assert result["XLB"]["close"].tolist() == [50.0, 51.0]


def test_yfinance_omits_incomplete_vendor_bar_with_volume_but_no_close() -> None:
    downloaded = pd.DataFrame(
        {"Close": [100.0, None], "Volume": [1_000.0, 1_100.0]},
        index=pd.to_datetime(["2026-10-26", "2026-10-27"]),
    )
    result = YFinanceProvider(downloader=lambda **kwargs: downloaded).fetch_daily_history(
        ("SPY",),
        start=date(2026, 10, 26),
        end=date(2026, 10, 27),
    )

    assert result["SPY"].index.strftime("%Y-%m-%d").tolist() == ["2026-10-26"]
    assert result["SPY"]["close"].tolist() == [100.0]
    assert result["SPY"].attrs["available_on"] == "2026-10-26"


def test_yfinance_rejects_incomplete_interior_bar() -> None:
    downloaded = pd.DataFrame(
        {"Close": [100.0, None, 102.0], "Volume": [1_000.0, 1_100.0, 1_200.0]},
        index=pd.to_datetime(["2026-10-23", "2026-10-26", "2026-10-27"]),
    )

    with pytest.raises(ValueError, match="Daily history for SPY contains invalid close"):
        YFinanceProvider(downloader=lambda **kwargs: downloaded).fetch_daily_history(
            ("SPY",),
            start=date(2026, 10, 23),
            end=date(2026, 10, 27),
        )


def test_yfinance_rejects_nonpositive_close_when_volume_is_present() -> None:
    downloaded = pd.DataFrame(
        {"Close": [0.0], "Volume": [1_000.0]},
        index=pd.to_datetime(["2026-10-22"]),
    )
    provider = YFinanceProvider(downloader=lambda **kwargs: downloaded)

    with pytest.raises(ValueError, match="Daily history for SPY contains invalid close"):
        provider.fetch_daily_history(
            ("SPY",),
            start=date(2026, 10, 22),
            end=date(2026, 10, 22),
        )


def test_massive_provider_normalizes_adjusted_aggregate_models() -> None:
    class Client:
        def list_aggs(self, **kwargs: object) -> list[SimpleNamespace]:
            assert kwargs["adjusted"] is True
            assert kwargs["timespan"] == "day"
            return [
                SimpleNamespace(close=100.0, volume=1_000.0, timestamp=1792728000000),
                SimpleNamespace(close=101.0, volume=1_100.0, timestamp=1792814400000),
            ]

    result = MassiveProvider(client=Client()).fetch_daily_history(
        ("SPY",),
        start=date(2026, 10, 1),
        end=date(2026, 10, 24),
    )

    assert list(result["SPY"].columns) == ["close", "volume"]
    assert result["SPY"].iloc[-1].to_dict() == {"close": 101.0, "volume": 1_100.0}
    assert result["SPY"].index.is_monotonic_increasing


@pytest.mark.parametrize(("size", "expected"), [(1, [1]), (5, [5]), (6, [5, 1])])
def test_yfinance_history_batches_are_bounded_and_timeout_is_explicit(
    size: int, expected: list[int]
) -> None:
    calls: list[dict[str, object]] = []

    def downloader(**kwargs: object) -> pd.DataFrame:
        calls.append(kwargs)
        tickers = kwargs["tickers"]
        assert isinstance(tickers, list)
        columns = pd.MultiIndex.from_product([tickers, ["Close", "Volume"]])
        return pd.DataFrame(
            [[value for _ in tickers for value in (100.0, 1000.0)]],
            columns=columns,
            index=pd.to_datetime(["2026-10-23"]),
        )

    symbols = tuple(f"STOCK{number}" for number in range(size))
    result = YFinanceProvider(downloader=downloader).fetch_daily_history(
        symbols, start=date(2026, 10, 23), end=date(2026, 10, 23)
    )
    assert set(result) == set(symbols)
    sizes: list[int] = []
    for call in calls:
        tickers = call["tickers"]
        assert isinstance(tickers, list)
        sizes.append(len(tickers))
    assert sizes == expected
    assert all(call["timeout"] == 10 for call in calls)
    assert all(call["threads"] is False for call in calls)


def test_yfinance_history_normalizes_and_deduplicates_before_batching() -> None:
    seen: list[object] = []

    def downloader(**kwargs: object) -> pd.DataFrame:
        seen.append(kwargs["tickers"])
        columns = pd.MultiIndex.from_product([["AAA", "BBB"], ["Close", "Volume"]])
        return pd.DataFrame(
            [[1.0, 2.0, 3.0, 4.0]], columns=columns, index=pd.to_datetime(["2026-10-23"])
        )

    result = YFinanceProvider(downloader=downloader).fetch_daily_history(
        (" bbb ", "AAA", "BBB"), start=date(2026, 10, 23), end=date(2026, 10, 23)
    )
    assert seen == [["AAA", "BBB"]]
    assert set(result) == {"AAA", "BBB"}


@pytest.mark.parametrize("limit", [-1, 3])
def test_yfinance_rejects_retry_limit_outside_zero_to_two(limit: int) -> None:
    with pytest.raises(ValueError, match="retry_limit"):
        YFinanceProvider(retry_limit=limit)


@pytest.mark.parametrize(("limit", "expected_delays"), [(0, []), (1, [0.5]), (2, [0.5, 1.0])])
def test_yfinance_retry_delays_are_bounded(limit: int, expected_delays: list[float]) -> None:
    clock = ControlledClock()
    attempts: list[int] = []

    def downloader(**_kwargs: object) -> pd.DataFrame:
        attempts.append(1)
        raise ConnectionError("controlled failure")

    provider = YFinanceProvider(downloader=downloader, retry_limit=limit, sleeper=clock.sleep)
    with pytest.raises(ProviderRequestError):
        provider.fetch_daily_history(
            ("AAA",), start=date(2026, 10, 23), end=date(2026, 10, 23)
        )
    assert len(attempts) == limit + 1
    assert clock.sleeps == expected_delays


@pytest.mark.parametrize(
    ("retry_after", "expected"),
    [(0, [0.5]), (0.1, [0.5]), (1.25, [1.25]), (3, [3.0]), (10, [10.0]), (11, [])],
)
def test_yfinance_honors_bounded_retry_after(retry_after: float, expected: list[float]) -> None:
    clock = ControlledClock()
    attempts: list[int] = []

    def downloader(**_kwargs: object) -> pd.DataFrame:
        attempts.append(1)
        raise FixtureRateLimitError(retry_after)

    provider = YFinanceProvider(downloader=downloader, retry_limit=1, sleeper=clock.sleep)
    with pytest.raises(ProviderRequestError):
        provider.fetch_daily_history(
            ("AAA",), start=date(2026, 10, 23), end=date(2026, 10, 23)
        )
    assert clock.sleeps == expected
    assert len(attempts) == 1 + len(expected)


@pytest.mark.parametrize(
    ("seconds", "expected_delays"),
    [(-1, [0.5]), (3, [3.0]), (10, [10.0]), (11, [])],
)
def test_yfinance_honors_retry_after_http_date(
    seconds: int, expected_delays: list[float]
) -> None:
    clock = ControlledClock()
    now = datetime(2026, 10, 23, 12, 0, tzinfo=UTC)
    attempts: list[int] = []

    class HttpFailure(Exception):
        status_code = 429
        headers = {"Retry-After": format_datetime(now + timedelta(seconds=seconds), usegmt=True)}

    def downloader(**_kwargs: object) -> pd.DataFrame:
        attempts.append(1)
        raise HttpFailure("controlled rate limit")

    provider = YFinanceProvider(
        downloader=downloader, retry_limit=1, sleeper=clock.sleep, utcnow=lambda: now
    )
    with pytest.raises(ProviderRequestError):
        provider.fetch_daily_history(
            ("AAA",), start=date(2026, 10, 23), end=date(2026, 10, 23)
        )
    assert clock.sleeps == expected_delays
    assert len(attempts) == 1 + len(expected_delays)


@pytest.mark.parametrize(
    ("header", "expected_delays"),
    [(None, [0.5, 1.0]), ("", []), ("invalid", []), ("-1", []), ("NaN", []), ("inf", [])],
)
def test_yfinance_retry_after_absent_or_unreadable(
    header: str | None, expected_delays: list[float]
) -> None:
    clock = ControlledClock()
    attempts: list[int] = []

    class HttpFailure(Exception):
        status_code = 429
        headers = {} if header is None else {"Retry-After": header}

    def downloader(**_kwargs: object) -> pd.DataFrame:
        attempts.append(1)
        raise HttpFailure("controlled rate limit")

    provider = YFinanceProvider(downloader=downloader, retry_limit=2, sleeper=clock.sleep)
    with pytest.raises(ProviderRequestError):
        provider.fetch_daily_history(
            ("AAA",), start=date(2026, 10, 23), end=date(2026, 10, 23)
        )
    assert clock.sleeps == expected_delays
    assert len(attempts) == 1 + len(expected_delays)


def test_yfinance_retry_after_allows_two_ten_second_waits() -> None:
    clock = ControlledClock()
    attempts: list[int] = []

    def downloader(**_kwargs: object) -> pd.DataFrame:
        attempts.append(1)
        raise FixtureRateLimitError(10)

    provider = YFinanceProvider(downloader=downloader, retry_limit=2, sleeper=clock.sleep)
    with pytest.raises(ProviderRequestError):
        provider.fetch_daily_history(
            ("AAA",), start=date(2026, 10, 23), end=date(2026, 10, 23)
        )
    assert len(attempts) == 3
    assert clock.sleeps == [10.0, 10.0]


@pytest.mark.parametrize(
    ("location", "header_name", "retry_after", "expected_delays"),
    [
        ("exception", "retry-after", "3", [3.0]),
        ("exception", "RETRY-AFTER", "11", []),
        ("response", "retry-after", "3", [3.0]),
        ("response", "RETRY-AFTER", "11", []),
        ("response", "Retry-After", "invalid", []),
    ],
)
def test_yfinance_retry_after_uses_public_header_mappings(
    location: str, header_name: str, retry_after: str, expected_delays: list[float]
) -> None:
    clock = ControlledClock()
    attempts: list[int] = []
    headers = {header_name: retry_after}

    class HttpFailure(Exception):
        def __init__(self) -> None:
            super().__init__("controlled rate limit")
            if location == "exception":
                self.status_code = 429
                self.headers = headers
            else:
                self.response = SimpleNamespace(status_code=429, headers=headers)

    def downloader(**_kwargs: object) -> pd.DataFrame:
        attempts.append(1)
        raise HttpFailure()

    provider = YFinanceProvider(downloader=downloader, retry_limit=1, sleeper=clock.sleep)
    with pytest.raises(ProviderRequestError) as error:
        provider.fetch_daily_history(
            ("AAA",), start=date(2026, 10, 23), end=date(2026, 10, 23)
        )
    assert error.value.status_code == 429
    assert len(attempts) == 1 + len(expected_delays)
    assert clock.sleeps == expected_delays


@pytest.mark.parametrize(
    ("status", "exception_value", "response_value", "expected_wait"),
    [
        (429, "3", None, 3.0),
        (429, None, "3", 3.0),
        (429, "3", "date", 3.0),
        (429, "date", "3", 3.0),
        (429, "3", "4", None),
        (429, "invalid", "3", None),
        (429, "3", "invalid", None),
        (503, "3", None, 3.0),
        (503, None, "3", 3.0),
        (503, "3", "4", None),
        (503, "invalid", "3", None),
        (503, "3", "invalid", None),
    ],
)
def test_yfinance_combined_retry_after_metadata_and_deliberate_retry(
    status: int,
    exception_value: str | None,
    response_value: str | None,
    expected_wait: float | None,
) -> None:
    clock = ControlledClock()
    now = datetime(2026, 10, 23, 12, 0, tzinfo=UTC)
    date_value = format_datetime(now + timedelta(seconds=3), usegmt=True)
    attempts: list[float] = []

    def headers(value: str | None) -> dict[str, str]:
        if value is None:
            return {}
        return {"Retry-After": date_value if value == "date" else value}

    class HttpFailure(Exception):
        status_code = status

        def __init__(self) -> None:
            super().__init__("controlled HTTP failure")
            self.headers = headers(exception_value)
            self.response = SimpleNamespace(status_code=status, headers=headers(response_value))

    def downloader(**_kwargs: object) -> pd.DataFrame:
        attempts.append(clock.monotonic())
        if len(attempts) == 1:
            raise HttpFailure()
        return pd.DataFrame(
            {"Close": [100.0], "Volume": [1000.0]},
            index=pd.to_datetime(["2026-10-23"]),
        )

    provider = YFinanceProvider(
        downloader=downloader, retry_limit=1, sleeper=clock.sleep, utcnow=lambda: now
    )
    request = {"start": date(2026, 10, 23), "end": date(2026, 10, 23)}
    if expected_wait is None:
        with pytest.raises(ProviderRequestError) as error:
            provider.fetch_daily_history(("AAA",), **request)
        assert error.value.retryable
        assert error.value.status_code == status
        assert attempts == [0.0]
        assert clock.sleeps == []
        provider.fetch_daily_history(("AAA",), **request, intent="retry")
        assert attempts == [0.0, 0.0]
    else:
        provider.fetch_daily_history(("AAA",), **request)
        assert clock.sleeps == [expected_wait]
        assert attempts == [0.0, expected_wait]


@pytest.mark.parametrize("status", [429, 503])
@pytest.mark.parametrize(("exception_value", "response_value"), [("3", "4"), ("3", "invalid")])
def test_yfinance_conflicting_or_unreadable_metadata_never_retries_immediately(
    status: int, exception_value: str, response_value: str
) -> None:
    attempts: list[int] = []

    class HttpFailure(Exception):
        status_code = status
        headers = {"Retry-After": exception_value}
        response = SimpleNamespace(status_code=status, headers={"Retry-After": response_value})

    def downloader(**_kwargs: object) -> pd.DataFrame:
        attempts.append(1)
        raise HttpFailure("controlled HTTP failure")

    provider = YFinanceProvider(downloader=downloader, retry_limit=1)
    with pytest.raises(ProviderRequestError) as error:
        provider.fetch_daily_history(
            ("AAA",), start=date(2026, 10, 23), end=date(2026, 10, 23)
        )
    assert error.value.retryable
    assert attempts == [1]


@pytest.mark.parametrize("status", [429, 503])
@pytest.mark.parametrize("empty_mapping", ["exception", "response"])
def test_yfinance_empty_exception_headers_and_inaccessible_response_headers(
    status: int, empty_mapping: str
) -> None:
    clock = ControlledClock()
    attempts: list[float] = []

    class Response:
        status_code = status

        @property
        def headers(self) -> dict[str, str]:
            if empty_mapping == "exception":
                raise RuntimeError("controlled inaccessible response headers")
            return {}

    class HttpFailure(Exception):
        status_code = status
        response = Response()

        @property
        def headers(self) -> dict[str, str]:
            if empty_mapping == "response":
                raise RuntimeError("controlled inaccessible exception headers")
            return {}

    def downloader(**_kwargs: object) -> pd.DataFrame:
        attempts.append(clock.monotonic())
        if len(attempts) == 1:
            raise HttpFailure("controlled HTTP failure")
        return pd.DataFrame(
            {"Close": [100.0], "Volume": [1000.0]},
            index=pd.to_datetime(["2026-10-23"]),
        )

    provider = YFinanceProvider(downloader=downloader, retry_limit=1, sleeper=clock.sleep)
    request = {"start": date(2026, 10, 23), "end": date(2026, 10, 23)}
    with pytest.raises(ProviderRequestError) as error:
        provider.fetch_daily_history(("AAA",), **request)
    assert error.value.retryable
    assert error.value.status_code == status
    assert attempts == [0.0]
    assert clock.sleeps == []
    provider.fetch_daily_history(("AAA",), **request, intent="retry")
    assert attempts == [0.0, 0.0]


@pytest.mark.parametrize("empty_mapping", ["exception", "response"])
def test_yfinance_503_partial_unavailable_headers_never_retries_immediately(
    empty_mapping: str,
) -> None:
    attempts: list[int] = []

    class Response:
        status_code = 503

        @property
        def headers(self) -> dict[str, str]:
            if empty_mapping == "exception":
                raise RuntimeError("controlled inaccessible response headers")
            return {}

    class HttpFailure(Exception):
        status_code = 503
        response = Response()

        @property
        def headers(self) -> dict[str, str]:
            if empty_mapping == "response":
                raise RuntimeError("controlled inaccessible exception headers")
            return {}

    def downloader(**_kwargs: object) -> pd.DataFrame:
        attempts.append(1)
        if len(attempts) == 1:
            raise HttpFailure("controlled HTTP failure")
        return pd.DataFrame(
            {"Close": [100.0], "Volume": [1000.0]},
            index=pd.to_datetime(["2026-10-23"]),
        )

    with pytest.raises(ProviderRequestError) as error:
        YFinanceProvider(downloader=downloader, retry_limit=1).fetch_daily_history(
            ("AAA",), start=date(2026, 10, 23), end=date(2026, 10, 23)
        )
    assert error.value.retryable
    assert error.value.status_code == 503
    assert attempts == [1]


@pytest.mark.parametrize("visible_mapping", ["exception", "response"])
@pytest.mark.parametrize(
    ("status", "instruction", "retry_limit", "expected_delays"),
    [
        (429, "3", 2, []),
        (503, "0.1", 2, [0.5, 1.0]),
        (503, "3", 1, [3.0]),
        (503, "date", 1, [3.0]),
        (503, "10", 2, [10.0, 10.0]),
        (503, "11", 2, []),
        (503, "3", 0, []),
    ],
)
def test_yfinance_visible_retry_after_with_inaccessible_other_mapping(
    visible_mapping: str,
    status: int,
    instruction: str,
    retry_limit: int,
    expected_delays: list[float],
) -> None:
    clock = ControlledClock()
    now = datetime(2026, 10, 23, 12, 0, tzinfo=UTC)
    header = format_datetime(now + timedelta(seconds=3), usegmt=True)
    attempts: list[float] = []
    succeed = False

    class Response:
        status_code = status

        @property
        def headers(self) -> dict[str, str]:
            if visible_mapping == "exception":
                raise RuntimeError("controlled inaccessible response headers")
            return {"Retry-After": header if instruction == "date" else instruction}

    class HttpFailure(Exception):
        status_code = status
        response = Response()

        @property
        def headers(self) -> dict[str, str]:
            if visible_mapping == "response":
                raise RuntimeError("controlled inaccessible exception headers")
            return {"Retry-After": header if instruction == "date" else instruction}

    def downloader(**_kwargs: object) -> pd.DataFrame:
        attempts.append(clock.monotonic())
        if not succeed:
            raise HttpFailure("controlled HTTP failure")
        return pd.DataFrame(
            {"Close": [100.0], "Volume": [1000.0]},
            index=pd.to_datetime(["2026-10-23"]),
        )

    provider = YFinanceProvider(
        downloader=downloader, retry_limit=retry_limit, sleeper=clock.sleep, utcnow=lambda: now
    )
    request = {"start": date(2026, 10, 23), "end": date(2026, 10, 23)}
    with pytest.raises(ProviderRequestError) as error:
        provider.fetch_daily_history(("AAA",), **request)
    assert error.value.retryable
    assert error.value.status_code == status
    assert len(attempts) == 1 + len(expected_delays)
    assert clock.sleeps == expected_delays
    succeed = True
    provider.fetch_daily_history(("AAA",), **request, intent="retry")
    assert len(attempts) == 2 + len(expected_delays)
    assert clock.sleeps == expected_delays


@pytest.mark.parametrize("visible_mapping", ["exception", "response"])
def test_yfinance_rate_limit_with_visible_and_inaccessible_headers_never_retries_immediately(
    visible_mapping: str,
) -> None:
    attempts: list[int] = []

    class Response:
        status_code = 429

        @property
        def headers(self) -> dict[str, str]:
            if visible_mapping == "exception":
                raise RuntimeError("controlled inaccessible response headers")
            return {"Retry-After": "3"}

    class HttpFailure(Exception):
        status_code = 429
        response = Response()

        @property
        def headers(self) -> dict[str, str]:
            if visible_mapping == "response":
                raise RuntimeError("controlled inaccessible exception headers")
            return {"Retry-After": "3"}

    def downloader(**_kwargs: object) -> pd.DataFrame:
        attempts.append(1)
        if len(attempts) == 1:
            raise HttpFailure("controlled rate limit")
        return pd.DataFrame(
            {"Close": [100.0], "Volume": [1000.0]},
            index=pd.to_datetime(["2026-10-23"]),
        )

    with pytest.raises(ProviderRequestError) as error:
        YFinanceProvider(downloader=downloader, retry_limit=1).fetch_daily_history(
            ("AAA",), start=date(2026, 10, 23), end=date(2026, 10, 23)
        )
    assert error.value.retryable
    assert error.value.status_code == 429
    assert attempts == [1]


@pytest.mark.parametrize(("seconds", "expected_delays"), [(3, [3.0]), (11, [])])
def test_yfinance_response_retry_after_http_date(
    seconds: int, expected_delays: list[float]
) -> None:
    clock = ControlledClock()
    now = datetime(2026, 10, 23, 12, 0, tzinfo=UTC)
    attempts: list[int] = []

    class HttpFailure(Exception):
        response = SimpleNamespace(
            status_code=429,
            headers={"retry-after": format_datetime(now + timedelta(seconds=seconds), usegmt=True)},
        )

    def downloader(**_kwargs: object) -> pd.DataFrame:
        attempts.append(1)
        raise HttpFailure("controlled rate limit")

    provider = YFinanceProvider(
        downloader=downloader, retry_limit=1, sleeper=clock.sleep, utcnow=lambda: now
    )
    with pytest.raises(ProviderRequestError) as error:
        provider.fetch_daily_history(
            ("AAA",), start=date(2026, 10, 23), end=date(2026, 10, 23)
        )
    assert error.value.status_code == 429
    assert len(attempts) == 1 + len(expected_delays)
    assert clock.sleeps == expected_delays


@pytest.mark.parametrize("header_state", ["missing", "none", "inaccessible"])
def test_yfinance_rate_limit_with_unavailable_headers_stops_automatic_retry(
    header_state: str,
) -> None:
    clock = ControlledClock()
    attempts: list[int] = []

    class HttpFailure(Exception):
        status_code = 429

        @property
        def headers(self) -> None:
            if header_state == "inaccessible":
                raise RuntimeError("controlled inaccessible headers")
            if header_state == "missing":
                raise AttributeError("headers are unavailable")
            return None

    def downloader(**_kwargs: object) -> pd.DataFrame:
        attempts.append(1)
        raise HttpFailure("controlled rate limit")

    provider = YFinanceProvider(downloader=downloader, retry_limit=2, sleeper=clock.sleep)
    with pytest.raises(ProviderRequestError) as error:
        provider.fetch_daily_history(
            ("AAA",), start=date(2026, 10, 23), end=date(2026, 10, 23)
        )
    assert error.value.status_code == 429
    assert len(attempts) == 1
    assert clock.sleeps == []


@pytest.mark.parametrize(("status", "headers"), [(429, {}), (500, None)])
def test_yfinance_response_status_uses_default_when_allowed(
    status: int, headers: dict[str, str] | None
) -> None:
    clock = ControlledClock()
    attempts: list[int] = []

    class HttpFailure(Exception):
        response = SimpleNamespace(status_code=status, headers=headers)

    def downloader(**_kwargs: object) -> pd.DataFrame:
        attempts.append(1)
        raise HttpFailure("controlled HTTP failure")

    provider = YFinanceProvider(downloader=downloader, retry_limit=1, sleeper=clock.sleep)
    with pytest.raises(ProviderRequestError) as error:
        provider.fetch_daily_history(
            ("AAA",), start=date(2026, 10, 23), end=date(2026, 10, 23)
        )
    assert error.value.status_code == status
    assert len(attempts) == 2
    assert clock.sleeps == [0.5]


def test_yfinance_surfaced_rate_limit_without_headers_allows_deliberate_retry() -> None:
    clock = ControlledClock()
    calls: list[list[str]] = []

    def downloader(**kwargs: object) -> pd.DataFrame:
        tickers = kwargs["tickers"]
        assert isinstance(tickers, list)
        calls.append(tickers)
        raise YFRateLimitError()

    provider = YFinanceProvider(downloader=downloader, retry_limit=2, sleeper=clock.sleep)
    with pytest.raises(ProviderRequestError):
        provider.fetch_daily_history(
            ("AAA",), start=date(2026, 10, 23), end=date(2026, 10, 23)
        )
    with pytest.raises(ProviderRequestError):
        provider.fetch_daily_history(
            ("AAA",), start=date(2026, 10, 23), end=date(2026, 10, 23), intent="retry"
        )
    assert calls == [["AAA"], ["AAA"]]
    assert clock.sleeps == []


def test_yfinance_surfaces_public_rate_limit_as_retryable_without_automatic_retry() -> None:
    calls: list[int] = []

    def downloader(**_kwargs: object) -> pd.DataFrame:
        calls.append(1)
        raise YFRateLimitError()

    with pytest.raises(ProviderRequestError) as error:
        YFinanceProvider(downloader=downloader, retry_limit=2).fetch_daily_history(
            ("AAA",), start=date(2026, 10, 23), end=date(2026, 10, 23)
        )
    assert error.value.retryable
    assert calls == [1]


def test_yfinance_nonretryable_error_is_not_retried() -> None:
    clock = ControlledClock()
    attempts: list[int] = []

    def downloader(**_kwargs: object) -> pd.DataFrame:
        attempts.append(1)
        raise ValueError("invalid request")

    provider = YFinanceProvider(downloader=downloader, retry_limit=2, sleeper=clock.sleep)
    with pytest.raises(ProviderRequestError):
        provider.fetch_daily_history(
            ("AAA",), start=date(2026, 10, 23), end=date(2026, 10, 23)
        )
    assert len(attempts) == 1
    assert clock.sleeps == []


def test_yfinance_ambiguous_empty_symbol_preserves_neighbor_without_retry() -> None:
    calls: list[list[str]] = []

    def downloader(**kwargs: object) -> pd.DataFrame:
        tickers = kwargs["tickers"]
        assert isinstance(tickers, list)
        calls.append(tickers)
        columns = pd.MultiIndex.from_product([["AAA", "BBB"], ["Close", "Volume"]])
        return pd.DataFrame(
            [[100.0, 1000.0, None, None]],
            columns=columns,
            index=pd.to_datetime(["2026-10-23"]),
        )

    result = YFinanceProvider(downloader=downloader).fetch_daily_history(
        ("AAA", "BBB"), start=date(2026, 10, 23), end=date(2026, 10, 23)
    )

    assert calls == [["AAA", "BBB"]]
    assert result["AAA"]["close"].tolist() == [100.0]
    assert result["BBB"].empty


def test_yfinance_exhausted_batch_does_not_fan_out_to_individual_symbols() -> None:
    clock = ControlledClock()
    calls: list[list[str]] = []

    def downloader(**kwargs: object) -> pd.DataFrame:
        tickers = kwargs["tickers"]
        assert isinstance(tickers, list)
        calls.append(tickers)
        raise ConnectionError("controlled failure")

    provider = YFinanceProvider(downloader=downloader, retry_limit=2, sleeper=clock.sleep)
    with pytest.raises(ProviderRequestError):
        provider.fetch_daily_history(
            ("AAA", "BBB"), start=date(2026, 10, 23), end=date(2026, 10, 23)
        )

    assert calls == [["AAA", "BBB"]] * 3
    assert clock.sleeps == [0.5, 1.0]


def test_yfinance_does_not_delay_after_successful_retry() -> None:
    clock = ControlledClock()
    calls: list[int] = []

    def downloader(**_kwargs: object) -> pd.DataFrame:
        calls.append(1)
        if len(calls) == 1:
            raise TimeoutError("controlled timeout")
        return pd.DataFrame(
            {"Close": [100.0], "Volume": [1000.0]},
            index=pd.to_datetime(["2026-10-23"]),
        )

    provider = YFinanceProvider(downloader=downloader, retry_limit=2, sleeper=clock.sleep)
    result = provider.fetch_daily_history(
        ("AAA",), start=date(2026, 10, 23), end=date(2026, 10, 23)
    )

    assert result["AAA"]["close"].tolist() == [100.0]
    assert len(calls) == 2
    assert clock.sleeps == [0.5]


@pytest.mark.parametrize(("status", "expected_attempts"), [(404, 1), (429, 1), (500, 2)])
def test_yfinance_retries_only_classified_http_failures(
    status: int, expected_attempts: int
) -> None:
    clock = ControlledClock()
    attempts: list[int] = []

    class HttpFailure(Exception):
        status_code = status

    def downloader(**_kwargs: object) -> pd.DataFrame:
        attempts.append(1)
        raise HttpFailure("controlled HTTP failure")

    provider = YFinanceProvider(downloader=downloader, retry_limit=1, sleeper=clock.sleep)
    with pytest.raises(ProviderRequestError) as error:
        provider.fetch_daily_history(
            ("AAA",), start=date(2026, 10, 23), end=date(2026, 10, 23)
        )

    assert error.value.status_code == status
    assert len(attempts) == expected_attempts
    assert clock.sleeps == ([0.5] if expected_attempts == 2 else [])


def test_yfinance_explicit_single_symbol_retry_is_bounded() -> None:
    clock = ControlledClock()
    calls: list[list[str]] = []

    def downloader(**kwargs: object) -> pd.DataFrame:
        tickers = kwargs["tickers"]
        assert isinstance(tickers, list)
        calls.append(tickers)
        if len(calls) == 1:
            raise TimeoutError("controlled timeout")
        return pd.DataFrame(
            {"Close": [101.0], "Volume": [1000.0]},
            index=pd.to_datetime(["2026-10-23"]),
        )

    provider = YFinanceProvider(downloader=downloader, retry_limit=1, sleeper=clock.sleep)
    result = provider.fetch_daily_history(
        ("AAA",), start=date(2026, 10, 23), end=date(2026, 10, 23), force=True
    )

    assert result["AAA"]["close"].tolist() == [101.0]
    assert calls == [["AAA"], ["AAA"]]
    assert clock.sleeps == [0.5]


def test_yfinance_ordinary_refresh_keeps_selected_symbols_in_a_batch() -> None:
    calls: list[list[str]] = []

    def downloader(**kwargs: object) -> pd.DataFrame:
        tickers = kwargs["tickers"]
        assert isinstance(tickers, list)
        calls.append(tickers)
        columns = pd.MultiIndex.from_product([tickers, ["Close", "Volume"]])
        return pd.DataFrame(
            [[100.0, 1000.0, 101.0, 1100.0]],
            columns=columns,
            index=pd.to_datetime(["2026-10-23"]),
        )

    result = YFinanceProvider(downloader=downloader).fetch_daily_history(
        ("AAA", "BBB"), start=date(2026, 10, 23), end=date(2026, 10, 23), force=True
    )

    assert calls == [["AAA", "BBB"]]
    assert set(result) == {"AAA", "BBB"}


def test_yfinance_diagnostic_is_distinct_from_selected_retry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tickers: list[str] = []
    history_calls: list[dict[str, object]] = []
    download_calls: list[dict[str, object]] = []

    class Ticker:
        def history(self, **kwargs: object) -> pd.DataFrame:
            history_calls.append(kwargs)
            return pd.DataFrame(
                {"Close": [101.0], "Volume": [1000.0]},
                index=pd.to_datetime(["2026-10-23"]),
            )

    def ticker_factory(symbol: str) -> Ticker:
        tickers.append(symbol)
        return Ticker()

    def downloader(**kwargs: object) -> pd.DataFrame:
        download_calls.append(kwargs)
        raise AssertionError("diagnostic must not use the batch downloader")

    monkeypatch.setattr(yfinance_adapter.yf, "Ticker", ticker_factory)
    provider = YFinanceProvider(downloader=downloader, retry_limit=2)
    provider.fetch_daily_history(
        ("AAA",), start=date(2026, 10, 23), end=date(2026, 10, 23), intent="diagnostic"
    )

    assert tickers == ["AAA"]
    assert len(history_calls) == 1
    assert history_calls[0]["raise_errors"] is True
    assert download_calls == []


@pytest.mark.parametrize(
    ("retry_limit", "expected_delays"),
    [(0, []), (1, [0.5]), (2, [0.5, 1.0])],
)
def test_yfinance_selected_retry_partitions_symbols_and_preserves_prior_success(
    retry_limit: int, expected_delays: list[float]
) -> None:
    clock = ControlledClock()
    calls: list[list[str]] = []
    attempts: dict[str, int] = {}

    def downloader(**kwargs: object) -> pd.DataFrame:
        tickers = kwargs["tickers"]
        assert isinstance(tickers, list)
        calls.append(tickers)
        if tickers == ["AAA"]:
            return pd.DataFrame(
                {"Close": [100.0], "Volume": [1000.0]},
                index=pd.to_datetime(["2026-10-23"]),
            )
        assert len(tickers) == 1
        symbol = tickers[0]
        attempts[symbol] = attempts.get(symbol, 0) + 1
        if attempts[symbol] <= retry_limit:
            raise TimeoutError("controlled timeout")
        return pd.DataFrame(
            {"Close": [101.0], "Volume": [1000.0]},
            index=pd.to_datetime(["2026-10-23"]),
        )

    if retry_limit == 0:
        provider = YFinanceProvider(downloader=downloader, retry_limit=retry_limit)
    else:
        provider = YFinanceProvider(
            downloader=downloader, retry_limit=retry_limit, sleeper=clock.sleep
        )
    successful = provider.fetch_daily_history(
        ("AAA",), start=date(2026, 10, 23), end=date(2026, 10, 23)
    )
    recovered = provider.fetch_daily_history(
        ("BBB", "CCC"),
        start=date(2026, 10, 23),
        end=date(2026, 10, 23),
        intent="retry",
    )

    assert calls == [
        ["AAA"],
        *(["BBB"] for _ in range(retry_limit + 1)),
        *(["CCC"] for _ in range(retry_limit + 1)),
    ]
    assert clock.sleeps == expected_delays * 2
    assert successful["AAA"]["close"].tolist() == [100.0]
    assert set(recovered) == {"BBB", "CCC"}
    assert all(result["close"].tolist() == [101.0] for result in recovered.values())


@pytest.mark.parametrize(("retry_limit", "expected_delays"), [(0, []), (1, [0.5]), (2, [0.5, 1.0])])
def test_yfinance_selected_retry_exhaustion_preserves_other_success(
    retry_limit: int, expected_delays: list[float]
) -> None:
    clock = ControlledClock()
    calls: list[list[str]] = []

    def downloader(**kwargs: object) -> pd.DataFrame:
        tickers = kwargs["tickers"]
        assert isinstance(tickers, list)
        calls.append(tickers)
        if tickers == ["AAA"]:
            return pd.DataFrame(
                {"Close": [100.0], "Volume": [1000.0]},
                index=pd.to_datetime(["2026-10-23"]),
            )
        raise TimeoutError("controlled timeout")

    provider = YFinanceProvider(downloader=downloader, retry_limit=retry_limit, sleeper=clock.sleep)
    successful = provider.fetch_daily_history(
        ("AAA",), start=date(2026, 10, 23), end=date(2026, 10, 23)
    )
    try:
        failed = provider.fetch_daily_history(
            ("BBB",), start=date(2026, 10, 23), end=date(2026, 10, 23), intent="retry"
        )
    except ProviderRequestError as error:
        assert error.retryable
    else:
        outcome = failed["BBB"]
        assert getattr(outcome, "state", None) == "error"
        assert getattr(outcome, "reason", None)

    assert calls == [["AAA"], *([["BBB"]] * (retry_limit + 1))]
    assert clock.sleeps == expected_delays
    assert successful["AAA"]["close"].tolist() == [100.0]


@pytest.mark.parametrize("symbol", ["AAPL", "SPY"])
def test_yfinance_flat_single_stock_or_etf_has_an_available_outcome(symbol: str) -> None:
    calls: list[dict[str, object]] = []

    def downloader(**kwargs: object) -> pd.DataFrame:
        calls.append(kwargs)
        return pd.DataFrame(
            {"Close": [101.0], "Volume": [1000.0]},
            index=pd.to_datetime(["2026-10-23"]),
        )

    outcomes = YFinanceProvider(downloader=downloader).fetch_daily_history_outcomes(
        (symbol,), start=date(2026, 10, 20), end=date(2026, 10, 23)
    )
    assert outcomes[symbol].state == "available"
    assert outcomes[symbol].reason is None
    assert outcomes[symbol].history["close"].tolist() == [101.0]
    assert calls[0]["tickers"] == [symbol]
    assert calls[0]["end"] == "2026-10-24"
    assert calls[0]["interval"] == "1d"
    assert calls[0]["auto_adjust"] is True
    assert calls[0]["actions"] is True


def test_yfinance_mixed_stock_etf_multiindex_reports_independent_outcomes() -> None:
    calls: list[dict[str, object]] = []
    columns = pd.MultiIndex.from_product([["AAPL", "SPY"], ["Close", "Volume"]])

    def downloader(**kwargs: object) -> pd.DataFrame:
        calls.append(kwargs)
        return pd.DataFrame(
            [[101.0, 1000.0, None, None]],
            columns=columns,
            index=pd.to_datetime(["2026-10-23"]),
        )

    outcomes = YFinanceProvider(downloader=downloader).fetch_daily_history_outcomes(
        ("AAPL", "SPY"), start=date(2026, 10, 20), end=date(2026, 10, 23)
    )
    assert set(outcomes) == {"AAPL", "SPY"}
    assert outcomes["AAPL"].state == "available"
    assert outcomes["AAPL"].history["close"].tolist() == [101.0]
    assert outcomes["SPY"].state == "unavailable"
    reason = outcomes["SPY"].reason
    assert reason
    assert any(label in reason.casefold() for label in ("ambiguous", "unknown"))
    assert not any(label in reason.casefold() for label in ("delisted", "timezone", "rate limit"))
    assert len(calls) == 1
    assert calls[0]["end"] == "2026-10-24"
    assert calls[0]["auto_adjust"] is True
    assert calls[0]["actions"] is True


def test_yfinance_flat_multi_symbol_response_remains_ambiguous() -> None:
    downloaded = pd.DataFrame(
        {"Close": [101.0], "Volume": [1000.0]},
        index=pd.to_datetime(["2026-10-23"]),
    )
    provider = YFinanceProvider(downloader=lambda **_kwargs: downloaded)
    outcomes = provider.fetch_daily_history_outcomes(
        ("AAPL", "SPY"), start=date(2026, 10, 20), end=date(2026, 10, 23)
    )
    assert set(outcomes) == {"AAPL", "SPY"}
    assert all(outcome.state == "unavailable" and outcome.reason for outcome in outcomes.values())


def test_yfinance_explicit_retries_keep_success_when_neighbor_times_out() -> None:
    calls: list[list[str]] = []

    def downloader(**kwargs: object) -> pd.DataFrame:
        tickers = kwargs["tickers"]
        assert isinstance(tickers, list)
        calls.append(tickers)
        if tickers == ["SPY"]:
            raise TimeoutError("controlled timeout")
        return pd.DataFrame(
            {"Close": [101.0], "Volume": [1000.0]},
            index=pd.to_datetime(["2026-10-23"]),
        )

    outcomes = YFinanceProvider(downloader=downloader, retry_limit=0).fetch_daily_history_outcomes(
        ("AAPL", "SPY"),
        start=date(2026, 10, 20),
        end=date(2026, 10, 23),
        intent="retry",
    )
    assert calls == [["AAPL"], ["SPY"]]
    assert outcomes["AAPL"].state == "available"
    assert outcomes["AAPL"].history["close"].tolist() == [101.0]
    assert outcomes["SPY"].state == "error"
    assert outcomes["SPY"].reason and "timeout" in outcomes["SPY"].reason.casefold()


def test_yfinance_outcomes_isolate_invalid_symbol_in_batch() -> None:
    columns = pd.MultiIndex.from_product([["AAPL", "SPY"], ["Close", "Volume"]])
    downloaded = pd.DataFrame(
        [[101.0, 1000.0, -1.0, 1000.0]],
        columns=columns,
        index=pd.to_datetime(["2026-10-23"]),
    )
    provider = YFinanceProvider(downloader=lambda **_kwargs: downloaded)
    outcomes = provider.fetch_daily_history_outcomes(
        ("AAPL", "SPY"), start=date(2026, 10, 20), end=date(2026, 10, 23)
    )
    assert outcomes["AAPL"].state == "available"
    assert outcomes["SPY"].state == "error"
    assert outcomes["SPY"].reason


def test_yfinance_outcomes_preserve_success_when_later_batch_fails() -> None:
    def downloader(**kwargs: object) -> pd.DataFrame:
        tickers = kwargs["tickers"]
        assert isinstance(tickers, list)
        if tickers == ["FFF"]:
            raise TimeoutError("controlled failure")
        columns = pd.MultiIndex.from_product([tickers, ["Close", "Volume"]])
        return pd.DataFrame(
            [[value for _ in tickers for value in (100.0, 1000.0)]],
            columns=columns,
            index=pd.to_datetime(["2026-10-23"]),
        )

    outcomes = YFinanceProvider(downloader=downloader, retry_limit=0).fetch_daily_history_outcomes(
        ("AAA", "BBB", "CCC", "DDD", "EEE", "FFF"),
        start=date(2026, 10, 20),
        end=date(2026, 10, 23),
    )
    assert all(
        outcomes[symbol].state == "available" for symbol in ("AAA", "BBB", "CCC", "DDD", "EEE")
    )
    assert outcomes["FFF"].state == "error"
    assert outcomes["FFF"].reason == "Provider request timeout"


@pytest.mark.parametrize("method_name", ["fetch_daily_history", "fetch_daily_history_outcomes"])
def test_yfinance_rejects_invalid_requests_before_download(method_name: str) -> None:
    def downloader(**_kwargs: object) -> pd.DataFrame:
        raise AssertionError("invalid requests must not reach the provider")

    provider = YFinanceProvider(downloader=downloader)
    method = getattr(provider, method_name)
    with pytest.raises(ValueError):
        method(("AAA",), start=date(2026, 10, 24), end=date(2026, 10, 23))
    with pytest.raises(ValueError):
        method(("AAA",), start=date(2026, 10, 23), end=date(2026, 10, 23), intent="invalid")
    with pytest.raises(ValueError, match="exactly one"):
        method(
            ("AAA", "BBB"),
            start=date(2026, 10, 23),
            end=date(2026, 10, 23),
            intent="diagnostic",
        )
