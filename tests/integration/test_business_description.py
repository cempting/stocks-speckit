from dataclasses import replace
from datetime import UTC, date, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from market_data.company_evidence import CompanyEvidenceFiles
from market_data.domain.catalog import Listing, Period
from market_leadership.config import load_settings
from market_leadership.infrastructure.yfinance_fundamentals import (
    BusinessProfile,
    read_business_profile,
)
from market_leadership.ui.cache import load_catalog_snapshot
from market_leadership.ui.components.business_description import (
    _cached_business_profile,
    load_business_profile,
)
from market_leadership.ui.components.stock_resources import (
    render_stock_resources,
    stock_resource_links,
)
from tests.company_evidence_helpers import financial_assessment, verified_association
from tests.fixtures.catalogs.ui import publish_entry
from tests.membership_helpers import build_v2_release, membership_fixture


def test_provider_profile_requires_matching_symbol_and_description() -> None:
    def factory(symbol):
        return SimpleNamespace(
            info={
                "symbol": symbol,
                "website": "https://issuer.example",
                "longBusinessSummary": "  A synthetic business.  ",
            }
        )

    profile = read_business_profile("FIXTURE", retry_limit=0, factory=factory)
    assert profile.description == "A synthetic business."
    assert profile.domain == "issuer.example"
    with pytest.raises(ValueError, match="selected symbol"):
        read_business_profile(
            "FIXTURE", retry_limit=0, factory=lambda _: SimpleNamespace(info={"symbol": "OTHER"})
        )
    with pytest.raises(ValueError, match="no usable business description"):
        read_business_profile(
            "FIXTURE",
            retry_limit=0,
            factory=lambda _: SimpleNamespace(
                info={"symbol": "FIXTURE", "longBusinessSummary": " "}
            ),
        )


def test_business_description_fences_rights_identity_and_cached_results(
    monkeypatch: pytest.MonkeyPatch, catalog_release: Path, tmp_path: Path
) -> None:
    _cached_business_profile.clear()
    manifest = publish_entry(
        build_v2_release(
            catalog_release, tmp_path / "catalog-v2", membership_fixture(deep_levels=4)
        )
    )
    snapshot = load_catalog_snapshot(manifest)
    today = datetime.now(UTC).date()
    selected_date = date(2025, 6, 1)
    selection = snapshot.listing_for_instrument(
        "US", "share-class-a", today, listing_id="listing-a-primary"
    )
    listing = selection.listing
    assert listing is not None
    association = verified_association(
        instrument_id=listing.instrument_id,
        listing_id=listing.listing_id,
        provider_symbol=listing.provider_symbol or "",
        exchange=listing.exchange or "",
        catalog_revision=snapshot.catalog_revision,
    )
    store = CompanyEvidenceFiles(tmp_path / "evidence")
    store.save_association(association, expected_revision=None)
    denied = financial_assessment()
    store.save_source_assessment(denied, expected_revision=None)
    settings = replace(
        load_settings(),
        catalog_manifest_path=str(manifest),
        company_evidence_root=str(tmp_path / "evidence"),
    )
    calls: list[str] = []
    domain = "issuer.example"

    def fetch(symbol, *, retry_limit):
        calls.append(symbol)
        return BusinessProfile(
            symbol, "Synthetic company activities.", datetime.now(UTC), None, None, domain
        )

    monkeypatch.setattr(
        "market_leadership.ui.components.business_description.read_business_profile", fetch
    )
    with pytest.raises(PermissionError, match="business-description"):
        load_business_profile(
            snapshot, settings, listing=listing, region_id="US", as_of=selected_date
        )
    assert not calls

    approved = replace(
        denied,
        allowed_uses=(*denied.allowed_uses, "raw_retention"),
        structured_capabilities=("business-description",),
        fingerprint="b" * 64,
    )
    store.save_source_assessment(approved, expected_revision=denied.fingerprint)
    domain = "other.example"
    with pytest.raises(ValueError, match="conflicts"):
        load_business_profile(
            snapshot, settings, listing=listing, region_id="US", as_of=selected_date
        )
    domain = "issuer.example"
    profile = load_business_profile(
        snapshot, settings, listing=listing, region_id="US", as_of=selected_date
    )
    assert profile.description == "Synthetic company activities."
    assert len(calls) == 2
    load_business_profile(
        snapshot, settings, listing=listing, region_id="US", as_of=selected_date
    )
    assert len(calls) == 2

    revoked = replace(approved, status="revoked", allowed_uses=(), fingerprint="c" * 64)
    store.save_source_assessment(revoked, expected_revision=approved.fingerprint)
    with pytest.raises(PermissionError, match="business-description"):
        load_business_profile(
            snapshot, settings, listing=listing, region_id="US", as_of=selected_date
        )
    assert len(calls) == 2

    approved_again = replace(approved, fingerprint="d" * 64)
    store.save_source_assessment(approved_again, expected_revision=revoked.fingerprint)
    revoked_again = replace(revoked, fingerprint="e" * 64)

    def revoke_during_fetch(symbol, *, retry_limit):
        result = fetch(symbol, retry_limit=retry_limit)
        store.save_source_assessment(revoked_again, expected_revision=approved_again.fingerprint)
        return result

    monkeypatch.setattr(
        "market_leadership.ui.components.business_description.read_business_profile",
        revoke_during_fetch,
    )
    with pytest.raises(ValueError, match="source review changed"):
        load_business_profile(
            snapshot, settings, listing=listing, region_id="US", as_of=selected_date
        )
    store.save_source_assessment(approved_again, expected_revision=revoked_again.fingerprint)
    monkeypatch.setattr(
        "market_leadership.ui.components.business_description.read_business_profile", fetch
    )
    load_business_profile(snapshot, settings, listing=listing, region_id="US", as_of=selected_date)
    assert len(calls) == 4


def test_external_links_use_only_unambiguous_listing_symbols(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    listing = Listing(
        listing_id="listing-a",
        instrument_id="instrument-a",
        region_id="US",
        instrument_type="stock",
        ticker="AAPL",
        provider_symbol="AAPL",
        name="Synthetic",
        exchange="NASDAQ",
        currency="USD",
        is_primary=True,
        resolution_state="verified",
        period=Period(date(2020, 1, 1)),
        source_id="fixture",
        approval_reference="reviewed",
    )
    assert dict(stock_resource_links(listing)) == {
        "Yahoo Finance": "https://finance.yahoo.com/quote/AAPL/",
        "TradingView": "https://www.tradingview.com/symbols/NASDAQ-AAPL/",
        "Finviz": "https://finviz.com/quote.ashx?t=AAPL",
        "Winston Daily": "https://winstondaily.com/stocks/AAPL",
    }
    gravity = replace(listing, ticker="GRVY", provider_symbol="GRVY")
    assert dict(stock_resource_links(gravity))["Winston Daily"] == (
        "https://winstondaily.com/stocks/GRVY"
    )
    canadian = replace(listing, region_id="CA", ticker="ABC", provider_symbol="ABC.TO")
    assert list(dict(stock_resource_links(canadian))) == ["Yahoo Finance"]
    assert stock_resource_links(replace(listing, provider_symbol="../escape")) == ()
    rendered: list[tuple[str, str]] = []
    monkeypatch.setattr(
        "market_leadership.ui.components.stock_resources.st.link_button",
        lambda label, url: rendered.append((label, url)),
    )
    render_stock_resources(listing)
    assert dict(rendered)["SEC EDGAR: Forms 4 and 13F"] == "https://www.sec.gov/edgar/search/"
    assert dict(rendered)["House financial disclosures"] == (
        "https://disclosures-clerk.house.gov/FinancialDisclosure"
    )
    assert "Senate financial disclosures" in dict(rendered)
    assert dict(rendered)["Quiver congressional trading"] == (
        "https://www.quiverquant.com/congresstrading/stock/AAPL"
    )
    rendered.clear()
    render_stock_resources(replace(listing, provider_symbol="AAPL.MX"))
    assert "Winston Daily" not in dict(rendered)
    assert dict(rendered)["Quiver congressional trading"] == (
        "https://www.quiverquant.com/congresstrading/"
    )
    rendered.clear()
    render_stock_resources(canadian)
    assert "House financial disclosures" not in dict(rendered)
