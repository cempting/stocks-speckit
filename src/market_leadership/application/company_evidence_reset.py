"""Identity review for replacement company evidence."""

import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Literal

from market_data.catalog import CatalogSnapshot
from market_data.domain.company_evidence import IndependentIssuerReference, IssuerMatchDecision
from market_data.domain.company_evidence_reset import SelectedCompanyContext
from market_leadership.application.catalog_listings import catalog_listings


@dataclass(frozen=True, slots=True)
class ProviderIdentity:
    regulator_id: str | None
    domain: str | None
    fingerprint: str


@dataclass(frozen=True, slots=True)
class IdentityReview:
    state: Literal["confirmed", "review", "conflict"]
    reason: str
    decision: IssuerMatchDecision | None = None


def review_company_identity(
    snapshot: CatalogSnapshot,
    context: SelectedCompanyContext,
    reference: IndependentIssuerReference | None,
    lookup: Callable[[str, str], ProviderIdentity | None],
    *,
    reviewed_on: date,
    reviewer: str | None = None,
) -> IdentityReview:
    if context.catalog_revision != snapshot.catalog_revision:
        return IdentityReview("review", "Catalog revision changed")
    if context.mapping_revision != snapshot.catalog_revision:
        return IdentityReview("review", "Provider mapping revision changed")
    matches = {
        listing for listing in catalog_listings(snapshot)
        if listing.listing_id == context.listing_id
    }
    if len(matches) != 1:
        return IdentityReview("review", "Exactly one catalog listing is required")
    listing = next(iter(matches))
    if (
        listing.instrument_id != context.instrument_id
        or listing.provider_symbol != context.provider_symbol
        or listing.instrument_type != "stock"
        or not listing.active_on(context.as_of)
        or not listing.active_on(reviewed_on)
        or listing.period is None
    ):
        return IdentityReview("review", "The selected stock listing is not active and verified")
    if reference is None:
        return IdentityReview("review", "An independent issuer reference is required")
    if (
        reference.instrument_id != context.instrument_id
        or reference.listing_id != context.listing_id
        or reference.source_id.casefold() == context.provider_id.casefold()
        or not reference.covers(context.as_of)
        or not reference.covers(reviewed_on)
        or reference.observed_on > reviewed_on
        or reviewed_on < context.as_of
        or (
            reference.company_id is not None
            and context.company_id is not None
            and reference.company_id != context.company_id
        )
    ):
        return IdentityReview("review", "Independent reference is ineligible for this listing")

    profile = lookup(context.provider_id, context.provider_symbol)
    if profile is None:
        return IdentityReview("review", "Provider identity response failed")
    if re.fullmatch(r"[0-9a-f]{64}", profile.fingerprint) is None:
        return IdentityReview("review", "Provider identity fingerprint is invalid")
    if profile.regulator_id is not None and not profile.regulator_id.strip():
        return IdentityReview("review", "Provider regulator identifier is invalid")
    if profile.domain is not None and re.fullmatch(
        r"(?i)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+"
        r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.?",
        profile.domain,
    ) is None:
        return IdentityReview("review", "Provider domain is invalid")
    comparisons: list[bool] = []
    if reference.regulator_id is not None and profile.regulator_id is not None:
        comparisons.append(reference.regulator_id == profile.regulator_id)
    if reference.verified_domain is not None and profile.domain is not None:
        comparisons.append(
            reference.verified_domain.casefold() == profile.domain.rstrip(".").casefold()
        )
    if any(not match for match in comparisons):
        return IdentityReview("conflict", "Provider identity conflicts with independent reference")
    if reviewer is not None and not reviewer.strip():
        return IdentityReview("review", "Reviewer must not be blank")
    if reviewer is not None:
        method: Literal["automatic", "developer_confirmed"] = "developer_confirmed"
        decision_reviewer = reviewer
    elif comparisons:
        method = "automatic"
        decision_reviewer = None
    else:
        return IdentityReview("review", "Provider identity requires developer confirmation")
    ends = [end for end in (listing.period.end, reference.effective_to) if end is not None]
    decision = IssuerMatchDecision(
        instrument_id=context.instrument_id,
        listing_id=context.listing_id,
        provider_id=context.provider_id,
        provider_symbol=context.provider_symbol,
        company_id=context.company_id,
        catalog_revision=context.catalog_revision,
        mapping_revision=context.mapping_revision,
        reference_id=reference.reference_id,
        reference_fingerprint=reference.fingerprint,
        provider_fingerprint=profile.fingerprint,
        effective_from=max(listing.period.start, reference.effective_from),
        effective_to=min(ends) if ends else None,
        method=method,
        decided_on=reviewed_on,
        reviewer=decision_reviewer,
    )
    return IdentityReview("confirmed", "Issuer identity confirmed", decision)
