from dataclasses import replace
from datetime import date

import pytest

from market_data.domain.catalog import Listing, Period
from market_leadership.application.ports import PriceRequestContext
from tests.company_evidence_helpers import financial_assessment, price_assessment


def _listing() -> Listing:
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


def _context() -> PriceRequestContext:
    return PriceRequestContext(
        listing=_listing(),
        mapping_revision="b" * 64,
        assessment=price_assessment(),
        intended_uses=("collection", "normalized_retention", "display", "derived_use"),
    )


def test_price_context_validates_current_authority_for_exact_use() -> None:
    context = _context()
    context.validate_for(
        provider_id="yfinance",
        symbol="SPY",
        as_of=date(2026, 10, 23),
        current_assessment=price_assessment(),
        current_mapping_revision="b" * 64,
        current_listing=_listing(),
        required_uses=("collection", "normalized_retention"),
    )


def test_price_context_permission_validation_rejects_missing_assessment() -> None:
    context = replace(_context(), assessment=None)
    with pytest.raises(PermissionError, match="Current reviewed price-source assessment"):
        context.validate_for(
            provider_id="yfinance",
            symbol="SPY",
            as_of=date(2026, 10, 23),
            current_assessment=None,
            current_mapping_revision=context.mapping_revision,
            current_listing=context.listing,
            required_uses=("collection",),
        )


@pytest.mark.parametrize(
    "assessment",
    [
        financial_assessment(),
        price_assessment(status="unreviewed"),
        price_assessment(status="denied"),
        price_assessment(status="revoked"),
        price_assessment(expires_at=date(2026, 10, 22)),
        replace(price_assessment(), source_id="different-source"),
        *[
            replace(
                price_assessment(),
                allowed_uses=tuple(
                    use for use in price_assessment().allowed_uses if use != omitted
                ),
            )
            for omitted in ("collection", "normalized_retention", "display", "derived_use")
        ],
    ],
)
def test_permission_validator_rejects_invalid_assessments(assessment) -> None:
    context = replace(_context(), assessment=assessment)
    with pytest.raises(PermissionError):
        context.validate_for(
            provider_id="yfinance",
            symbol="SPY",
            as_of=date(2026, 10, 23),
            current_assessment=assessment,
            current_mapping_revision=context.mapping_revision,
            current_listing=context.listing,
            required_uses=("collection", "normalized_retention"),
        )


@pytest.mark.parametrize(
    "change",
    ["unverified_listing", "wrong_symbol", "missing_revision", "wrong_provider", "financial"],
)
def test_price_context_rejects_invalid_listing_mapping_or_source(change: str) -> None:
    context = _context()
    provider_id = "yfinance"
    symbol = "SPY"
    if change == "unverified_listing":
        context = replace(context, listing=replace(_listing(), resolution_state="unverified"))
    elif change == "wrong_symbol":
        symbol = "OTHER"
    elif change == "missing_revision":
        context = replace(context, mapping_revision="")
    elif change == "wrong_provider":
        provider_id = "massive"
    else:
        context = replace(context, assessment=financial_assessment())

    with pytest.raises((ValueError, PermissionError)):
        context.validate_for(
            provider_id=provider_id,
            symbol=symbol,
            as_of=date(2026, 10, 23),
            current_assessment=context.assessment,
            current_mapping_revision="b" * 64,
            current_listing=_listing(),
            required_uses=("collection",),
        )


@pytest.mark.parametrize("change", ["missing", "revoked", "expired", "changed"])
def test_price_context_rechecks_authoritative_approval(change: str) -> None:
    context = _context()
    current = price_assessment()
    if change == "missing":
        current = None
    elif change == "revoked":
        current = replace(current, status="revoked", allowed_uses=())
    elif change == "expired":
        current = replace(current, expires_at=date(2026, 10, 22))
        context = replace(context, assessment=current)
    else:
        current = replace(current, fingerprint="d" * 64)

    with pytest.raises(PermissionError):
        context.validate_for(
            provider_id="yfinance",
            symbol="SPY",
            as_of=date(2026, 10, 23),
            current_assessment=current,
            current_mapping_revision="b" * 64,
            current_listing=_listing(),
            required_uses=("collection",),
        )


def test_price_context_does_not_authorize_unrequested_or_denied_use() -> None:
    context = replace(
        _context(),
        intended_uses=("collection", "normalized_retention"),
    )
    with pytest.raises(PermissionError):
        context.validate_for(
            provider_id="yfinance",
            symbol="SPY",
            as_of=date(2026, 10, 23),
            current_assessment=context.assessment,
            current_mapping_revision="b" * 64,
            current_listing=_listing(),
            required_uses=("display",),
        )

    assessment = price_assessment(allowed_uses=("collection",))
    context = replace(
        context,
        assessment=assessment,
        intended_uses=("collection", "normalized_retention"),
    )
    with pytest.raises(PermissionError):
        context.validate_for(
            provider_id="yfinance",
            symbol="SPY",
            as_of=date(2026, 10, 23),
            current_assessment=assessment,
            current_mapping_revision="b" * 64,
            current_listing=_listing(),
            required_uses=("normalized_retention",),
        )


def test_price_context_rejects_denied_intended_use_even_when_collection_is_allowed() -> None:
    assessment = price_assessment(allowed_uses=("collection",))
    context = replace(_context(), assessment=assessment)
    with pytest.raises(PermissionError):
        context.validate_for(
            provider_id="yfinance",
            symbol="SPY",
            as_of=date(2026, 10, 23),
            current_assessment=assessment,
            current_mapping_revision="b" * 64,
            current_listing=_listing(),
            required_uses=("collection",),
        )


@pytest.mark.parametrize("current_revision", [None, "d" * 64])
def test_price_context_rejects_missing_or_superseded_mapping(
    current_revision: str | None,
) -> None:
    context = _context()
    with pytest.raises(ValueError):
        context.validate_for(
            provider_id="yfinance",
            symbol="SPY",
            as_of=date(2026, 10, 23),
            current_assessment=context.assessment,
            current_mapping_revision=current_revision,
            current_listing=_listing(),
            required_uses=("collection",),
        )


@pytest.mark.parametrize(
    "current_listing",
    [
        None,
        replace(_listing(), listing_id="different-listing"),
        replace(_listing(), provider_symbol="OTHER"),
        replace(_listing(), instrument_id="different-instrument"),
        replace(_listing(), resolution_state="unverified"),
    ],
)
def test_price_context_rejects_listing_not_matching_current_catalog(
    current_listing: Listing | None,
) -> None:
    context = _context()
    with pytest.raises(ValueError):
        context.validate_for(
            provider_id="yfinance",
            symbol="SPY",
            as_of=date(2026, 10, 23),
            current_assessment=context.assessment,
            current_mapping_revision=context.mapping_revision,
            current_listing=current_listing,
            required_uses=("collection",),
        )
