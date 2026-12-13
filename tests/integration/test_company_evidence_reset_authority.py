from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, date, datetime
from pathlib import Path
from threading import Barrier

import pandas as pd
import pytest

from market_data.catalog import CatalogReader
from market_data.company_evidence import (
    CompanyEvidenceFiles,
    CompanyEvidenceStoreError,
    RevisionConflictError,
)
from market_data.domain.company_evidence import company_association_id
from market_leadership.application.ports import DataPointRequest
from market_leadership.application.request_market_data import (
    PriceRequestAuthority,
    RequestMarketData,
)
from market_leadership.infrastructure.provider_catalog import ConfiguredProviderCatalog
from market_leadership.infrastructure.yfinance_provider import YFinanceProvider
from tests.company_evidence_helpers import price_assessment, verified_association
from tests.fixtures.catalogs.ui import publish_entry


def test_shared_binding_store_rejects_duplicate_active_listings(tmp_path: Path) -> None:
    store = CompanyEvidenceFiles(tmp_path / "evidence")
    first = verified_association()
    later_start = date(2021, 1, 1)
    second = replace(
        first,
        association_id=company_association_id(
            instrument_id=first.instrument_id,
            listing_id=first.listing_id,
            source_id=first.provider_id,
            effective_from=later_start,
            effective_to=None,
        ),
        effective_from=later_start,
    )
    store.save_association(first, expected_revision=None)
    store.save_association(second, expected_revision=None)

    with pytest.raises(CompanyEvidenceStoreError, match="Multiple active issuer bindings"):
        store.find_active_association(
            instrument_id=first.instrument_id,
            listing_id=first.listing_id,
            provider_id=first.provider_id,
            as_of=date(2026, 1, 2),
        )


def test_shared_binding_store_rejects_one_of_two_concurrent_stale_writes(
    tmp_path: Path,
) -> None:
    root = tmp_path / "evidence"
    original = verified_association()
    revision = CompanyEvidenceFiles(root).save_association(original, expected_revision=None)
    barrier = Barrier(2)

    def update(reference: str) -> str:
        store = CompanyEvidenceFiles(root)
        candidate = replace(original, binding_reference=reference)
        barrier.wait(timeout=5)
        try:
            return store.save_association(candidate, expected_revision=revision)
        except RevisionConflictError:
            return "revision-conflict"

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(update, ("reference-a", "reference-b")))

    assert results.count("revision-conflict") == 1
    persisted = CompanyEvidenceFiles(root).load_association(original.association_id)
    assert persisted.binding_reference in {"reference-a", "reference-b"}


def test_price_assessment_remains_available_without_company_approval(tmp_path: Path) -> None:
    store = CompanyEvidenceFiles(tmp_path / "evidence")
    price = price_assessment()
    store.save_source_assessment(price, expected_revision=None)

    assert store.load_source_assessment(price.source_id, role="price") == price
    with pytest.raises(CompanyEvidenceStoreError):
        store.load_source_assessment(price.source_id, role="financial")


def test_price_context_and_cache_without_source_assessment(
    catalog_release: Path, tmp_path: Path
) -> None:
    entry = publish_entry(catalog_release)
    snapshot = CatalogReader().read(entry)
    store = CompanyEvidenceFiles(tmp_path / "authority")

    def now() -> datetime:
        return datetime(2026, 10, 26, 20, 0, tzinfo=UTC)

    authority = PriceRequestAuthority(entry, store, utcnow=now)
    context = authority.contexts_for(
        snapshot, provider_id="yfinance", symbols=("TEST_ETF",), as_of=date(2026, 10, 23)
    )
    assert len(context) == 1
    assert context[0].listing.provider_symbol == "TEST_ETF"
    assert context[0].assessment is None
    with pytest.raises(ValueError, match="current verified listing"):
        authority.validate(
            provider_id="yfinance",
            symbols=("OTHER",),
            contexts=context,
        )
    with pytest.raises(ValueError, match="Exactly one active verified listing"):
        authority.contexts_for(
            snapshot, provider_id="yfinance", symbols=("OTHER",), as_of=date(2026, 10, 23)
        )

    calls: list[tuple[str, ...]] = []

    def download(*, tickers: list[str], **_kwargs: object) -> pd.DataFrame:
        calls.append(tuple(tickers))
        return pd.DataFrame(
            {"Close": [100.0], "Volume": [1000]},
            index=pd.DatetimeIndex(["2026-10-23"]),
        )

    provider = YFinanceProvider(downloader=download, retry_limit=0)
    catalog = ConfiguredProviderCatalog((provider,), {"yfinance": provider.capabilities()}, {})
    service = RequestMarketData(
        catalog,
        tmp_path / "cache",
        catalog_entry=entry,
        source_assessments=store,
        utcnow=now,
    )
    request = DataPointRequest(
        data_point="daily_history",
        market_id="US",
        identifiers=("TEST_ETF",),
        frequency="1d",
        start=date(2026, 10, 1),
        end=date(2026, 10, 23),
        currency="USD",
        return_basis="adjusted",
    )
    first = service.execute(request, context=context)
    second = service.execute(request, context=context)
    assert first.data["TEST_ETF"].equals(second.data["TEST_ETF"])
    assert calls == [("TEST_ETF",)]

    reviewed_context = (replace(context[0], assessment=price_assessment()),)
    service.execute(request, context=reviewed_context)
    assert calls == [("TEST_ETF",), ("TEST_ETF",)]


def test_price_acquisition_and_cache_ignore_revocation_and_rollback(
    catalog_release: Path, tmp_path: Path
) -> None:
    entry = publish_entry(catalog_release)
    snapshot = CatalogReader().read(entry)
    store = CompanyEvidenceFiles(tmp_path / "authority")
    approved = price_assessment()
    revision = store.save_source_assessment(approved, expected_revision=None)
    def now() -> datetime:
        return datetime(2026, 10, 26, 20, 0, tzinfo=UTC)

    authority = PriceRequestAuthority(entry, store, utcnow=now)
    context = authority.contexts_for(
        snapshot, provider_id="yfinance", symbols=("TEST_ETF",), as_of=date(2026, 10, 23)
    )
    calls: list[tuple[str, ...]] = []

    def download(*, tickers: list[str], **_kwargs: object) -> pd.DataFrame:
        calls.append(tuple(tickers))
        return pd.DataFrame(
            {"Close": [100.0], "Volume": [1000]},
            index=pd.DatetimeIndex(["2026-10-23"]),
        )

    provider = YFinanceProvider(downloader=download, retry_limit=0)
    catalog = ConfiguredProviderCatalog(
        (provider,), {"yfinance": provider.capabilities()}, {}
    )
    service = RequestMarketData(
        catalog,
        tmp_path / "cache",
        catalog_entry=entry,
        source_assessments=store,
        utcnow=now,
    )
    request = DataPointRequest(
        data_point="daily_history",
        market_id="US",
        identifiers=("TEST_ETF",),
        frequency="1d",
        start=date(2026, 10, 1),
        end=date(2026, 10, 23),
        currency="USD",
        return_basis="adjusted",
    )
    revoked = replace(approved, status="revoked", allowed_uses=(), fingerprint="d" * 64)
    revoked_revision = store.save_source_assessment(revoked, expected_revision=revision)
    first = service.execute(request, context=context)
    assert calls == [("TEST_ETF",)]

    revision = store.save_source_assessment(approved, expected_revision=revoked_revision)
    second = service.execute(request, context=context)
    assert first.data["TEST_ETF"].equals(second.data["TEST_ETF"])
    assert calls == [("TEST_ETF",)]

    revoked_revision = store.save_source_assessment(revoked, expected_revision=revision)
    revoked_result = service.execute(request, context=context)
    assert first.data["TEST_ETF"].equals(revoked_result.data["TEST_ETF"])
    assert calls == [("TEST_ETF",)]
    forced = service.execute(request, context=context, force=True)
    assert first.data["TEST_ETF"].equals(forced.data["TEST_ETF"])
    assert calls == [("TEST_ETF",), ("TEST_ETF",)]

    store.save_source_assessment(approved, expected_revision=revoked_revision)
    restored = service.execute(request, context=context)
    assert first.data["TEST_ETF"].equals(restored.data["TEST_ETF"])
    assert calls == [("TEST_ETF",), ("TEST_ETF",)]
