"""Chart history for one verified listing does not require issuer continuity."""

from datetime import date

import pandas as pd
import pytest

from market_leadership.application.load_stock_history import load_verified_listing_history


class RecordingProvider:
    """Records history fetches and fails if an association lookup is attempted."""

    provider_id = "fixture"

    def __init__(self, frames: dict[str, pd.DataFrame] | None = None) -> None:
        self.frames = frames or {}
        self.calls: list[tuple[tuple[str, ...], date, date, bool]] = []
        self.association_lookups = 0

    def fetch_daily_history(
        self,
        symbols: tuple[str, ...],
        *,
        start: date,
        end: date,
        force: bool = False,
    ) -> dict[str, pd.DataFrame]:
        self.calls.append((symbols, start, end, force))
        return {symbol: self.frames[symbol] for symbol in symbols if symbol in self.frames}

    def find_active_association(self, *_args: object, **_kwargs: object) -> None:
        self.association_lookups += 1
        raise AssertionError("issuer association lookup must not occur")

    def load_association(self, *_args: object, **_kwargs: object) -> None:
        self.association_lookups += 1
        raise AssertionError("issuer association lookup must not occur")


def _history(**columns: list[float]) -> pd.DataFrame:
    length = len(next(iter(columns.values())))
    index = pd.to_datetime(["2026-10-23", "2026-10-24"][-length:])
    return pd.DataFrame(columns, index=index)


def _load(
    provider: RecordingProvider,
    symbol: str = "AAA",
    *,
    instrument_id: str = "share-class-a",
    listing_id: str = "listing-a",
    as_of: date = date(2026, 10, 24),
    start: date = date(2026, 10, 23),
    end: date = date(2026, 10, 24),
    force: bool = False,
):
    return load_verified_listing_history(
        provider,
        instrument_id=instrument_id,
        listing_id=listing_id,
        symbol=symbol,
        as_of=as_of,
        start=start,
        end=end,
        force=force,
    )


def test_verified_listing_history_returns_without_issuer_association(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden_lookup(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("issuer association lookup must not occur")

    monkeypatch.setattr(
        "market_data.company_evidence.CompanyEvidenceFiles.find_active_association",
        forbidden_lookup,
    )
    monkeypatch.setattr(
        "market_data.company_evidence.CompanyEvidenceFiles.load_association",
        forbidden_lookup,
    )
    monkeypatch.setattr(
        "market_leadership.application.load_stock_history.prepare_listing_history_window",
        forbidden_lookup,
    )
    provider = RecordingProvider({"AAA": _history(close=[11.0, 12.5], volume=[100.0, 0.0])})

    result = _load(provider)

    assert provider.calls == [(("AAA",), date(2026, 10, 23), date(2026, 10, 24), False)]
    assert provider.association_lookups == 0
    assert result.provider_id == "fixture"
    assert result.requested_as_of == date(2026, 10, 24)
    assert len(result.series) == 1
    series = result.series[0]
    assert series.symbol == "AAA"
    assert series.state == "available"
    assert series.history["close"].tolist() == [11.0, 12.5]
    assert series.history["volume"].tolist() == [100.0, 0.0]
    assert (series.history["close"] > 0).all()
    assert (series.history["volume"] >= 0).all()


def test_supplied_ohlc_is_preserved_and_missing_ohlc_is_not_invented() -> None:
    provider = RecordingProvider(
        {
            "OHLC": _history(
                open=[9.0],
                high=[12.0],
                low=[8.5],
                close=[11.0],
                volume=[50.0],
                split_ratio=[2.0],
            ),
            "CLOSE": _history(close=[11.0], volume=[50.0]),
        }
    )

    supplied = _load(provider, "OHLC", start=date(2026, 10, 24)).series[0]
    missing = _load(provider, "CLOSE", start=date(2026, 10, 24)).series[0]

    assert list(supplied.history.columns) == [
        "open",
        "high",
        "low",
        "close",
        "volume",
        "split_ratio",
    ]
    assert supplied.history["open"].tolist() == [9.0]
    assert supplied.history["high"].tolist() == [12.0]
    assert supplied.history["low"].tolist() == [8.5]
    assert supplied.history["split_ratio"].tolist() == [2.0]
    assert supplied.history["close"].tolist() == [11.0]
    assert list(missing.history.columns) == ["close", "volume"]
    assert missing.history["close"].tolist() == [11.0]
    assert set(missing.history.columns).isdisjoint({"open", "high", "low", "split_ratio"})


@pytest.mark.parametrize(
    "kwargs",
    [
        {"symbol": "aaa"},
        {"symbol": ""},
        {"symbol": "AAA "},
        {"instrument_id": ""},
        {"instrument_id": " "},
        {"listing_id": ""},
        {"start": date(2026, 10, 25)},
        {"end": date(2026, 10, 25), "as_of": date(2026, 10, 24)},
    ],
)
def test_invalid_listing_history_arguments_raise_before_fetch(kwargs: dict[str, object]) -> None:
    provider = RecordingProvider()

    with pytest.raises(ValueError):
        _load(provider, **kwargs)  # type: ignore[arg-type]

    assert provider.calls == []
    assert provider.association_lookups == 0
