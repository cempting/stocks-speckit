from __future__ import annotations

from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, TypedDict

import pandas as pd
import pytest

from market_data.catalog import CatalogReader, CatalogSnapshot
from market_data.domain.catalog import Listing, Period
from market_data.domain.company_evidence import AssessmentStatus, EvidenceUse, SourceAssessment
from market_leadership.application.consolidation_windows import historical_window_range
from market_leadership.application.ports import (
    DataPointRequest,
    ProviderCapability,
)
from market_leadership.application.request_market_data import (
    PriceRequestAuthority,
    RequestedDailyHistoryProvider,
    RequestMarketData,
)
from market_leadership.infrastructure.market_data_cache import CachedMarketDataProvider
from market_leadership.infrastructure.massive_provider import MassiveProvider
from market_leadership.infrastructure.provider_catalog import ConfiguredProviderCatalog
from market_leadership.infrastructure.provider_errors import ProviderRequestError
from market_leadership.infrastructure.yfinance_provider import YFinanceProvider
from tests.company_evidence_helpers import financial_assessment, price_assessment
from tests.fixtures.catalogs.ui import edit_csv, publish_entry

if TYPE_CHECKING:
    from market_leadership.application.ports import PriceRequestContext


class _DateWindow(TypedDict):
    start: date
    end: date


def _request() -> DataPointRequest:
    return DataPointRequest(
        data_point="daily_history",
        market_id="US",
        identifiers=("SPY", "XLB"),
        frequency="1d",
        start=date(2026, 10, 20),
        end=date(2026, 10, 23),
        currency="USD",
        return_basis="adjusted",
    )


def _capability(
    *,
    market: str = "US",
    return_basis: str = "adjusted",
) -> ProviderCapability:
    return ProviderCapability(
        data_point="daily_history",
        markets=frozenset({market}),
        frequencies=frozenset({"1d"}),
        currencies=frozenset({"USD"}),
        return_bases=frozenset({return_basis}),
        identifiers=frozenset({"SPY", "XLB"}),
    )


class StubHistoryProvider:
    def __init__(self, provider_id: str) -> None:
        self.provider_id = provider_id

    def fetch_daily_history(
        self,
        symbols: tuple[str, ...],
        *,
        start: date,
        end: date,
        force: bool = False,
    ) -> dict[str, pd.DataFrame]:
        del symbols, start, end, force
        return {}


def test_catalog_discovers_every_capable_configured_direct_provider() -> None:
    providers = tuple(StubHistoryProvider(provider_id) for provider_id in ("massive", "yfinance"))
    catalog = ConfiguredProviderCatalog(
        providers,
        {provider.provider_id: (_capability(),) for provider in providers},
        {"massive": 2, "yfinance": 3},
    )

    candidates = catalog.discover(_request())

    assert [candidate.provider_id for candidate in candidates] == ["massive", "yfinance"]


def test_catalog_excludes_providers_missing_one_requested_capability() -> None:
    providers = (
        StubHistoryProvider("wrong-market"),
        StubHistoryProvider("wrong-basis"),
        StubHistoryProvider("matches"),
    )
    catalog = ConfiguredProviderCatalog(
        providers,
        {
            "wrong-market": (_capability(market="CA"),),
            "wrong-basis": (_capability(return_basis="official_close"),),
            "matches": (_capability(),),
        },
        {},
    )

    assert [candidate.provider_id for candidate in catalog.discover(_request())] == ["matches"]


def test_massive_maps_daily_request_and_iterates_all_pages() -> None:
    seen_requests: list[dict[str, object]] = []
    yielded_pages: list[int] = []

    class Client:
        def list_aggs(self, **kwargs: object):
            seen_requests.append(kwargs)

            def pages():
                yielded_pages.append(1)
                yield SimpleNamespace(close=100.0, volume=1_000.0, timestamp=1792728000000)
                yielded_pages.append(2)
                yield SimpleNamespace(close=101.0, volume=1_100.0, timestamp=1792814400000)

            return pages()

    history = MassiveProvider(client=Client()).fetch_daily_history(
        ("SPY",),
        start=date(2026, 10, 20),
        end=date(2026, 10, 24),
    )["SPY"]

    assert seen_requests == [
        {
            "ticker": "SPY",
            "multiplier": 1,
            "timespan": "day",
            "from_": "2026-10-20",
            "to": "2026-10-24",
            "adjusted": True,
            "sort": "asc",
            "limit": 50_000,
        }
    ]
    assert history.index.tolist() == list(pd.to_datetime(["2026-10-23", "2026-10-24"]))
    assert yielded_pages == [1, 2]
    assert history.attrs["source_id"] == "massive"
    assert list(history.columns) == ["close", "volume"]


def test_yfinance_maps_requested_range_and_uses_explicit_adjusted_prices() -> None:
    calls: list[dict[str, object]] = []
    downloaded = pd.DataFrame(
        {
            "Open": [100.0],
            "High": [102.0],
            "Low": [99.0],
            "Close": [101.0],
            "Volume": [1_100.0],
            "Stock Splits": [0.0],
        },
        index=pd.to_datetime(["2026-10-23"]),
    )

    def downloader(**kwargs: object) -> pd.DataFrame:
        calls.append(kwargs)
        return downloaded

    history = YFinanceProvider(downloader=downloader).fetch_daily_history(
        ("SPY",),
        start=date(2026, 10, 20),
        end=date(2026, 10, 23),
    )["SPY"]

    assert calls == [
        {
            "tickers": ["SPY"],
            "start": "2026-10-20",
            "end": "2026-10-24",
            "interval": "1d",
            "auto_adjust": True,
            "actions": True,
            "progress": False,
            "group_by": "ticker",
            "threads": False,
            "timeout": 10,
        }
    ]
    assert history.iloc[-1].to_dict() == {
        "open": 100.0,
        "high": 102.0,
        "low": 99.0,
        "close": 101.0,
        "volume": 1_100.0,
        "split_ratio": 0.0,
    }
    assert history.attrs["source_id"] == "yfinance"
    assert history.attrs["adjusted_ohlc"] is True
    assert history.attrs["volume_comparable"] is True


@pytest.mark.parametrize(
    ("open_price", "high", "low", "close"),
    [(52.31, 52.99, 52.41, 52.83), (52.5, 52.6, 52.4, 52.83),
     (52.5, 52.9, 52.6, 52.4), (52.5, 52.4, 52.6, 52.5)],
)
def test_yfinance_quarantines_inconsistent_ohlc_without_losing_closes(
    caplog, open_price: float, high: float, low: float, close: float
) -> None:
    downloaded = pd.DataFrame(
        {
            "Open": [50.0, open_price],
            "High": [51.0, high],
            "Low": [49.0, low],
            "Close": [50.5, close],
            "Volume": [1_000.0, 1_100.0],
            "Stock Splits": [0.0, 0.0],
        },
        index=pd.to_datetime(["2026-12-28", "2026-12-29"]),
    )
    provider = YFinanceProvider(downloader=lambda **kwargs: downloaded)

    history = provider.fetch_daily_history(
        ("CRAK",), start=date(2026, 12, 28), end=date(2026, 12, 29)
    )["CRAK"]

    assert history["close"].tolist() == [50.5, close]
    assert history["volume"].tolist() == [1_000.0, 1_100.0]
    assert history.loc["2026-12-28", ["open", "high", "low"]].tolist() == [50.0, 51.0, 49.0]
    assert history.loc["2026-12-29", ["open", "high", "low"]].isna().all()
    assert history.attrs["adjusted_ohlc"] is True
    assert "CRAK" in caplog.text
    assert "2026-12-29" in caplog.text


def test_yfinance_still_rejects_invalid_ohlc_values() -> None:
    downloaded = pd.DataFrame(
        {
            "Open": [float("inf")],
            "High": [52.99],
            "Low": [52.41],
            "Close": [52.83],
            "Volume": [1_100.0],
        },
        index=pd.to_datetime(["2026-12-29"]),
    )

    with pytest.raises(ValueError, match="invalid open"):
        YFinanceProvider(downloader=lambda **kwargs: downloaded).fetch_daily_history(
            ("CRAK",), start=date(2026, 12, 29), end=date(2026, 12, 29)
        )


def test_yfinance_does_not_infer_adjusted_ohlc_or_comparable_volume() -> None:
    downloaded = pd.DataFrame(
        {"Close": [101.0], "Volume": [1_100.0], "Stock Splits": [0.0]},
        index=pd.to_datetime(["2026-10-23"]),
    )
    history = YFinanceProvider(downloader=lambda **kwargs: downloaded).fetch_daily_history(
        ("SPY",),
        start=date(2026, 10, 23),
        end=date(2026, 10, 23),
    )["SPY"]

    assert list(history.columns) == ["close", "volume", "split_ratio"]
    assert history.attrs.get("adjusted_ohlc") is not True
    assert history.attrs.get("volume_comparable") is not True


def test_yfinance_split_actions_break_volume_comparability() -> None:
    downloaded = pd.DataFrame(
        {
            "Open": [100.0],
            "High": [102.0],
            "Low": [99.0],
            "Close": [101.0],
            "Volume": [1_100.0],
            "Stock Splits": [4.0],
        },
        index=pd.to_datetime(["2026-10-23"]),
    )
    history = YFinanceProvider(downloader=lambda **kwargs: downloaded).fetch_daily_history(
        ("SPY",),
        start=date(2026, 10, 23),
        end=date(2026, 10, 23),
    )["SPY"]

    assert history.iloc[-1]["split_ratio"] == 4.0
    assert history.attrs["adjusted_ohlc"] is True
    assert history.attrs["volume_comparable"] is False


def test_yfinance_missing_ticker_returns_typed_empty_canonical_history() -> None:
    downloaded = pd.DataFrame(
        {
            ("SPY", "Close"): [100.0],
            ("SPY", "Volume"): [1_000.0],
        },
        index=pd.to_datetime(["2026-10-23"]),
    )
    downloaded.columns = pd.MultiIndex.from_tuples(downloaded.columns)

    history = YFinanceProvider(downloader=lambda **kwargs: downloaded).fetch_daily_history(
        ("XLB",),
        start=date(2026, 10, 20),
        end=date(2026, 10, 23),
    )["XLB"]

    assert history.empty
    assert list(history.columns) == ["close", "volume"]
    assert history["close"].dtype == "float64"
    assert history["volume"].dtype == "float64"
    assert history.attrs == {"source_id": "yfinance", "available_on": None}


def test_providers_report_retryable_failures_without_echoing_credentials() -> None:
    secret = "market-key-that-must-not-leak"
    calls = 0

    class TemporaryUpstreamError(RuntimeError):
        status_code = 503

    class Client:
        def list_aggs(self, **kwargs: object) -> list[SimpleNamespace]:
            nonlocal calls
            calls += 1
            raise TemporaryUpstreamError(f"unavailable with key {secret}")

    with pytest.raises(ProviderRequestError, match="massive") as error:
        MassiveProvider(client=Client(), retry_limit=1).fetch_daily_history(
            ("SPY",),
            start=date(2026, 10, 20),
            end=date(2026, 10, 23),
        )

    assert calls == 2
    assert error.value.retryable is True
    assert secret not in str(error.value)
    assert error.value.__cause__ is None


def test_non_retryable_massive_failure_is_not_retried_and_has_safe_message() -> None:
    calls = 0

    class Client:
        def list_aggs(self, **kwargs: object) -> list[SimpleNamespace]:
            nonlocal calls
            calls += 1
            raise ValueError("private response payload")

    with pytest.raises(ProviderRequestError, match="Provider massive failed") as error:
        MassiveProvider(client=Client(), retry_limit=4).fetch_daily_history(
            ("SPY",),
            start=date(2026, 10, 20),
            end=date(2026, 10, 23),
        )

    assert calls == 1
    assert error.value.retryable is False
    assert "private response payload" not in str(error.value)


def test_yfinance_retries_transient_failures_and_sanitizes_errors() -> None:
    secret = "private-yfinance-response"
    calls = 0

    class TemporaryUpstreamError(TimeoutError):
        pass

    def downloader(**kwargs: object) -> pd.DataFrame:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise TemporaryUpstreamError(secret)
        return pd.DataFrame(
            {
                "Close": [100.0],
                "Volume": [1_000.0],
            },
            index=pd.to_datetime(["2026-10-23"]),
        )

    history = YFinanceProvider(downloader=downloader, retry_limit=1).fetch_daily_history(
        ("SPY",),
        start=date(2026, 10, 20),
        end=date(2026, 10, 23),
    )

    assert calls == 2
    assert history["SPY"].iloc[-1]["close"] == 100.0
    assert history["SPY"].attrs["source_id"] == "yfinance"


def test_yfinance_exhausted_transient_failure_is_typed_and_secret_safe() -> None:
    secret = "private-yfinance-response"
    calls = 0

    def downloader(**kwargs: object) -> pd.DataFrame:
        nonlocal calls
        calls += 1
        raise TimeoutError(secret)

    with pytest.raises(ProviderRequestError) as error:
        YFinanceProvider(downloader=downloader, retry_limit=1).fetch_daily_history(
            ("SPY",),
            start=date(2026, 10, 20),
            end=date(2026, 10, 23),
        )

    assert calls == 2
    assert error.value.provider_id == "yfinance"
    assert error.value.retryable is True
    assert secret not in str(error.value)


def test_yfinance_returns_index_and_stock_history_without_inventing_missing_volume() -> None:
    columns = pd.MultiIndex.from_product(
        [["^GSPC", "AAPL"], ["Close", "Volume"]], names=["Ticker", "Price"]
    )
    downloaded = pd.DataFrame(
        [[5000.0, 0.0, 150.0, 1200.0]],
        columns=columns,
        index=pd.to_datetime(["2026-10-23"]),
    )
    provider = YFinanceProvider(downloader=lambda **kwargs: downloaded)

    history = provider.fetch_daily_history(
        ("^GSPC", "AAPL"), start=date(2026, 10, 23), end=date(2026, 10, 23)
    )

    assert history["^GSPC"].iloc[0].to_dict() == {"close": 5000.0, "volume": 0.0}
    assert history["AAPL"].iloc[0].to_dict() == {"close": 150.0, "volume": 1200.0}


@pytest.mark.parametrize(
    "columns",
    [
        {"Close": [101.0]},
        {"Close": [101.0], "Volume": [float("nan")]},
        {"Close": [float("nan")], "Volume": [100.0]},
        {"Close": [101.0], "Volume": [-1.0]},
    ],
)
def test_yfinance_rejects_incomplete_or_invalid_observations(
    columns: dict[str, list[float]],
) -> None:
    downloaded = pd.DataFrame(columns, index=pd.to_datetime(["2026-10-23"]))
    provider = YFinanceProvider(downloader=lambda **kwargs: downloaded)

    with pytest.raises(ValueError, match="(volume|close|canonical columns)"):
        provider.fetch_daily_history(("AAPL",), start=date(2026, 10, 23), end=date(2026, 10, 23))


def test_yfinance_does_not_claim_unsupported_canonical_data_points() -> None:
    provider = YFinanceProvider(downloader=lambda **kwargs: pd.DataFrame())
    assert {capability.data_point for capability in provider.capabilities()} == {"daily_history"}
    for data_point in ("fx_rates", "classification", "holdings", "fundamentals", "evidence"):
        request = DataPointRequest(
            data_point=data_point,
            market_id="US",
            identifiers=("AAPL",),
            frequency="1d",
            start=date(2026, 10, 23),
            end=date(2026, 10, 23),
            currency="USD",
            return_basis="adjusted",
        )
        with pytest.raises(NotImplementedError, match=data_point):
            provider.fetch_canonical(request)


def test_yfinance_rejects_requests_outside_its_declared_capability() -> None:
    provider = YFinanceProvider(downloader=lambda **kwargs: pd.DataFrame())
    request = DataPointRequest(
        data_point="daily_history",
        market_id="GB",
        identifiers=("AAPL",),
        frequency="1d",
        start=date(2026, 10, 23),
        end=date(2026, 10, 23),
        currency="GBP",
        return_basis="official_close",
    )
    with pytest.raises(NotImplementedError, match="daily_history"):
        provider.fetch_canonical(request)


def test_yfinance_fetch_canonical_routes_supported_history_request() -> None:
    downloaded = pd.DataFrame(
        {"Close": [101.0], "Volume": [1000.0]},
        index=pd.to_datetime(["2026-10-23"]),
    )
    provider = YFinanceProvider(downloader=lambda **kwargs: downloaded)
    history = provider.fetch_canonical(
        DataPointRequest(
            data_point="daily_history",
            market_id="US",
            identifiers=("SPY",),
            frequency="1d",
            start=date(2026, 10, 23),
            end=date(2026, 10, 23),
            currency="USD",
            return_basis="adjusted",
        )
    )
    assert history["SPY"].iloc[0].to_dict() == {"close": 101.0, "volume": 1000.0}


@pytest.mark.parametrize("selected", ["yfinance", "massive"])
def test_selected_provider_port_and_cache_do_not_switch_sources(
    tmp_path: Path, catalog_release: Path, selected: str
) -> None:
    calls = {"yfinance": 0, "massive": 0}

    def download(**kwargs: object) -> pd.DataFrame:
        calls["yfinance"] += 1
        return pd.DataFrame(
            {"Close": [101.0], "Volume": [1000.0]},
            index=pd.to_datetime(["2026-10-23"]),
        )

    class Client:
        def list_aggs(self, **kwargs: object) -> list[SimpleNamespace]:
            calls["massive"] += 1
            return [SimpleNamespace(close=101.0, volume=1000.0, timestamp=1792728000000)]

    providers = (YFinanceProvider(downloader=download), MassiveProvider(client=Client()))
    catalog = ConfiguredProviderCatalog(
        providers,
        {provider.provider_id: (_capability(),) for provider in providers},
        {selected: 0, "massive" if selected == "yfinance" else "yfinance": 1},
    )
    entry, snapshot, listing = _t088_catalog(catalog_release)
    assessment = replace(price_assessment(), source_id=selected)
    provider = RequestedDailyHistoryProvider(
        selected,
        RequestMarketData(
            catalog, tmp_path, catalog_entry=entry,
            source_assessments=_MutableAssessmentAuthority(assessment),
        ),
    )
    context = _price_request_context(
        listing=listing, mapping_revision=snapshot.catalog_revision, assessment=assessment
    )
    for _ in range(2):
        result = provider.fetch_daily_history(
            ("SPY",), start=date(2026, 10, 23), end=date(2026, 10, 23), context=(context,)
        )
        assert list(result) == ["SPY"]
        assert result["SPY"].iloc[0].to_dict() == {"close": 101.0, "volume": 1000.0}
        assert result["SPY"].attrs["source_id"] == selected

    assert calls[selected] == 1
    assert calls["massive" if selected == "yfinance" else "yfinance"] == 0


def test_selected_provider_failure_does_not_fall_back(
    tmp_path: Path, catalog_release: Path
) -> None:
    calls = {"yfinance": 0, "massive": 0}

    def download(**kwargs: object) -> pd.DataFrame:
        calls["yfinance"] += 1
        raise TimeoutError("offline fixture")

    class Client:
        def list_aggs(self, **kwargs: object) -> list[SimpleNamespace]:
            calls["massive"] += 1
            raise AssertionError("an alternative source must not be called")

    providers = (
        YFinanceProvider(downloader=download, retry_limit=0),
        MassiveProvider(client=Client(), retry_limit=0),
    )
    entry, snapshot, listing = _t088_catalog(catalog_release)
    provider = _reviewed_price_provider(
        tmp_path, providers[0], alternative=providers[1], catalog_entry=entry
    )
    context = _price_request_context(listing=listing, mapping_revision=snapshot.catalog_revision)
    with pytest.raises(ProviderRequestError, match="yfinance"):
        provider.fetch_daily_history(
            ("SPY",), start=date(2026, 10, 23), end=date(2026, 10, 23), context=(context,)
        )
    assert calls == {"yfinance": 1, "massive": 0}


def test_missing_identity_context_is_rejected_before_cache_or_acquisition(
    tmp_path: Path,
) -> None:
    calls: list[dict[str, object]] = []

    def download(**kwargs: object) -> pd.DataFrame:
        calls.append(kwargs)
        return pd.DataFrame(
            {"Close": [101.0], "Volume": [1000.0]},
            index=pd.to_datetime(["2026-10-23"]),
        )

    source = YFinanceProvider(downloader=download, retry_limit=0)
    catalog = ConfiguredProviderCatalog((source,), {"yfinance": (_capability(),)}, {"yfinance": 0})
    provider = RequestedDailyHistoryProvider("yfinance", RequestMarketData(catalog, tmp_path))

    with pytest.raises(ValueError, match="(?i)(identity|listing|context|permission)"):
        provider.fetch_daily_history(("SPY",), start=date(2026, 10, 23), end=date(2026, 10, 23))

    assert calls == []
    assert not list(tmp_path.iterdir())


def _reviewed_price_listing() -> Listing:
    return Listing(
        listing_id="synthetic-spy-listing",
        instrument_id="synthetic-spy-instrument",
        region_id="US",
        instrument_type="etf",
        ticker="SPY",
        provider_symbol="SPY",
        name="Synthetic ETF",
        exchange="NYSE",
        currency="USD",
        is_primary=True,
        resolution_state="verified",
        period=Period(date(2020, 1, 1)),
        source_id="synthetic-catalog",
        approval_reference="synthetic-listing-review",
    )


def _price_request_context(
    *,
    listing: Listing | None = None,
    mapping_revision: str = "b" * 64,
    assessment: SourceAssessment | None = None,
    intended_uses: tuple[EvidenceUse, ...] = (
        "collection",
        "normalized_retention",
        "display",
        "derived_use",
    ),
) -> PriceRequestContext:
    from market_leadership.application.ports import PriceRequestContext

    return PriceRequestContext(
        listing=listing or _reviewed_price_listing(),
        mapping_revision=mapping_revision,
        assessment=assessment if assessment is not None else price_assessment(),
        intended_uses=intended_uses,
    )


class _RecordingPriceProvider:
    def __init__(self, provider_id: str = "yfinance") -> None:
        self.provider_id = provider_id
        self.calls: list[tuple[tuple[str, ...], tuple[PriceRequestContext, ...], str]] = []

    def fetch_daily_history(
        self,
        symbols: tuple[str, ...],
        *,
        start: date,
        end: date,
        force: bool = False,
        context: tuple[PriceRequestContext, ...] = (),
        intent: str = "acquire",
    ) -> dict[str, pd.DataFrame]:
        del start, end, force
        self.calls.append((symbols, context, intent))
        frame = pd.DataFrame(
            {"close": [101.0], "volume": [1000.0]},
            index=pd.to_datetime(["2026-10-23"]),
        )
        frame.attrs["credential"] = "synthetic-secret-not-for-cache"
        frame.attrs["session_selection"] = "synthetic-private-selection"
        frame.attrs["available_on"] = "2026-10-23"
        return {symbol: frame.copy() for symbol in symbols}


class _MutableAssessmentAuthority:
    def __init__(self, assessment: SourceAssessment | None) -> None:
        self.assessment = assessment

    def list_source_assessments(self) -> tuple[SourceAssessment, ...]:
        return (self.assessment,) if self.assessment is not None else ()


def _reviewed_price_provider(
    tmp_path: Path,
    source: _RecordingPriceProvider,
    authority: _MutableAssessmentAuthority | None = None,
    alternative: _RecordingPriceProvider | None = None,
    *,
    catalog_entry: Path,
) -> RequestedDailyHistoryProvider:
    providers = (source, alternative) if alternative is not None else (source,)
    capabilities = {provider.provider_id: (_capability(),) for provider in providers}
    priorities = {provider.provider_id: index for index, provider in enumerate(providers)}
    catalog = ConfiguredProviderCatalog(providers, capabilities, priorities)
    service = RequestMarketData(
        catalog,
        tmp_path / "price-cache",
        utcnow=lambda: datetime(2026, 10, 23, 12, 0, tzinfo=UTC),
        source_assessments=authority or _MutableAssessmentAuthority(price_assessment()),
        catalog_entry=catalog_entry,
    )
    return RequestedDailyHistoryProvider("yfinance", service)


def test_price_context_and_intent_cross_selection_and_cache_without_private_values(
    tmp_path: Path, catalog_release: Path,
) -> None:
    entry, snapshot, listing = _t088_catalog(catalog_release)
    source = _RecordingPriceProvider()
    alternative = _RecordingPriceProvider("massive")
    provider = _reviewed_price_provider(
        tmp_path, source, alternative=alternative, catalog_entry=entry
    )
    context = _price_request_context(listing=listing, mapping_revision=snapshot.catalog_revision)
    window: _DateWindow = {"start": date(2026, 10, 23), "end": date(2026, 10, 23)}

    first = provider.fetch_daily_history(("SPY",), **window, context=(context,))
    second = provider.fetch_daily_history(("SPY",), **window, context=(context,))
    assert source.calls == [(("SPY",), (context,), "acquire")]
    assert first["SPY"].iloc[0]["close"] == second["SPY"].iloc[0]["close"] == 101.0
    for frame in (first["SPY"], second["SPY"]):
        assert "synthetic-secret-not-for-cache" not in repr(frame.attrs)
        assert "synthetic-private-selection" not in repr(frame.attrs)
    for path in tmp_path.rglob("*"):
        if path.is_file():
            contents = path.read_bytes()
            assert b"synthetic-secret-not-for-cache" not in contents
            assert b"synthetic-private-selection" not in contents

    provider.fetch_daily_history(("SPY",), **window, context=(context,), intent="retry")
    provider.fetch_daily_history(("SPY",), **window, context=(context,), intent="refresh")
    provider.fetch_daily_history(("SPY",), **window, context=(context,), intent="diagnostic")
    assert [call[2] for call in source.calls] == ["acquire", "retry", "refresh", "diagnostic"]
    assert all(call[0] == ("SPY",) and call[1] == (context,) for call in source.calls)
    assert alternative.calls == []


def test_price_context_requires_only_permissions_for_intended_uses(
    tmp_path: Path, catalog_release: Path
) -> None:
    entry, snapshot, listing = _t088_catalog(catalog_release)
    uses: tuple[EvidenceUse, ...] = ("collection", "normalized_retention")
    approved = price_assessment(allowed_uses=uses)
    source = _RecordingPriceProvider()
    provider = _reviewed_price_provider(
        tmp_path, source, _MutableAssessmentAuthority(approved), catalog_entry=entry
    )
    context = _price_request_context(
        listing=listing, mapping_revision=snapshot.catalog_revision,
        assessment=approved, intended_uses=uses,
    )

    provider.fetch_daily_history(
        ("SPY",),
        start=date(2026, 10, 23),
        end=date(2026, 10, 23),
        context=(context,),
    )
    assert len(source.calls) == 1


@pytest.mark.parametrize("warm_cache", [False, True])
@pytest.mark.parametrize(
    "invalid",
    [
        "missing",
        "unverified_listing",
        "wrong_symbol",
    ],
)
def test_invalid_price_context_is_rejected_before_cache_or_acquisition(
    tmp_path: Path, catalog_release: Path, warm_cache: bool, invalid: str
) -> None:
    entry, snapshot, listing = _t088_catalog(catalog_release)
    source = _RecordingPriceProvider()
    authority = _MutableAssessmentAuthority(price_assessment())
    provider = _reviewed_price_provider(tmp_path, source, authority, catalog_entry=entry)
    valid_context = _price_request_context(
        listing=listing, mapping_revision=snapshot.catalog_revision
    )
    window: _DateWindow = {"start": date(2026, 10, 23), "end": date(2026, 10, 23)}
    if warm_cache:
        provider.fetch_daily_history(("SPY",), **window, context=(valid_context,))
    calls_before = len(source.calls)

    with pytest.raises((ValueError, PermissionError)):
        if invalid == "missing":
            context: tuple[PriceRequestContext, ...] = ()
        elif invalid == "unverified_listing":
            context = (replace(
                valid_context, listing=replace(listing, resolution_state="unverified")
            ),)
        elif invalid == "wrong_symbol":
            context = (replace(
                valid_context, listing=replace(listing, provider_symbol="OTHER")
            ),)
        else:
            raise AssertionError(f"Unknown invalid context: {invalid}")
        provider.fetch_daily_history(("SPY",), **window, context=context)

    assert len(source.calls) == calls_before


@pytest.mark.parametrize("warm_cache", [False, True])
def test_missing_mapping_revision_is_currently_accepted(
    tmp_path: Path, catalog_release: Path, warm_cache: bool
) -> None:
    entry, snapshot, listing = _t088_catalog(catalog_release)
    source = _RecordingPriceProvider()
    provider = _reviewed_price_provider(tmp_path, source, catalog_entry=entry)
    valid = _price_request_context(listing=listing, mapping_revision=snapshot.catalog_revision)
    window: _DateWindow = {"start": date(2026, 10, 23), "end": date(2026, 10, 23)}
    if warm_cache:
        provider.fetch_daily_history(("SPY",), **window, context=(valid,))

    missing_revision = replace(valid, mapping_revision="")
    result = provider.fetch_daily_history(("SPY",), **window, context=(missing_revision,))
    cached = provider.fetch_daily_history(("SPY",), **window, context=(missing_revision,))

    assert result["SPY"].iloc[0]["close"] == cached["SPY"].iloc[0]["close"] == 101.0
    assert len(source.calls) == (2 if warm_cache else 1)


@pytest.mark.parametrize("warm_cache", [False, True])
@pytest.mark.parametrize(
    "assessment_case",
    [
        "missing_approval", "financial_only", "unreviewed", "denied", "revoked",
        "expired", "wrong_source", "no_collection", "no_normalized_retention",
        "no_display", "no_derived_use",
    ],
)
def test_price_requests_ignore_source_assessments_while_checks_disabled(
    tmp_path: Path, catalog_release: Path, warm_cache: bool, assessment_case: str
) -> None:
    entry, snapshot, listing = _t088_catalog(catalog_release)
    source = _RecordingPriceProvider()
    authority = _MutableAssessmentAuthority(price_assessment())
    provider = _reviewed_price_provider(tmp_path, source, authority, catalog_entry=entry)
    valid = _price_request_context(listing=listing, mapping_revision=snapshot.catalog_revision)
    window: _DateWindow = {"start": date(2026, 10, 23), "end": date(2026, 10, 23)}
    if warm_cache:
        provider.fetch_daily_history(("SPY",), **window, context=(valid,))

    if assessment_case == "missing_approval":
        authority.assessment = None
        context = replace(valid, assessment=None)
    elif assessment_case == "financial_only":
        authority.assessment = financial_assessment()
        context = replace(valid, assessment=authority.assessment)
    elif assessment_case in ("unreviewed", "denied", "revoked"):
        statuses: dict[str, AssessmentStatus] = {
            "unreviewed": "unreviewed", "denied": "denied", "revoked": "revoked"
        }
        authority.assessment = price_assessment(status=statuses[assessment_case])
        context = replace(valid, assessment=authority.assessment)
    elif assessment_case == "expired":
        authority.assessment = price_assessment(expires_at=date(2026, 10, 22))
        context = replace(valid, assessment=authority.assessment)
    elif assessment_case == "wrong_source":
        authority.assessment = replace(price_assessment(), source_id="different-source")
        context = replace(valid, assessment=authority.assessment)
    else:
        omitted = assessment_case.removeprefix("no_")
        assessment = price_assessment()
        authority.assessment = replace(
            assessment,
            allowed_uses=tuple(use for use in assessment.allowed_uses if use != omitted),
        )
        context = replace(valid, assessment=authority.assessment)

    first = provider.fetch_daily_history(("SPY",), **window, context=(context,))
    calls_after_first = len(source.calls)
    second = provider.fetch_daily_history(("SPY",), **window, context=(context,))
    assert first["SPY"].iloc[0]["close"] == second["SPY"].iloc[0]["close"] == 101.0
    assert valid.assessment is not None
    expected_calls = 1
    if warm_cache and (
        context.assessment is None
        or context.assessment.fingerprint != valid.assessment.fingerprint
    ):
        expected_calls = 2
    assert calls_after_first == len(source.calls) == expected_calls


def test_price_authority_revocation_does_not_block_cached_or_forced_requests(
    tmp_path: Path, catalog_release: Path,
) -> None:
    entry, snapshot, listing = _t088_catalog(catalog_release)
    source = _RecordingPriceProvider()
    approved = price_assessment()
    authority = _MutableAssessmentAuthority(approved)
    provider = _reviewed_price_provider(tmp_path, source, authority, catalog_entry=entry)
    context = _price_request_context(
        listing=listing, mapping_revision=snapshot.catalog_revision, assessment=approved
    )
    window: _DateWindow = {"start": date(2026, 10, 23), "end": date(2026, 10, 23)}

    provider.fetch_daily_history(("SPY",), **window, context=(context,))
    assert len(source.calls) == 1
    authority.assessment = replace(
        approved, status="revoked", allowed_uses=(), fingerprint="d" * 64
    )
    for intent in ("acquire", "refresh", "retry", "diagnostic"):
        result = provider.fetch_daily_history(("SPY",), **window, context=(context,), intent=intent)
        assert result["SPY"].iloc[0]["close"] == 101.0
    assert [call[2] for call in source.calls] == ["acquire", "refresh", "retry", "diagnostic"]


def _t088_catalog(manifest: Path) -> tuple[Path, CatalogSnapshot, Listing]:
    edit_csv(
        manifest,
        "etf_listings",
        lambda rows: rows[0].update(Ticker="SPY", ProviderSymbol="SPY"),
    )
    entry = publish_entry(manifest)
    snapshot = CatalogReader().read(entry)
    listing = next(item for item in snapshot.listings if item.listing_id == "test-etf-listing")
    assert listing.eligible and listing.provider_symbol == "SPY"
    return entry, snapshot, listing


@pytest.mark.parametrize(
    ("elapsed", "expected_calls"),
    [(timedelta(minutes=59, seconds=59), 1), (timedelta(hours=1), 2),
     (timedelta(hours=2), 2), (timedelta(seconds=-1), 2)],
)
def test_price_cache_enforces_fresh_lifetime(
    tmp_path: Path, catalog_release: Path, elapsed: timedelta, expected_calls: int
) -> None:
    entry, snapshot, listing = _t088_catalog(catalog_release)
    initial = datetime(2026, 10, 23, 12, 0, tzinfo=UTC)
    current = [initial]
    source = _RecordingPriceProvider()
    authority = PriceRequestAuthority(
        entry, _MutableAssessmentAuthority(price_assessment()), utcnow=lambda: initial
    )
    cache = CachedMarketDataProvider(
        source, tmp_path / "cache", authority=authority, utcnow=lambda: current[0]
    )
    context = _price_request_context(listing=listing, mapping_revision=snapshot.catalog_revision)
    kwargs = {
        "symbols": ("SPY",),
        "start": date(2026, 10, 23),
        "end": date(2026, 10, 23),
        "context": (context,),
    }

    original = cache.fetch_daily_history(**kwargs)["SPY"]
    current[0] = initial + elapsed
    result = cache.fetch_daily_history(**kwargs)["SPY"]
    assert len(source.calls) == expected_calls
    assert original.attrs["retrieved_at"] == initial
    assert result.attrs["retrieved_at"] == (initial if expected_calls == 1 else current[0])


def test_price_cache_preserves_quarantined_yfinance_bars(
    tmp_path: Path, catalog_release: Path
) -> None:
    entry, snapshot, listing = _t088_catalog(catalog_release)
    now = datetime(2026, 10, 23, 12, 0, tzinfo=UTC)
    calls = 0
    downloaded = pd.DataFrame(
        {"Open": [50.0], "High": [52.0], "Low": [51.0], "Close": [51.5],
         "Volume": [1_000.0], "Stock Splits": [0.0]},
        index=pd.to_datetime(["2026-10-23"]),
    )

    def downloader(**kwargs: object) -> pd.DataFrame:
        nonlocal calls
        calls += 1
        return downloaded

    authority = PriceRequestAuthority(
        entry, _MutableAssessmentAuthority(price_assessment()), utcnow=lambda: now
    )
    cache = CachedMarketDataProvider(
        YFinanceProvider(downloader=downloader),
        tmp_path / "cache",
        authority=authority,
        utcnow=lambda: now,
    )
    context = _price_request_context(listing=listing, mapping_revision=snapshot.catalog_revision)
    kwargs = {
        "symbols": ("SPY",),
        "start": date(2026, 10, 23),
        "end": date(2026, 10, 23),
        "context": (context,),
    }

    first = cache.fetch_daily_history(**kwargs)["SPY"]
    cached = cache.fetch_daily_history(**kwargs)["SPY"]

    assert calls == 1
    for history in (first, cached):
        assert history["close"].tolist() == [51.5]
        assert history[["open", "high", "low"]].isna().all().all()
        assert history.attrs["adjusted_ohlc"] is True
        assert historical_window_range(
            history, cutoff=date(2026, 10, 23), length="1.5y", expected={date(2026, 10, 23)}
        ) == (None, "invalid price evidence")


def test_price_cache_rechecks_freshness_after_authority_check(
    tmp_path: Path, catalog_release: Path
) -> None:
    entry, snapshot, listing = _t088_catalog(catalog_release)
    initial = datetime(2026, 10, 23, 12, 0, tzinfo=UTC)
    current = [initial]
    delegate = PriceRequestAuthority(
        entry, _MutableAssessmentAuthority(price_assessment()), utcnow=lambda: initial
    )

    class DelayedAuthority:
        calls = 0

        def validate(self, **kwargs):
            delegate.validate(**kwargs)
            self.calls += 1
            if self.calls == 4:
                current[0] = initial + timedelta(hours=1)

    source = _RecordingPriceProvider()
    cache = CachedMarketDataProvider(
        source, tmp_path / "cache", authority=DelayedAuthority(), utcnow=lambda: current[0]
    )
    context = _price_request_context(listing=listing, mapping_revision=snapshot.catalog_revision)
    kwargs = {
        "symbols": ("SPY",),
        "start": date(2026, 10, 23),
        "end": date(2026, 10, 23),
        "context": (context,),
    }
    cache.fetch_daily_history(**kwargs)
    current[0] = initial + timedelta(minutes=59, seconds=59)
    result = cache.fetch_daily_history(**kwargs)
    assert len(source.calls) == 2
    assert result["SPY"].attrs["retrieved_at"] == initial + timedelta(hours=1)


def test_price_cache_does_not_publish_or_replace_ambiguous_results(
    tmp_path: Path, catalog_release: Path
) -> None:
    class PartialProvider(_RecordingPriceProvider):
        incomplete = True

        def fetch_daily_history(self, *args, **kwargs):
            result = super().fetch_daily_history(*args, **kwargs)
            if self.incomplete:
                result["SPY"] = result["SPY"].iloc[0:0]
            return result

    entry, snapshot, listing = _t088_catalog(catalog_release)
    now = datetime(2026, 10, 23, 12, 0, tzinfo=UTC)
    source = PartialProvider()
    authority = PriceRequestAuthority(
        entry, _MutableAssessmentAuthority(price_assessment()), utcnow=lambda: now
    )
    cache_path = tmp_path / "cache"
    cache = CachedMarketDataProvider(source, cache_path, authority=authority)
    stock = next(row.listing for row in snapshot.stocks if row.listing is not None)
    contexts = tuple(
        _price_request_context(listing=item, mapping_revision=snapshot.catalog_revision)
        for item in (listing, stock)
    )
    kwargs = {
        "symbols": ("SPY", stock.provider_symbol),
        "start": date(2026, 10, 23),
        "end": date(2026, 10, 23),
        "context": contexts,
    }
    partial = cache.fetch_daily_history(**kwargs)
    assert partial["SPY"].empty and not partial[stock.provider_symbol].empty
    assert not list(cache_path.rglob("CURRENT"))

    source.incomplete = False
    cache.fetch_daily_history(**kwargs)
    pointer = next(cache_path.rglob("CURRENT"))
    generation = pointer.read_text()
    source.incomplete = True
    refreshed = cache.fetch_daily_history(**kwargs, force=True)
    assert refreshed["SPY"].empty
    assert pointer.read_text() == generation
    assert not cache.fetch_daily_history(**kwargs)["SPY"].empty
    assert len(source.calls) == 3


def test_price_authority_reloads_catalog_but_ignores_assessment(catalog_release: Path) -> None:
    from market_leadership.application.request_market_data import PriceRequestAuthority

    entry, original, listing = _t088_catalog(catalog_release)
    assessment = _MutableAssessmentAuthority(price_assessment())
    authority = PriceRequestAuthority(
        entry, assessment, utcnow=lambda: datetime(2026, 10, 23, 12, 0, tzinfo=UTC)
    )
    context = _price_request_context(listing=listing, mapping_revision=original.catalog_revision)
    kwargs = {
        "provider_id": "yfinance",
        "symbols": ("SPY",),
        "contexts": (context,),
    }

    authority.validate(**kwargs)
    assessment.assessment = replace(price_assessment(), status="revoked", allowed_uses=())
    authority.validate(**kwargs)
    assessment.assessment = price_assessment()
    _t088_revise_catalog(catalog_release, "superseded")
    authority.validate(**kwargs)
    _t088_revise_catalog(catalog_release, "binding")
    with pytest.raises(ValueError):
        authority.validate(**kwargs)


@pytest.mark.parametrize(
    "change", ["binding", "missing_listing", "fabricated", "missing", "invalid"]
)
def test_price_authority_rejects_bad_current_catalog(
    catalog_release: Path, change: str
) -> None:
    from market_leadership.application.request_market_data import PriceRequestAuthority

    entry, original, listing = _t088_catalog(catalog_release)
    authority = PriceRequestAuthority(
        entry,
        _MutableAssessmentAuthority(price_assessment()),
        utcnow=lambda: datetime(2026, 10, 23, 12, 0, tzinfo=UTC),
    )
    context = _price_request_context(listing=listing, mapping_revision=original.catalog_revision)
    if change in ("binding", "missing_listing"):
        current = _t088_revise_catalog(catalog_release, change)
        context = replace(context, mapping_revision=current.catalog_revision)
    elif change == "fabricated":
        context = replace(context, listing=replace(listing, listing_id="fabricated-listing"))
    elif change == "missing":
        entry.unlink()
    else:
        entry.write_text("{invalid catalog entry", encoding="utf-8")

    with pytest.raises((ValueError, OSError)):
        authority.validate(provider_id="yfinance", symbols=("SPY",), contexts=(context,))


def test_price_authority_accepts_verified_stock_and_etf(catalog_release: Path) -> None:
    from market_leadership.application.request_market_data import PriceRequestAuthority

    entry, snapshot, etf = _t088_catalog(catalog_release)
    stock = next(
        row.listing
        for row in snapshot.stocks
        if row.listing is not None and row.listing.listing_id == "test-listing-1"
    )
    authority = PriceRequestAuthority(
        entry,
        _MutableAssessmentAuthority(price_assessment()),
        utcnow=lambda: datetime(2026, 10, 23, 12, 0, tzinfo=UTC),
    )
    contexts = tuple(
        _price_request_context(listing=item, mapping_revision=snapshot.catalog_revision)
        for item in (etf, stock)
    )
    authority.validate(
        provider_id="yfinance", symbols=("SPY", "TEST_STOCK_1"), contexts=contexts
    )


def test_price_authority_accepts_unchanged_listing_from_previous_catalog_revision(
    catalog_release: Path,
) -> None:
    from market_leadership.application.request_market_data import PriceRequestAuthority

    entry, snapshot, listing = _t088_catalog(catalog_release)
    authority = PriceRequestAuthority(
        entry,
        _MutableAssessmentAuthority(price_assessment()),
        utcnow=lambda: datetime(2026, 10, 23, 12, 0, tzinfo=UTC),
    )
    contexts = authority.contexts_for(
        snapshot, provider_id="yfinance", symbols=("SPY",), as_of=date(2026, 10, 23)
    )
    assert len(contexts) == 1
    assert contexts[0].listing == listing
    assert contexts[0].mapping_revision == snapshot.catalog_revision
    current = _t088_revise_catalog(catalog_release, "superseded")
    assert current.catalog_revision != snapshot.catalog_revision
    stale_contexts = authority.contexts_for(
        snapshot, provider_id="yfinance", symbols=("SPY",), as_of=date(2026, 10, 23)
    )
    assert stale_contexts == contexts


def test_price_cache_preserves_actual_retrieval_time_on_reuse(
    tmp_path: Path, catalog_release: Path
) -> None:
    entry, snapshot, listing = _t088_catalog(catalog_release)
    source = _RecordingPriceProvider()
    provider = _reviewed_price_provider(tmp_path, source, catalog_entry=entry)
    context = _price_request_context(listing=listing, mapping_revision=snapshot.catalog_revision)
    window = {"start": date(2026, 10, 23), "end": date(2026, 10, 23)}
    before = datetime.now(UTC)
    first = provider.fetch_daily_history(("SPY",), **window, context=(context,))["SPY"]
    after = datetime.now(UTC)
    second = provider.fetch_daily_history(("SPY",), **window, context=(context,))["SPY"]

    retrieved_at = first.attrs["retrieved_at"]
    assert isinstance(retrieved_at, datetime)
    assert before <= retrieved_at <= after
    assert second.attrs["retrieved_at"] == retrieved_at
    assert len(source.calls) == 1


def test_industry_median_cache_remains_available_after_revocation(
    monkeypatch: pytest.MonkeyPatch, catalog_release: Path
) -> None:
    from market_data.company_evidence import CompanyEvidenceFiles
    from market_leadership.application.consolidation_windows import clear_industry_range_cache
    from market_leadership.bootstrap import load_authorized_industry_medians
    from market_leadership.config import load_settings
    from tests.fixtures.catalogs.ui import configure_ui

    calls = configure_ui(monkeypatch, catalog_release)
    settings = load_settings()
    snapshot = CatalogReader().read(Path(settings.catalog_manifest_path))
    as_of = date(2026, 10, 23)
    scope = snapshot.scope_on("US", as_of)
    kwargs = {
        "scope": scope,
        "instrument_id": "test-stock-1",
        "as_of": as_of,
        "force_refresh": False,
    }
    clear_industry_range_cache()
    assert load_authorized_industry_medians(settings, snapshot, **kwargs) is not None
    assert load_authorized_industry_medians(settings, snapshot, **kwargs) is not None
    assert calls == [("TEST_STOCK_1",)]

    store = CompanyEvidenceFiles(Path(settings.company_evidence_root))
    store.save_source_assessment(
        replace(price_assessment(status="revoked"), fingerprint="d" * 64),
        expected_revision=price_assessment().fingerprint,
    )
    assert load_authorized_industry_medians(settings, snapshot, **kwargs) is not None
    assert calls == [("TEST_STOCK_1",)]
    clear_industry_range_cache()


def test_industry_median_cache_allows_unchanged_listing_from_previous_revision(
    monkeypatch: pytest.MonkeyPatch, catalog_release: Path
) -> None:
    from market_leadership.application.consolidation_windows import clear_industry_range_cache
    from market_leadership.bootstrap import load_authorized_industry_medians
    from market_leadership.config import load_settings
    from tests.fixtures.catalogs.ui import configure_ui

    calls = configure_ui(monkeypatch, catalog_release)
    settings = load_settings()
    snapshot = CatalogReader().read(Path(settings.catalog_manifest_path))
    as_of = date(2026, 10, 23)
    kwargs = {
        "scope": snapshot.scope_on("US", as_of),
        "instrument_id": "test-stock-1",
        "as_of": as_of,
        "force_refresh": False,
    }
    clear_industry_range_cache()
    assert load_authorized_industry_medians(settings, snapshot, **kwargs) is not None
    current = _t088_revise_catalog(catalog_release, "superseded")
    assert load_authorized_industry_medians(settings, snapshot, **kwargs) is not None
    assert load_authorized_industry_medians(settings, current, **kwargs) is not None
    assert calls == [("TEST_STOCK_1",), ("TEST_STOCK_1",)]
    clear_industry_range_cache()


def test_industry_medians_returned_when_permission_revoked_during_fetch(
    monkeypatch: pytest.MonkeyPatch, catalog_release: Path
) -> None:
    from market_data.company_evidence import CompanyEvidenceFiles
    from market_leadership.application.consolidation_windows import clear_industry_range_cache
    from market_leadership.bootstrap import load_authorized_industry_medians
    from market_leadership.config import load_settings
    from tests.fixtures.catalogs.ui import DailyProvider, configure_ui

    configure_ui(monkeypatch, catalog_release)
    settings = load_settings()
    snapshot = CatalogReader().read(Path(settings.catalog_manifest_path))
    as_of = date(2026, 10, 23)
    store = CompanyEvidenceFiles(Path(settings.company_evidence_root))

    calls: list[tuple[str, ...]] = []

    class RevokingProvider(DailyProvider):
        def fetch_daily_history(self, *args, **kwargs):
            result = super().fetch_daily_history(*args, **kwargs)
            store.save_source_assessment(
                replace(price_assessment(status="revoked"), fingerprint="d" * 64),
                expected_revision=price_assessment().fingerprint,
            )
            return result

    monkeypatch.setattr(
        "market_leadership.bootstrap.build_request_provider",
        lambda *args, **kwargs: RevokingProvider(calls),
    )
    clear_industry_range_cache()
    result = load_authorized_industry_medians(
        settings,
        snapshot,
        scope=snapshot.scope_on("US", as_of),
        instrument_id="test-stock-1",
        as_of=as_of,
        force_refresh=False,
    )
    assert result is not None
    assert calls == [("TEST_STOCK_1",)]
    assert store.load_source_assessment("yfinance", role="price").status == "revoked"
    clear_industry_range_cache()


def _t088_provider(
    entry: Path, cache: Path, source: _RecordingPriceProvider
) -> RequestedDailyHistoryProvider:
    capability = replace(_capability(), identifiers=None)
    providers = ConfiguredProviderCatalog(
        (source,), {"yfinance": (capability,)}, {"yfinance": 0}
    )
    service = RequestMarketData(
        providers,
        cache,
        utcnow=lambda: datetime(2026, 10, 23, 12, 0, tzinfo=UTC),
        source_assessments=_MutableAssessmentAuthority(price_assessment()),
        catalog_entry=entry,
    )
    return RequestedDailyHistoryProvider("yfinance", service)


def test_snapshot_build_uses_current_catalog_context_and_cache(
    tmp_path: Path, catalog_release: Path
) -> None:
    from market_leadership.application.build_snapshot import build_daily_history_snapshot
    from market_leadership.infrastructure.parquet_repository import ParquetSnapshotRepository

    entry, snapshot, listing = _t088_catalog(catalog_release)
    source = _RecordingPriceProvider()
    capability = replace(_capability(), identifiers=None)
    providers = ConfiguredProviderCatalog(
        (source,), {"yfinance": (capability,)}, {"yfinance": 0}
    )
    service = RequestMarketData(
        providers,
        tmp_path / "cache",
        utcnow=lambda: datetime(2026, 10, 23, 12, 0, tzinfo=UTC),
        source_assessments=_MutableAssessmentAuthority(price_assessment()),
        catalog_entry=entry,
    )
    context = _price_request_context(listing=listing, mapping_revision=snapshot.catalog_revision)
    repository = ParquetSnapshotRepository(tmp_path / "snapshots")
    kwargs = {
        "request_service": service,
        "repository": repository,
        "as_of": date(2026, 10, 23),
        "symbols": ("SPY",),
        "start": date(2026, 10, 23),
        "context": (context,),
    }

    build_daily_history_snapshot(snapshot_id="first", **kwargs)
    build_daily_history_snapshot(snapshot_id="cached", **kwargs)
    assert len(source.calls) == 1
    assert repository.reference("first").source_id == "yfinance"
    _t088_revise_catalog(catalog_release, "superseded")
    build_daily_history_snapshot(snapshot_id="stale", **kwargs)
    assert len(source.calls) == 1
    assert repository.reference("stale").source_id == "yfinance"


def test_snapshot_cli_resolves_reviewed_context(
    tmp_path: Path, catalog_release: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import sys

    import market_leadership.bootstrap as bootstrap
    import market_leadership.config as config
    from market_data.company_evidence import CompanyEvidenceFiles
    from market_leadership.application.build_snapshot import main
    from market_leadership.infrastructure.parquet_repository import ParquetSnapshotRepository

    entry, _, _ = _t088_catalog(catalog_release)
    evidence_root = tmp_path / "evidence"
    CompanyEvidenceFiles(evidence_root).save_source_assessment(
        price_assessment(), expected_revision=None
    )
    settings = replace(
        config.load_settings(),
        catalog_manifest_path=str(entry),
        company_evidence_root=str(evidence_root),
        source_cache_path=str(tmp_path / "cache"),
    )
    source = _RecordingPriceProvider()
    monkeypatch.setattr(config, "load_settings", lambda: settings)
    monkeypatch.setattr(bootstrap, "_build_provider_adapter", lambda *_args: source)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "build_snapshot",
            "--provider", "yfinance",
            "--as-of", "2026-10-23",
            "--start", "2026-10-23",
            "--symbols", "SPY",
            "--snapshot-id", "cli",
            "--output", str(tmp_path / "snapshots"),
        ],
    )
    main()

    assert len(source.calls) == 1
    assert source.calls[0][1][0].listing.listing_id == "test-etf-listing"
    repository = ParquetSnapshotRepository(tmp_path / "snapshots")
    assert repository.reference("cli").source_id == "yfinance"


def _t088_revise_catalog(manifest: Path, change: str) -> CatalogSnapshot:
    if change == "binding":
        edit_csv(
            manifest,
            "etf_listings",
            lambda rows: rows[0].update(ProviderSymbol="SPY.NEW"),
        )
    elif change == "missing_listing":
        edit_csv(
            manifest,
            "etf_listings",
            lambda rows: rows[0].update(ListingId="replacement-etf-listing"),
        )
        for role in ("sector_etfs", "industry_etfs", "benchmarks"):
            edit_csv(
                manifest,
                role,
                lambda rows: [
                    row.update(ListingId="replacement-etf-listing") for row in rows
                ],
            )
    elif change == "superseded":
        edit_csv(
            manifest,
            "hierarchy",
            lambda rows: rows[0].update(Name="Unrelated reviewed change"),
        )
    else:
        raise ValueError(f"Unknown synthetic catalog change: {change}")
    return CatalogReader().read(publish_entry(manifest))


@pytest.mark.parametrize("change", ["binding", "missing_listing", "superseded"])
def test_t088_synthetic_catalog_changes_are_valid_and_reviewed(
    catalog_release: Path, change: str
) -> None:
    _, original, listing = _t088_catalog(catalog_release)
    current = _t088_revise_catalog(catalog_release, change)

    assert current.catalog_revision != original.catalog_revision
    same_id = [item for item in current.listings if item.listing_id == listing.listing_id]
    if change == "binding":
        assert len(same_id) == 1 and same_id[0].provider_symbol == "SPY.NEW"
    elif change == "missing_listing":
        assert not same_id
    else:
        assert same_id == [listing]
        original_stock = next(
            row.listing
            for row in original.stocks
            if row.listing is not None and row.listing.listing_id == "test-listing-1"
        )
        current_stock = next(
            row.listing
            for row in current.stocks
            if row.listing is not None and row.listing.listing_id == "test-listing-1"
        )
        assert current_stock == original_stock


@pytest.mark.parametrize(
    "intent,force",
    [
        ("acquire", False),
        ("acquire", True),
        ("refresh", True),
        ("retry", True),
        ("diagnostic", True),
    ],
)
@pytest.mark.parametrize(
    "change",
    ["binding", "missing_listing", "fabricated", "missing", "unreadable", "invalid"],
)
def test_t088_current_catalog_rejects_stale_or_invalid_context_before_cache_and_source(
    tmp_path: Path,
    catalog_release: Path,
    monkeypatch: pytest.MonkeyPatch,
    change: str,
    intent: str,
    force: bool,
) -> None:
    entry, original, listing = _t088_catalog(catalog_release)
    source = _RecordingPriceProvider()
    cache = tmp_path / "price-cache"
    provider = _t088_provider(entry, cache, source)
    context = _price_request_context(listing=listing, mapping_revision=original.catalog_revision)
    window: _DateWindow = {"start": date(2026, 10, 23), "end": date(2026, 10, 23)}

    provider.fetch_daily_history(("SPY",), **window, context=(context,))
    assert len(source.calls) == 1
    assert list(cache.rglob("CURRENT")), "fixture must warm the actual disk cache"

    if change in ("binding", "missing_listing"):
        current = _t088_revise_catalog(catalog_release, change)
        context = replace(context, mapping_revision=current.catalog_revision)
    elif change == "fabricated":
        context = replace(context, listing=replace(listing, listing_id="fabricated-listing"))
    elif change == "missing":
        entry.unlink()
    elif change == "invalid":
        entry.write_text("{invalid catalog entry", encoding="utf-8")
    else:
        def unreadable(_reader: CatalogReader, _entry: Path) -> CatalogSnapshot:
            raise PermissionError("controlled catalog read denial")

        monkeypatch.setattr(CatalogReader, "read", unreadable)

    with pytest.raises((ValueError, PermissionError, OSError)):
        provider.fetch_daily_history(
            ("SPY",), **window, context=(context,), intent=intent, force=force
        )
    assert len(source.calls) == 1


@pytest.mark.parametrize(
    ("intent", "force"),
    [
        ("acquire", False),
        ("acquire", True),
        ("refresh", True),
        ("retry", True),
        ("diagnostic", True),
    ],
)
def test_t088_unchanged_listing_remains_usable_after_unrelated_revision(
    tmp_path: Path, catalog_release: Path, intent: str, force: bool
) -> None:
    entry, snapshot, listing = _t088_catalog(catalog_release)
    source = _RecordingPriceProvider()
    provider = _t088_provider(entry, tmp_path / "price-cache", source)
    context = _price_request_context(listing=listing, mapping_revision=snapshot.catalog_revision)
    window: _DateWindow = {"start": date(2026, 10, 23), "end": date(2026, 10, 23)}
    provider.fetch_daily_history(("SPY",), **window, context=(context,))
    current = _t088_revise_catalog(catalog_release, "superseded")
    assert current.catalog_revision != snapshot.catalog_revision

    result = provider.fetch_daily_history(
        ("SPY",), **window, context=(context,), intent=intent, force=force
    )

    assert result["SPY"].iloc[0]["close"] == 101.0
    assert len(source.calls) == (2 if force else 1)


def test_t088_new_current_request_can_acquire_after_unrelated_catalog_revision(
    tmp_path: Path, catalog_release: Path
) -> None:
    entry, original, listing = _t088_catalog(catalog_release)
    source = _RecordingPriceProvider()
    provider = _t088_provider(entry, tmp_path / "price-cache", source)
    old_context = _price_request_context(
        listing=listing, mapping_revision=original.catalog_revision
    )
    window: _DateWindow = {"start": date(2026, 10, 23), "end": date(2026, 10, 23)}

    provider.fetch_daily_history(("SPY",), **window, context=(old_context,))
    current = _t088_revise_catalog(catalog_release, "superseded")
    current_listing = next(
        item for item in current.listings if item.listing_id == listing.listing_id
    )
    assert current_listing == listing
    result = provider.fetch_daily_history(("SPY",), **window, context=(old_context,))
    assert result["SPY"].iloc[0]["close"] == 101.0
    assert len(source.calls) == 1

    new_context = _price_request_context(
        listing=current_listing, mapping_revision=current.catalog_revision
    )
    result = provider.fetch_daily_history(("SPY",), **window, context=(new_context,))
    assert result["SPY"].iloc[0]["close"] == 101.0
    assert len(source.calls) == 2


def test_t088_unrelated_revision_allows_old_revision_prices_for_unchanged_listings(
    tmp_path: Path, catalog_release: Path
) -> None:
    entry, original, etf = _t088_catalog(catalog_release)
    stock = next(
        row.listing
        for row in original.stocks
        if row.listing is not None and row.listing.listing_id == "test-listing-1"
    )
    source = _RecordingPriceProvider()
    provider = _t088_provider(entry, tmp_path / "price-cache", source)
    contexts = tuple(
        _price_request_context(listing=listing, mapping_revision=original.catalog_revision)
        for listing in (etf, stock)
    )
    symbols = ("SPY", "TEST_STOCK_1")
    window: _DateWindow = {"start": date(2026, 10, 23), "end": date(2026, 10, 23)}

    provider.fetch_daily_history(symbols, **window, context=contexts)
    assert len(source.calls) == 1
    current = _t088_revise_catalog(catalog_release, "superseded")
    assert next(item for item in current.listings if item.listing_id == etf.listing_id) == etf
    assert next(
        row.listing
        for row in current.stocks
        if row.listing is not None and row.listing.listing_id == stock.listing_id
    ) == stock
    for symbol, context in zip(symbols, contexts, strict=True):
        result = provider.fetch_daily_history((symbol,), **window, context=(context,))
        assert result[symbol].iloc[0]["close"] == 101.0
    assert len(source.calls) == 3
