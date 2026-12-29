"""Current provider business descriptions for reviewed stock identities."""

from collections.abc import Callable
from datetime import UTC, date, datetime
from pathlib import Path

import streamlit as st

from market_data.catalog import CatalogSnapshot
from market_data.company_evidence import CompanyEvidenceFiles
from market_data.domain.catalog import Listing
from market_data.domain.company_evidence import (
    CompanyAssociation,
    SourceAssessment,
    verify_company_association,
)
from market_leadership.config import Settings
from market_leadership.infrastructure.yfinance_fundamentals import (
    BusinessProfile,
    read_business_profile,
)
from market_leadership.ui.cache import load_catalog_snapshot

DESCRIPTION_CAPABILITY = "business-description"


@st.cache_data(ttl=3600, max_entries=256, show_spinner=False)
def _cached_business_profile(
    association: CompanyAssociation,
    assessment: SourceAssessment,
    catalog_revision: str,
    _validate: Callable[[], None],
    _fetch: Callable[[], BusinessProfile],
) -> BusinessProfile:
    del assessment, catalog_revision
    profile = _fetch()
    if profile.symbol != association.provider_symbol:
        raise ValueError("The provider profile does not match the selected listing.")
    verified = verify_company_association(
        association,
        as_of=profile.fetched_at.date(),
        profile_issuer_key=profile.issuer_discriminator,
        profile_cik=profile.cik,
        profile_domain=profile.domain,
        profile_evidence_reference="yfinance:current-business-profile",
    )
    if verified.state != "verified":
        raise ValueError(verified.reason or "The provider issuer could not be verified.")
    _validate()
    return profile


def load_business_profile(
    snapshot: CatalogSnapshot,
    settings: Settings,
    *,
    listing: Listing,
    region_id: str,
    as_of: date,
) -> BusinessProfile:
    store = CompanyEvidenceFiles(Path(settings.company_evidence_root))
    today = datetime.now(UTC).date()
    association = store.find_active_association(
        instrument_id=listing.instrument_id,
        listing_id=listing.listing_id,
        provider_id="yfinance",
        as_of=today,
    )
    if association is None or not association.active_on(as_of):
        raise ValueError("No current reviewed issuer binding covers the selected listing.")
    assessment = store.load_source_assessment("yfinance", role="financial")

    def validate() -> None:
        now = datetime.now(UTC).date()
        current = load_catalog_snapshot(settings.catalog_manifest_path)
        if current.catalog_revision != snapshot.catalog_revision:
            raise ValueError("The reviewed catalog changed; reopen the stock detail.")
        if (
            association.catalog_revision != snapshot.catalog_revision
            or association.region_id != region_id
            or not association.binding_reference
            or association.state not in ("verified", "unresolved")
            or not association.active_on(as_of)
            or not association.active_on(now)
        ):
            raise ValueError("The reviewed issuer binding is not current for this listing.")
        for day in (as_of, now):
            selection = current.listing_for_instrument(
                region_id, listing.instrument_id, day, listing_id=listing.listing_id
            )
            if selection.state != "available" or selection.listing != listing:
                raise ValueError("The selected listing is not verified for both dates.")
        if (
            listing.instrument_type != "stock"
            or listing.is_primary is not True
            or listing.provider_symbol != association.provider_symbol
            or listing.exchange != association.exchange
            or listing.currency != association.trading_currency
        ):
            raise ValueError("The selected listing does not match its reviewed issuer binding.")
        current_binding = store.find_active_association(
            instrument_id=listing.instrument_id,
            listing_id=listing.listing_id,
            provider_id="yfinance",
            as_of=now,
        )
        reviewed = store.load_source_assessment("yfinance", role="financial")
        if current_binding != association or reviewed != assessment:
            raise ValueError("The issuer binding or source review changed; reopen the detail.")
        if DESCRIPTION_CAPABILITY not in reviewed.structured_capabilities or any(
            not reviewed.permits(use, now, role="financial")
            for use in ("collection", "display", "normalized_retention", "raw_retention")
        ):
            raise PermissionError(
                "Reviewed business-description collection and display rights are required."
            )

    validate()
    profile = _cached_business_profile(
        association,
        assessment,
        snapshot.catalog_revision,
        validate,
        lambda: read_business_profile(
            association.provider_symbol, retry_limit=settings.retry_limit
        ),
    )
    validate()
    return profile


def render_business_description(
    snapshot: CatalogSnapshot,
    settings: Settings,
    *,
    listing: Listing | None,
    region_id: str,
    as_of: date,
) -> None:
    st.markdown("**Business description**")
    if listing is None:
        st.info("A verified listing is required for a business description.")
        return
    try:
        profile = load_business_profile(
            snapshot, settings, listing=listing, region_id=region_id, as_of=as_of
        )
    except (OSError, RuntimeError, ValueError, PermissionError) as error:
        st.info(f"Business description unavailable: {error}")
        return
    st.caption(
        f"Current provider description · yfinance · Retrieved {profile.fetched_at.isoformat()} "
        "· Not a historical description"
    )
    st.text(profile.description, wrap=True)
