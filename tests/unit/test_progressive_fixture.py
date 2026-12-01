from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Event

import pandas as pd
import pytest

from tests.fixtures.progressive_loading import (
    ControlledClock,
    ControlledProvider,
    FixtureRateLimitError,
    Invocation,
)


def test_fixture_releases_outcomes_independently() -> None:
    provider = ControlledProvider(wait_timeout=2)
    provider.hold("history", "AAA")
    provider.hold("history", "BBB")
    entered = Event()

    def request_b() -> object:
        entered.set()
        return provider.request("history", "BBB")

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(provider.request, "history", "AAA")
        second = pool.submit(request_b)
        assert entered.wait(1)
        provider.resolve("history", "AAA", value=42)
        assert first.result(timeout=1) == 42
        assert not second.done()
        provider.resolve("history", "BBB", error=ConnectionError("rate limited"))
        with pytest.raises(ConnectionError, match="rate limited"):
            second.result(timeout=1)

    assert set(provider.invocations()) == {
        Invocation("history", "AAA"),
        Invocation("history", "BBB"),
    }


def test_fixture_records_delays_without_sleeping() -> None:
    clock = ControlledClock()
    clock.sleep(0.5)
    clock.sleep(1)
    assert clock.monotonic() == 1.5
    assert clock.sleeps == [0.5, 1]
    with pytest.raises(ValueError):
        clock.sleep(-1)


def test_fixture_implements_daily_history_provider_without_network() -> None:
    provider = ControlledProvider()
    provider.hold("history", "AAA")
    frame = pd.DataFrame({"close": [10.0], "volume": [20.0]})
    provider.resolve("history", "AAA", value=frame)

    result = provider.fetch_daily_history(
        ("AAA",), start=date(2026, 1, 1), end=date(2026, 1, 2)
    )

    pd.testing.assert_frame_equal(result["AAA"], frame)
    assert provider.invocations() == (Invocation("history", "AAA"),)


def test_fixture_rate_limit_is_controlled_and_recorded() -> None:
    provider = ControlledProvider()
    provider.hold("evidence", "AAA")
    provider.resolve("evidence", "AAA", error=FixtureRateLimitError(2.0))

    with pytest.raises(FixtureRateLimitError) as error:
        provider.request("evidence", "AAA")

    assert error.value.status_code == 429
    assert error.value.headers["Retry-After"] == "2.0"
    assert provider.invocations() == (Invocation("evidence", "AAA"),)

    provider.hold("evidence", "AAA")
    provider.resolve("evidence", "AAA", value="recovered")
    assert provider.request("evidence", "AAA") == "recovered"
