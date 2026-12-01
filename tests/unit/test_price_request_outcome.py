from dataclasses import replace
from datetime import UTC, date, datetime

import pandas as pd
import pytest

from market_leadership.application.ports import PriceRequestIdentity, PriceRequestOutcome


def _identity() -> PriceRequestIdentity:
    return PriceRequestIdentity(
        provider_id="yfinance",
        listing_id="listing-1",
        symbol="SPY",
        mapping_revision="a" * 64,
        assessment_fingerprint="b" * 64,
        intended_uses=("collection", "normalized_retention"),
        start=date(2026, 10, 1),
        end=date(2026, 10, 23),
        interval="1d",
        adjusted=True,
        actions=True,
        schema_revision="1",
    )


def _history() -> pd.DataFrame:
    return pd.DataFrame({"close": [100.0], "volume": [20.0]})


def test_available_price_outcome_keeps_unknown_provider_times_unknown() -> None:
    retrieved_at = datetime(2026, 10, 23, 12, 0, tzinfo=UTC)
    outcome = PriceRequestOutcome(
        identity=_identity(),
        state="available",
        history=_history(),
        retrieved_at=retrieved_at,
    )
    assert outcome.retrieved_at == retrieved_at
    assert outcome.provider_observed_at is None
    assert outcome.provider_published_at is None


@pytest.mark.parametrize(
    "values",
    [
        {"state": "unavailable"},
        {"state": "error", "reason": ""},
        {"state": "available", "history": _history()},
        {"state": "available", "retrieved_at": datetime(2026, 10, 23, tzinfo=UTC)},
        {
            "state": "available",
            "history": pd.DataFrame(),
            "retrieved_at": datetime(2026, 10, 23, tzinfo=UTC),
        },
        {"state": "available", "history": _history(), "retrieved_at": datetime(2026, 10, 23)},
        {"state": "unavailable", "reason": "No response", "history": _history()},
        {"state": "unexpected", "reason": "No response"},
    ],
)
def test_invalid_price_outcomes_are_rejected(values: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        PriceRequestOutcome(identity=_identity(), **values)  # type: ignore[arg-type]


@pytest.mark.parametrize("state", ["unavailable", "error"])
def test_non_success_outcome_has_explicit_reason(state: str) -> None:
    outcome = PriceRequestOutcome(
        identity=_identity(), state=state, reason="Source did not return usable history"  # type: ignore[arg-type]
    )
    assert outcome.history is None
    assert outcome.retrieved_at is None


@pytest.mark.parametrize(
    "change",
    [
        {"listing_id": ""},
        {"mapping_revision": ""},
        {"assessment_fingerprint": ""},
        {"symbol": " spy "},
        {"intended_uses": ()},
        {"end": date(2026, 9, 30)},
        {"schema_revision": ""},
    ],
)
def test_invalid_price_request_identity_is_rejected(change: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        replace(_identity(), **change)
