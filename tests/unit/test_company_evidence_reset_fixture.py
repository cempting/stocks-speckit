from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import pandas as pd
import pytest

from market_leadership.infrastructure.provider_validation import canonicalize_daily_history
from tests.fixtures.company_evidence_reset import create_evidence_fixture


def test_fixture_has_independent_issuers_and_component_outcomes() -> None:
    fixture = create_evidence_fixture()
    first, second = fixture.references

    assert first.listing_id != second.listing_id
    assert first.regulator_id != second.regulator_id
    assert fixture.conflicting_reference.listing_id == first.listing_id
    assert fixture.conflicting_reference.regulator_id == second.regulator_id
    assert fixture.provider.request("profile", first.symbol)["cik"] == first.regulator_id
    assert isinstance(fixture.provider.request("annual", first.symbol), pd.DataFrame)
    assert isinstance(fixture.provider.request("quarterly", second.symbol), pd.DataFrame)
    history = fixture.provider.request("history", second.symbol)
    assert isinstance(history, pd.DataFrame)
    validated = canonicalize_daily_history(
        {second.symbol: history},
        (second.symbol,),
        start=date(2026, 1, 13),
        end=date(2026, 1, 14),
        source_id="yfinance",
    )
    assert list(validated[second.symbol]["volume"]) == [1_000.0, 1_100.0]
    assert len(fixture.provider.invocations()) == 4


def test_fixture_supports_holds_failures_and_a_controlled_clock() -> None:
    fixture = create_evidence_fixture()
    symbol = fixture.references[0].symbol
    fixture.provider.hold("annual", symbol)

    with ThreadPoolExecutor(max_workers=1) as executor:
        waiting = executor.submit(fixture.provider.request, "annual", symbol)
        fixture.provider.resolve("annual", symbol, error=ConnectionError("synthetic failure"))
        with pytest.raises(ConnectionError, match="synthetic failure"):
            waiting.result(timeout=2)

    before = fixture.clock.now()
    fixture.clock.advance(timedelta(hours=1))
    assert fixture.clock.now() == before + timedelta(hours=1)
    with pytest.raises(ValueError, match="backwards"):
        fixture.clock.advance(timedelta(seconds=-1))
