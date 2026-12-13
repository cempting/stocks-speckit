from dataclasses import replace
from datetime import UTC, date, datetime
from pathlib import Path

import pandas as pd
import pytest

from market_data.catalog import CatalogReader
from market_data.company_evidence import CompanyEvidenceFiles
from market_data.domain.catalog import Scope
from market_leadership.application.ports import DataPointRequest, UserPriceRequestContext
from market_leadership.application.request_market_data import (
    PriceRequestAuthority,
    RequestMarketData,
)
from market_leadership.infrastructure.industry_etf_overrides import (
    IndustryEtfOverride,
    IndustryEtfOverrideStore,
)
from market_leadership.infrastructure.provider_catalog import ConfiguredProviderCatalog
from market_leadership.infrastructure.yfinance_provider import YFinanceProvider
from tests.fixtures.catalogs.ui import publish_entry

SCOPE = Scope("US", "TEST_CLASSIFICATION", "TEST_VERSION")


def test_override_store_persists_scoped_entries_and_rejects_bad_data(tmp_path: Path) -> None:
    path = tmp_path / "overrides.json"
    store = IndustryEtfOverrideStore(path)
    cloud = IndustryEtfOverride(SCOPE, "test-cloud", "XBI", date(2026, 1, 1))
    other_scope = Scope("US", "TEST_CLASSIFICATION", "OTHER_VERSION")
    other = IndustryEtfOverride(other_scope, "test-cloud", "XRT", date(2026, 1, 1))
    assert store.load() == ()
    store.set(cloud)
    store.set(other)
    assert set(IndustryEtfOverrideStore(path).load()) == {cloud, other}
    store.set(replace(cloud, symbol="XLK"))
    store.remove(other_scope, "test-cloud")
    assert store.load() == (replace(cloud, symbol="XLK"),)
    with pytest.raises(ValueError, match="ticker"):
        IndustryEtfOverride(SCOPE, "test-cloud", "../BAD", date(2026, 1, 1))
    path.write_text('{"version":1,"overrides":[],"version":1}')
    with pytest.raises(ValueError, match="Invalid industry ETF override file"):
        store.load()


def test_uncatalogued_etf_uses_saved_context_and_rechecks_after_removal(
    catalog_release: Path, tmp_path: Path
) -> None:
    entry_path = publish_entry(catalog_release)
    snapshot = CatalogReader().read(entry_path)
    store = IndustryEtfOverrideStore(tmp_path / "overrides.json")
    override = IndustryEtfOverride(SCOPE, "test-cloud", "XBI", date(2026, 10, 1))
    store.set(override)
    evidence = CompanyEvidenceFiles(tmp_path / "evidence")

    def now() -> datetime:
        return datetime(2026, 10, 26, 20, 0, tzinfo=UTC)

    authority = PriceRequestAuthority(
        entry_path, evidence, utcnow=now, overrides_path=store.path
    )
    with pytest.raises(ValueError, match="active verified listing"):
        authority.contexts_for(
            snapshot, provider_id="yfinance", symbols=("XBI",), as_of=date(2026, 10, 23)
        )
    with pytest.raises(ValueError, match="active verified listing"):
        authority.contexts_for(
            snapshot, provider_id="yfinance", symbols=("XBI",),
            as_of=date(2026, 9, 30), override_scope=SCOPE,
        )
    contexts = authority.contexts_for(
        snapshot, provider_id="yfinance", symbols=("XBI",),
        as_of=date(2026, 10, 23), override_scope=SCOPE,
    )
    assert isinstance(contexts[0], UserPriceRequestContext)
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
        catalog, tmp_path / "cache", catalog_entry=entry_path,
        source_assessments=evidence, utcnow=now, overrides_path=store.path,
    )
    request = DataPointRequest(
        data_point="daily_history", market_id="US", identifiers=("XBI",),
        frequency="1d", start=date(2026, 10, 1), end=date(2026, 10, 23),
        currency="USD", return_basis="adjusted",
    )
    result = service.execute(request, context=contexts)
    assert not result.data["XBI"].empty
    service.execute(request, context=contexts)
    assert calls == [("XBI",)]
    store.remove(SCOPE, "test-cloud")
    with pytest.raises(ValueError, match="Current user-set industry ETF context"):
        service.execute(request, context=contexts)
    assert calls == [("XBI",)]
