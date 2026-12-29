from dataclasses import replace
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from market_data.company_evidence import CompanyEvidenceFiles
from market_data.domain.fundamentals import FinancialQuarter, FundamentalBundle
from market_leadership.application.load_company_evidence import CompanyEvidenceLoadResult
from market_leadership.config import load_settings
from market_leadership.ui.cache import load_catalog_snapshot
from market_leadership.ui.components.fundamental_sorting import (
    load_sort_value,
    sort_value_from_evidence,
    validate_sort_value,
)
from tests.company_evidence_helpers import financial_assessment, verified_association
from tests.fixtures.catalogs.ui import publish_entry
from tests.membership_helpers import build_v2_release, membership_fixture


@pytest.mark.parametrize("revoke_during_fetch", [False, True])
def test_sort_acquisition_fences_permissions_and_publishes_only_valid_evidence(
    catalog_release: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    revoke_during_fetch: bool,
) -> None:
    manifest = publish_entry(
        build_v2_release(
            catalog_release, tmp_path / "catalog-v2", membership_fixture(deep_levels=4)
        )
    )
    catalog = load_catalog_snapshot(manifest)
    today = datetime.now(UTC).date()
    scope = catalog.scope_on("US", today)
    member = next(
        item for item in catalog.members(scope, "industry-a", today)
        if item.instrument_id == "share-class-a"
    )
    assert member.listing is not None
    association = verified_association(
        instrument_id=member.instrument_id,
        listing_id=member.listing.listing_id,
        provider_symbol=member.listing.provider_symbol or "",
        exchange=member.listing.exchange or "",
        catalog_revision=catalog.catalog_revision,
    )
    association = replace(
        association, state="unresolved", identity_evidence=None,
        reason="Awaiting the selected provider profile",
    )
    assessment = financial_assessment()
    approved = replace(
        assessment, allowed_uses=(*assessment.allowed_uses, "derived_use"), fingerprint="b" * 64
    )
    revoked = replace(approved, status="revoked", allowed_uses=(), fingerprint="c" * 64)
    store = CompanyEvidenceFiles(tmp_path / "evidence")
    store.save_association(association, expected_revision=None)
    store.save_source_assessment(approved, expected_revision=None)
    settings = replace(
        load_settings(), catalog_manifest_path=str(manifest),
        company_evidence_root=str(tmp_path / "evidence"),
    )
    calls: list[str] = []

    def fetch(request, **_kwargs):
        calls.append(request.symbol)
        if revoke_during_fetch:
            store.save_source_assessment(revoked, expected_revision=approved.fingerprint)
        return FundamentalBundle(
            symbol=request.symbol, provider_id="yfinance", fetched_at=datetime.now(UTC),
            currency="USD", trading_currency="USD",
            income=(
                FinancialQuarter(
                    date(2025, 12, 31),
                    (("revenue", 200.0), ("gross_profit", 100.0),
                     ("operating_income", 30.0), ("net_income", 20.0)),
                ),
                FinancialQuarter(date(2025, 9, 30), (("revenue", 170.0),)),
                FinancialQuarter(date(2025, 6, 30), (("revenue", 150.0),)),
                FinancialQuarter(date(2025, 3, 31), (("revenue", 130.0),)),
                FinancialQuarter(date(2024, 12, 31), (("revenue", 100.0),)),
            ),
            cash=(
                FinancialQuarter(
                    date(2025, 12, 31),
                    (("ocf", 30.0), ("capex", -5.0), ("fcf", 25.0)),
                ),
            ),
            balance=(), profile_state="available", profile_domain="issuer.example",
            market_cap=1_200_000_000.0, market_cap_as_of=today,
        )

    monkeypatch.setattr("market_leadership.bootstrap.load_company_financial_bundle", fetch)
    with pytest.raises(PermissionError, match="scoring rights"):
        load_sort_value(
            member, snapshot=catalog, settings=settings, assessment=assessment, as_of=today
        )
    assert calls == []

    if revoke_during_fetch:
        with pytest.raises(PermissionError, match="permissions changed"):
            load_sort_value(
                member, snapshot=catalog, settings=settings, assessment=approved, as_of=today
            )
        assert store.latest_snapshot_reference(association.association_id, "financial") is None
        assert len(calls) == 1
        return

    value = load_sort_value(
        member, snapshot=catalog, settings=settings, assessment=approved, as_of=today
    )
    assert value.market_cap == 1_200_000_000.0
    assert value.quality is not None
    assert value.growth is not None
    assert value.cash_flow is not None
    assert len(calls) == 1
    snapshot = store.load_latest_snapshot(association.association_id, "financial")
    assert snapshot is not None
    assert snapshot.outcome.verified_association is not None
    for changed_cap in (
        {"currency": "EUR"},
        {"period_end": date(2025, 1, 1)},
    ):
        observations = tuple(
            replace(item, **changed_cap) if item.metric_key == "market_capitalization" else item
            for item in snapshot.outcome.observations
        )
        altered = CompanyEvidenceLoadResult(
            snapshot.outcome.verified_association,
            replace(snapshot.outcome, observations=observations),
            snapshot,
        )
        assert sort_value_from_evidence(altered, as_of=today).market_cap is None
    validate_sort_value(
        value, member, snapshot=catalog, settings=settings, assessment=approved, as_of=today
    )
    store.save_source_assessment(revoked, expected_revision=approved.fingerprint)
    with pytest.raises(PermissionError, match="permissions changed"):
        validate_sort_value(
            value, member, snapshot=catalog, settings=settings, assessment=approved, as_of=today
        )
