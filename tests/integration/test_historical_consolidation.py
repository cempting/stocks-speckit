from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from market_data.catalog import load_release
from market_data.domain.consolidation import (
    CONSOLIDATION_WINDOW_LENGTHS,
    detect_consolidation,
    window_range_pct,
)
from market_leadership.application.consolidation_windows import (
    historical_industry_medians,
)
from tests.integration.test_catalog_workflows import edit_rows
from tests.support.technical_assessment_fixtures import daily_history


class _Snapshot:
    def __init__(self, *, recent: tuple[str, ...], earlier: tuple[str, ...]) -> None:
        self.recent = recent
        self.earlier = earlier

    def provider_symbols(self, scope: object, industry_id: str, as_of: date) -> tuple[str, ...]:
        assert scope == "scope"
        assert industry_id == "industry-1"
        return self.earlier if as_of < date(2026, 10, 22) else self.recent

    def cohort_fingerprint(self, scope: object, industry_id: str, as_of: date) -> str:
        return ",".join(self.provider_symbols(scope, industry_id, as_of))


def _histories(symbols: tuple[str, ...]) -> dict[str, pd.DataFrame]:
    return {
        symbol: daily_history(end="2026-10-23", amplitude=number / 4)
        for number, symbol in enumerate(symbols, 1)
    }


def test_medians_use_all_members_effective_on_each_cutoff() -> None:
    symbols = ("A", "B", "C", "D", "E", "F")
    snapshot = _Snapshot(recent=symbols, earlier=symbols[:5])
    histories = _histories(symbols)

    def fetch(requested: tuple[str, ...], **kwargs: object) -> dict[str, pd.DataFrame]:
        return {symbol: histories[symbol] for symbol in requested}

    cutoffs = (date(2026, 10, 21), date(2026, 10, 23))
    result = historical_industry_medians(
        snapshot, scope="scope", industry_id="industry-1", cutoffs=cutoffs, fetch_history=fetch
    )
    for cutoff, eligible in ((cutoffs[0], symbols[:5]), (cutoffs[1], symbols)):
        for length in CONSOLIDATION_WINDOW_LENGTHS:
            ranges = sorted(
                window_range_pct(histories[symbol], as_of=cutoff, length=length)
                for symbol in eligible
            )
            assert result[cutoff].medians[length] == pytest.approx(pd.Series(ranges).median())
            assert result[cutoff].valid_counts[length] == len(eligible)


def test_fewer_than_five_members_is_insufficient() -> None:
    symbols = ("A", "B", "C", "D")
    snapshot = _Snapshot(recent=symbols, earlier=symbols)
    histories = _histories(symbols)
    result = historical_industry_medians(
        snapshot,
        scope="scope",
        industry_id="industry-1",
        cutoffs=(date(2026, 10, 23),),
        fetch_history=lambda requested, **kwargs: {
            symbol: histories[symbol] for symbol in requested
        },
    )
    assert all(value is None for value in result[date(2026, 10, 23)].medians.values())


def test_failed_history_fetch_is_not_a_successful_empty_median() -> None:
    snapshot = _Snapshot(recent=("A", "B", "C", "D", "E"), earlier=())

    def fail(requested: tuple[str, ...], **kwargs: object) -> dict[str, pd.DataFrame]:
        raise RuntimeError("provider unavailable")

    with pytest.raises(RuntimeError, match="provider unavailable"):
        historical_industry_medians(
            snapshot,
            scope="scope",
            industry_id="industry-1",
            cutoffs=(date(2026, 10, 23),),
            fetch_history=fail,
        )


def test_future_prices_do_not_affect_an_earlier_median() -> None:
    symbols = ("A", "B", "C", "D", "E")
    snapshot = _Snapshot(recent=symbols, earlier=symbols)
    histories = _histories(symbols)

    def fetch(requested: tuple[str, ...], **kwargs: object) -> dict[str, pd.DataFrame]:
        return {symbol: histories[symbol] for symbol in requested}

    args = {
        "scope": "scope",
        "industry_id": "industry-1",
        "cutoffs": (date(2026, 10, 21),),
        "fetch_history": fetch,
    }
    original = historical_industry_medians(snapshot, **args)[date(2026, 10, 21)]
    for history in histories.values():
        history.loc[history.index > pd.Timestamp("2026-10-21"), "high"] = 10_000.0
    revised = historical_industry_medians(snapshot, **args)[date(2026, 10, 21)]
    assert revised == original


def test_missing_member_is_reported_alongside_valid_coverage() -> None:
    symbols = ("A", "B", "C", "D", "E", "F")
    snapshot = _Snapshot(recent=symbols, earlier=symbols)
    histories = _histories(symbols)
    result = historical_industry_medians(
        snapshot,
        scope="scope",
        industry_id="industry-1",
        cutoffs=(date(2026, 10, 23),),
        fetch_history=lambda requested, **kwargs: {
            symbol: histories[symbol] for symbol in requested if symbol != "F"
        },
    )[date(2026, 10, 23)]
    assert result.missing_symbols == ("F",)
    assert result.valid_counts["1m"] == 5
    assert result.medians["1m"] is not None


def test_longest_checkable_window_controls_qualification() -> None:
    history = daily_history(end="2026-10-23")
    medians = dict.fromkeys(CONSOLIDATION_WINDOW_LENGTHS, 100.0)
    medians["1.5y"] = 0.0
    result = detect_consolidation(
        "stock-1",
        history,
        as_of=date(2026, 10, 23),
        industry_median_range_pct=medians,
    )
    assert result.windows[0].state == "qualifies"
    assert result.windows[-1].state == "does_not_qualify"
    assert result.screening_state == "none_detected"


def test_real_catalog_filters_unverified_listings(catalog_release: Path) -> None:
    snapshot = load_release(catalog_release)
    cutoff = date(2026, 10, 23)
    scope = snapshot.scope_on("US", cutoff)
    requested: list[tuple[str, ...]] = []

    def fetch(symbols: tuple[str, ...], **kwargs: object) -> dict[str, pd.DataFrame]:
        requested.append(symbols)
        return {symbol: daily_history(end="2026-10-23") for symbol in symbols}

    evidence = historical_industry_medians(
        snapshot, scope=scope, industry_id="test-cloud", cutoffs=(cutoff,), fetch_history=fetch
    )[cutoff]
    assert requested == [("TEST_STOCK_1",)]
    assert evidence.requested_count == 1
    assert all(value is None for value in evidence.medians.values())


def test_real_catalog_uses_membership_and_listing_effective_dates(catalog_release: Path) -> None:
    def set_dates(rows: list[dict[str, str]]) -> None:
        for row in rows:
            if row["InstrumentId"] == "test-stock-1":
                row["MembershipEffectiveTo"] = "2026-10-22"
            elif row["InstrumentId"] == "test-stock-2":
                row["IndustryId"] = "test-cloud"
                row["MembershipEffectiveFrom"] = "2026-10-22"
                row["ListingEffectiveFrom"] = "2026-10-23"

    edit_rows(catalog_release, "stocks", set_dates)
    snapshot = load_release(catalog_release)
    cutoffs = (date(2026, 10, 21), date(2026, 10, 22), date(2026, 10, 23))
    requested: list[tuple[str, ...]] = []

    def fetch(symbols: tuple[str, ...], **kwargs: object) -> dict[str, pd.DataFrame]:
        requested.append(symbols)
        return {symbol: daily_history(end="2026-10-23") for symbol in symbols}

    historical_industry_medians(
        snapshot,
        scope=snapshot.scope_on("US", cutoffs[-1]),
        industry_id="test-cloud",
        cutoffs=cutoffs,
        fetch_history=fetch,
    )
    assert requested == [("TEST_STOCK_1",), ("TEST_STOCK_1",), ("TEST_STOCK_2",)]
