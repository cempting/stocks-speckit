from dataclasses import replace
from datetime import date

import pytest

from market_data.domain.company_evidence import (
    IndependentIssuerReference,
    IssuerMatchDecision,
    company_association_id,
    verify_company_association,
)
from tests.company_evidence_helpers import verified_association


@pytest.fixture
def independent_reference() -> IndependentIssuerReference:
    return IndependentIssuerReference(
        reference_id="reference-a",
        instrument_id="instrument-a",
        listing_id="listing-a",
        issuer_identity="issuer-a",
        company_id=None,
        source_id="regulator",
        source_location="https://regulator.example/issuer-a",
        authority_reason="Regulator filing links the issuer to this listing",
        observed_on=date(2025, 1, 1),
        effective_from=date(2020, 1, 1),
        effective_to=date(2026, 12, 31),
        regulator_id="0000000001",
        verified_domain="issuer.example",
        domain_verification_reference="independent issuer filing",
        fingerprint="a" * 64,
    )


@pytest.fixture
def match_decision() -> IssuerMatchDecision:
    return IssuerMatchDecision(
        instrument_id="instrument-a",
        listing_id="listing-a",
        provider_id="yfinance",
        provider_symbol="SYNTHA",
        company_id=None,
        catalog_revision="b" * 64,
        mapping_revision="c" * 64,
        reference_id="reference-a",
        reference_fingerprint="a" * 64,
        provider_fingerprint="d" * 64,
        effective_from=date(2020, 1, 1),
        effective_to=date(2026, 12, 31),
        method="automatic",
        decided_on=date(2026, 1, 1),
    )


def test_independent_reference_requires_provenance_and_verified_domain(
    independent_reference: IndependentIssuerReference,
) -> None:
    with pytest.raises(ValueError, match="authority"):
        replace(independent_reference, authority_reason="")
    with pytest.raises(ValueError, match="domain"):
        replace(independent_reference, domain_verification_reference=None)
    with pytest.raises(ValueError, match="fingerprint"):
        replace(independent_reference, fingerprint="invalid")
    with pytest.raises(ValueError, match="effective"):
        replace(independent_reference, effective_to=date(2019, 12, 31))
    with pytest.raises(ValueError, match="domain"):
        replace(independent_reference, verified_domain="https://issuer.example")


def test_reference_and_decision_enforce_statement_continuity(
    independent_reference: IndependentIssuerReference, match_decision: IssuerMatchDecision
) -> None:
    for record in (independent_reference, match_decision):
        assert record.covers(date(2020, 1, 1))
        assert record.covers(date(2026, 12, 31))
        assert not record.covers(date(2019, 12, 31))
        assert not record.covers(date(2027, 1, 1))
    assert match_decision.company_id is None
    assert match_decision.covers_period(date(2020, 1, 1), date(2026, 12, 31))
    assert not match_decision.covers_period(date(2019, 12, 31), date(2020, 3, 31))
    assert not match_decision.covers_period(date(2026, 1, 1), date(2025, 1, 1))


def test_match_decision_requires_review_and_evidence_provenance(
    match_decision: IssuerMatchDecision,
) -> None:
    with pytest.raises(ValueError, match="reviewer"):
        replace(match_decision, method="developer_confirmed")
    with pytest.raises(ValueError, match="provider_fingerprint"):
        replace(match_decision, provider_fingerprint="")
    with pytest.raises(ValueError, match="effective"):
        replace(match_decision, effective_to=date(2019, 1, 1))


@pytest.mark.parametrize(
    ("binding_cik", "binding_domain", "profile_cik", "profile_domain"),
    [
        ("0000000001", None, "0000000001", None),
        (None, "issuer.example", None, "issuer.example"),
    ],
)
def test_shared_binding_accepts_matching_regulator_id_or_domain(
    binding_cik: str | None,
    binding_domain: str | None,
    profile_cik: str | None,
    profile_domain: str | None,
) -> None:
    association = replace(
        verified_association(),
        cik=binding_cik,
        issuer_domain=binding_domain,
        state="unresolved",
        identity_evidence=None,
    )

    result = verify_company_association(
        association,
        as_of=date(2026, 1, 2),
        profile_issuer_key=None,
        profile_cik=profile_cik,
        profile_domain=profile_domain,
        profile_evidence_reference="synthetic-profile",
    )

    assert result.state == "verified"
    assert result.company_id is None


def test_shared_binding_does_not_override_conflicting_provider_evidence() -> None:
    association = replace(
        verified_association(),
        cik="0000000001",
        state="unresolved",
        identity_evidence=None,
    )

    result = verify_company_association(
        association,
        as_of=date(2026, 1, 2),
        profile_issuer_key=None,
        profile_cik="0000000001",
        profile_domain="other.example",
        profile_evidence_reference="synthetic-profile",
    )

    assert result.state == "mismatch"


def test_ticker_alone_does_not_confirm_a_shared_binding() -> None:
    association = replace(
        verified_association(),
        issuer_key=None,
        issuer_domain=None,
        state="unresolved",
        identity_evidence=None,
    )

    result = verify_company_association(
        association,
        as_of=date(2026, 1, 2),
        profile_issuer_key=None,
        profile_cik=None,
        profile_domain=None,
        profile_evidence_reference="synthetic-profile",
    )

    assert result.state == "unresolved"
    assert result.reason


@pytest.mark.parametrize(
    ("instrument_id", "listing_id"),
    [("instrument-b", "listing-a"), ("instrument-a", "listing-b")],
)
def test_shared_binding_identity_includes_exact_instrument_and_listing(
    instrument_id: str, listing_id: str
) -> None:
    association = verified_association()

    other_id = company_association_id(
        instrument_id=instrument_id,
        listing_id=listing_id,
        source_id=association.provider_id,
        effective_from=association.effective_from,
        effective_to=association.effective_to,
    )

    assert other_id != association.association_id


@pytest.mark.parametrize("as_of", [date(2019, 12, 31), date(2026, 1, 2)])
def test_shared_binding_rejects_dates_outside_listing_continuity(as_of: date) -> None:
    original = verified_association()
    effective_to = date(2025, 12, 31)
    association = replace(
        original,
        association_id=company_association_id(
            instrument_id=original.instrument_id,
            listing_id=original.listing_id,
            source_id=original.provider_id,
            effective_from=original.effective_from,
            effective_to=effective_to,
        ),
        effective_to=effective_to,
        state="unresolved",
        identity_evidence=None,
    )

    result = verify_company_association(
        association,
        as_of=as_of,
        profile_issuer_key=None,
        profile_cik=None,
        profile_domain="issuer.example",
        profile_evidence_reference="synthetic-profile",
    )

    assert result.state == "expired"


def test_shared_binding_rejects_reversed_effective_dates() -> None:
    with pytest.raises(ValueError, match="effective period"):
        replace(
            verified_association(),
            effective_from=date(2025, 1, 1),
            effective_to=date(2024, 12, 31),
        )
