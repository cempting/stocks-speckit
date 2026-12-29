"""Verified company evidence used to sort a selected industry's stocks."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from math import isfinite
from pathlib import Path

from market_data.catalog import CatalogSnapshot
from market_data.company_evidence import CompanyEvidenceFiles
from market_data.domain.catalog import StockRow
from market_data.domain.company_evidence import (
    CompanyAssociation,
    CompanyEvidenceRequest,
    SourceAssessment,
    company_association_fingerprint,
)
from market_leadership.application.load_company_evidence import CompanyEvidenceLoadResult
from market_leadership.config import Settings
from market_leadership.ui.cache import load_catalog_snapshot
from market_leadership.ui.components.stock_detail import company_reading_for_evidence

SORT_OPTIONS = ("Catalog order", "Market cap", "Quality", "Growth", "Cash flow")


@dataclass(frozen=True, slots=True)
class FundamentalSortValue:
    instrument_id: str
    association: CompanyAssociation
    snapshot_revision: str
    market_cap: float | None
    quality: float | None
    growth: float | None
    cash_flow: float | None
    warnings: tuple[str, ...] = ()


@dataclass(slots=True)
class FundamentalBatch:
    context: tuple[object, ...]
    assessment: SourceAssessment
    values: dict[str, FundamentalSortValue]
    attempted: set[str]
    failures: dict[str, str]
    loaded_at: datetime


def sort_members(
    members: Sequence[StockRow],
    values: Mapping[str, FundamentalSortValue],
    *,
    criterion: str,
    descending: bool,
) -> tuple[StockRow, ...]:
    if criterion == "Catalog order":
        return tuple(members)
    attributes = {
        "Market cap": "market_cap",
        "Quality": "quality",
        "Growth": "growth",
        "Cash flow": "cash_flow",
    }
    if criterion not in attributes:
        raise ValueError(f"Unknown fundamental sort criterion: {criterion}")
    attribute = attributes[criterion]

    def key(member: StockRow) -> tuple[bool, float, str]:
        value = values.get(member.instrument_id)
        amount = getattr(value, attribute) if value is not None else None
        if amount is None or not isfinite(amount):
            return True, 0.0, member.instrument_id
        return False, -amount if descending else amount, member.instrument_id

    return tuple(sorted(members, key=key))


def _permitted(assessment: SourceAssessment, today: date, *, current: bool) -> bool:
    uses = ("display", "normalized_retention", "derived_use")
    return all(
        assessment.permits(use, today, role="financial") for use in uses
    ) and (not current or assessment.permits("collection", today, role="financial"))


def validate_sort_value(
    value: FundamentalSortValue,
    member: StockRow,
    *,
    snapshot: CatalogSnapshot,
    settings: Settings,
    assessment: SourceAssessment,
    as_of: date,
) -> None:
    store = CompanyEvidenceFiles(Path(settings.company_evidence_root))
    _validate_authority(
        member, value.association, snapshot=snapshot, settings=settings,
        assessment=assessment, as_of=as_of,
    )
    reference = store.latest_snapshot_reference(value.association.association_id, "financial")
    if reference is None or reference[1] != value.snapshot_revision:
        raise ValueError("The financial evidence snapshot changed.")


def _validate_authority(
    member: StockRow,
    expected_association: CompanyAssociation,
    *,
    snapshot: CatalogSnapshot,
    settings: Settings,
    assessment: SourceAssessment,
    as_of: date,
) -> None:
    store = CompanyEvidenceFiles(Path(settings.company_evidence_root))
    today = datetime.now(UTC).date()
    current = load_catalog_snapshot(settings.catalog_manifest_path)
    reviewed = store.load_source_assessment("yfinance", role="financial")
    if current.catalog_revision != snapshot.catalog_revision:
        raise ValueError("The reviewed catalog changed.")
    if reviewed != assessment or not _permitted(reviewed, today, current=as_of == today):
        raise PermissionError("Financial source permissions changed or do not permit scoring.")
    listing = member.listing
    if listing is None:
        raise ValueError("No verified listing is available.")
    resolved = current.listing_for_instrument(
        member.scope.region_id, member.instrument_id, as_of, listing_id=listing.listing_id
    )
    if resolved.state != "available" or resolved.listing != listing:
        raise ValueError("The selected listing is no longer verified.")
    if (
        listing.instrument_type != "stock"
        or listing.is_primary is not True
        or listing.provider_symbol != expected_association.provider_symbol
        or listing.exchange != expected_association.exchange
        or listing.currency != expected_association.trading_currency
        or listing.region_id != expected_association.region_id
        or expected_association.catalog_revision != snapshot.catalog_revision
        or not expected_association.binding_reference
        or expected_association.state not in ("verified", "unresolved")
        or not expected_association.active_on(today)
    ):
        raise ValueError("The listing does not match its reviewed issuer binding.")
    association = store.find_active_association(
        instrument_id=member.instrument_id,
        listing_id=listing.listing_id,
        provider_id="yfinance",
        as_of=as_of,
    )
    if association != expected_association:
        raise ValueError("The reviewed issuer binding changed.")


def load_sort_value(
    member: StockRow,
    *,
    snapshot: CatalogSnapshot,
    settings: Settings,
    assessment: SourceAssessment,
    as_of: date,
) -> FundamentalSortValue:
    from market_leadership.bootstrap import load_selected_company_evidence

    listing = member.listing
    if listing is None or not listing.active_on(as_of):
        raise ValueError("No active verified listing is available.")
    store = CompanyEvidenceFiles(Path(settings.company_evidence_root))
    today = datetime.now(UTC).date()
    current = as_of == today
    if not _permitted(assessment, today, current=current):
        raise PermissionError(
            "Reviewed financial collection, display and scoring rights are required."
        )
    association = store.find_active_association(
        instrument_id=member.instrument_id,
        listing_id=listing.listing_id,
        provider_id="yfinance",
        as_of=as_of,
    )
    if association is None or not association.binding_reference:
        raise ValueError("No reviewed issuer binding is available.")
    if association.catalog_revision != snapshot.catalog_revision:
        raise ValueError("The issuer binding belongs to a different catalog revision.")
    _validate_authority(
        member, association, snapshot=snapshot, settings=settings,
        assessment=assessment, as_of=as_of,
    )
    request = CompanyEvidenceRequest(
        association=association,
        scope="financial",
        mode="current" if current else "historical",
        as_of=as_of,
        provider_id="yfinance",
        source_ids=("yfinance",),
        binding_fingerprint=company_association_fingerprint(association, "financial"),
        assessment_fingerprint=assessment.fingerprint,
        history_window=8,
        normalization_revision="company-evidence-2",
        schema_revision="company-evidence-1",
        refresh=False,
    )
    result = load_selected_company_evidence(
        request, snapshot, settings=settings,
        validate_before_publish=lambda: _validate_authority(
            member, association, snapshot=snapshot, settings=settings,
            assessment=assessment, as_of=as_of,
        ),
    )
    value = sort_value_from_evidence(result, as_of=as_of)
    validate_sort_value(
        value, member, snapshot=snapshot, settings=settings, assessment=assessment, as_of=as_of
    )
    return value


def sort_value_from_evidence(
    result: CompanyEvidenceLoadResult, *, as_of: date
) -> FundamentalSortValue:
    if (
        result.snapshot is None
        or result.outcome.state not in ("complete", "partial")
        or result.outcome.association_state != "verified"
        or result.outcome.verified_association is None
    ):
        reason = "; ".join(result.outcome.failures) or result.outcome.association_reason
        raise ValueError(reason or "Verified financial evidence is unavailable.")
    reading = company_reading_for_evidence(result)
    pillars = {
        item.name: 100 * item.exact_earned / item.nominal_budget
        for item in reading.pillars
        if item.state == "counted" and item.exact_earned is not None
    }
    caps = [
        item.value
        for item in result.outcome.observations
        if item.association_id == result.association.association_id
        and item.metric_key == "market_capitalization"
        and item.state == "available"
        and item.value is not None
        and item.value > 0
        and item.currency == "USD"
        and item.period_end == as_of
    ]
    return FundamentalSortValue(
        instrument_id=result.association.instrument_id,
        association=result.snapshot.request.association,
        snapshot_revision=result.snapshot.content_sha256,
        market_cap=caps[0] if caps else None,
        quality=pillars.get("Quality"),
        growth=pillars.get("Growth"),
        cash_flow=pillars.get("Cash flow"),
        warnings=result.outcome.failures,
    )
