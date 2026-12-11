from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from market_data.catalog import CatalogSnapshot, load_release
from market_data.domain.company_evidence import IndependentIssuerReference
from market_data.domain.company_evidence_reset import SelectedCompanyContext
from market_leadership.application.company_evidence_reset import (
    ProviderIdentity,
    review_company_identity,
)

IdentityFixture = tuple[CatalogSnapshot, SelectedCompanyContext, IndependentIssuerReference]


@pytest.fixture
def identity_context(
    catalog_release: Path,
) -> IdentityFixture:
    snapshot = load_release(catalog_release)
    row = next(
        row for row in snapshot.stocks
        if row.instrument_id == "test-stock-1" and row.listing is not None
        and row.listing.active_on(date(2026, 1, 2))
    )
    listing = row.listing
    assert listing is not None and listing.provider_symbol is not None
    context = SelectedCompanyContext(
        instrument_id=listing.instrument_id,
        listing_id=listing.listing_id,
        company_id=None,
        provider_id="yfinance",
        provider_symbol=listing.provider_symbol,
        catalog_revision=snapshot.catalog_revision,
        mapping_revision=snapshot.catalog_revision,
        association_revision="reference-revision",
        as_of=date(2026, 1, 2),
        detail_generation=0,
    )
    reference = IndependentIssuerReference(
        reference_id="ref-a", instrument_id=listing.instrument_id, listing_id=listing.listing_id,
        issuer_identity="issuer-a", company_id=None, source_id="regulator",
        source_location="https://regulator.example/issuer-a",
        authority_reason="Regulator filing links this issuer and listing",
        observed_on=date(2026, 1, 1), effective_from=date(2020, 1, 1),
        effective_to=date(2027, 12, 31), regulator_id="0000000001",
        verified_domain="issuer.example", domain_verification_reference="issuer filing",
        fingerprint="a" * 64,
    )
    return snapshot, context, reference


def test_automatic_match_and_statement_continuity(identity_context: IdentityFixture) -> None:
    snapshot, context, reference = identity_context
    outcome = review_company_identity(
        snapshot, context, reference,
        lambda _provider, _symbol: ProviderIdentity("0000000001", None, "b" * 64),
        reviewed_on=date(2026, 1, 2),
    )
    assert outcome.state == "confirmed"
    assert outcome.decision is not None
    assert outcome.decision.method == "automatic"
    assert outcome.decision.company_id is None
    assert outcome.decision.covers(date(2026, 1, 2))
    assert not outcome.decision.covers(date(2019, 1, 1))


def test_domain_match_needs_independent_domain_evidence(identity_context: IdentityFixture) -> None:
    snapshot, context, reference = identity_context
    result = review_company_identity(
        snapshot, context, replace(reference, regulator_id=None),
        lambda _provider, _symbol: ProviderIdentity(None, "ISSUER.EXAMPLE.", "b" * 64),
        reviewed_on=date(2026, 1, 2),
    )
    assert result.state == "confirmed"
    assert result.decision is not None
    assert result.decision.method == "automatic"
    unsupported = replace(
        reference, regulator_id=None, verified_domain=None, domain_verification_reference=None
    )
    result = review_company_identity(
        snapshot, context, unsupported,
        lambda _provider, _symbol: ProviderIdentity(None, "issuer.example", "b" * 64),
        reviewed_on=date(2026, 1, 2),
    )
    assert result.state == "review"
    assert result.decision is None


@pytest.mark.parametrize(
    ("regulator", "domain"),
    [(None, None), ("0000000001", None), (None, "issuer.example"),
     ("0000000001", "issuer.example")],
)
def test_review_can_confirm_inspected_nonconflicting_provider_response(
    identity_context: IdentityFixture, regulator: str | None, domain: str | None,
) -> None:
    snapshot, context, reference = identity_context
    outcome = review_company_identity(
        snapshot, context, reference,
        lambda _provider, _symbol: ProviderIdentity(regulator, domain, "b" * 64),
        reviewed_on=date(2026, 1, 2), reviewer="developer",
    )
    assert outcome.state == "confirmed"
    assert outcome.decision is not None
    assert outcome.decision.method == "developer_confirmed"
    assert outcome.decision.reviewer == "developer"


def test_conflicts_cannot_be_overridden(identity_context: IdentityFixture) -> None:
    snapshot, context, reference = identity_context
    outcome = review_company_identity(
        snapshot, context, reference,
        lambda _provider, _symbol: ProviderIdentity("0000000001", "other.example", "b" * 64),
        reviewed_on=date(2026, 1, 2), reviewer="developer",
    )
    assert outcome.state == "conflict"
    assert outcome.decision is None


def test_invalid_context_never_calls_provider(identity_context: IdentityFixture) -> None:
    snapshot, context, reference = identity_context
    calls: list[str] = []

    def lookup(_provider: str, symbol: str) -> ProviderIdentity | None:
        calls.append(symbol)
        return None

    for candidate in (
        None,
        replace(reference, listing_id="another-listing"),
        replace(reference, source_id="yfinance"),
        replace(reference, effective_to=date(2021, 1, 1)),
    ):
        outcome = review_company_identity(
            snapshot, context, candidate, lookup, reviewed_on=date(2026, 1, 2),
        )
        assert outcome.state != "confirmed"
    outcome = review_company_identity(
        snapshot, replace(context, catalog_revision="invalid"), reference,
        lookup, reviewed_on=date(2026, 1, 2),
    )
    assert outcome.state != "confirmed"
    outcome = review_company_identity(
        snapshot, replace(context, instrument_id="different-issuer"), reference,
        lookup, reviewed_on=date(2026, 1, 2),
    )
    assert outcome.state != "confirmed"
    outcome = review_company_identity(
        snapshot, replace(context, provider_symbol="REUSED"), reference,
        lookup, reviewed_on=date(2026, 1, 2),
    )
    assert outcome.state != "confirmed"
    outcome = review_company_identity(
        snapshot, context, reference, lookup, reviewed_on=date(2028, 1, 2),
    )
    assert outcome.state != "confirmed"
    assert not calls


def test_failed_provider_response_is_not_absent_fields(identity_context: IdentityFixture) -> None:
    snapshot, context, reference = identity_context
    outcome = review_company_identity(
        snapshot, context, reference, lambda _provider, _symbol: None,
        reviewed_on=date(2026, 1, 2), reviewer="developer",
    )
    assert outcome.state == "review"
    assert outcome.decision is None


def test_blank_reviewer_is_not_silently_recorded_as_automatic(
    identity_context: IdentityFixture,
) -> None:
    snapshot, context, reference = identity_context
    result = review_company_identity(
        snapshot, context, reference,
        lambda _provider, _symbol: ProviderIdentity("0000000001", None, "b" * 64),
        reviewed_on=date(2026, 1, 2), reviewer=" ",
    )
    assert result.state == "review"
    assert result.decision is None
