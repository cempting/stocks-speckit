"""Calculate technical assessments from already verified historical evidence."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from datetime import date, timedelta

import pandas as pd

from market_data.catalog import CatalogSnapshot
from market_data.domain.catalog import Listing, Scope
from market_data.domain.company_evidence import EvidenceUse, SourceAssessment
from market_data.domain.consolidation import (
    CONSOLIDATION_WINDOW_LENGTHS,
    ConsolidationResult,
    ConsolidationWindow,
    consolidation_window_start,
    detect_consolidation,
)
from market_data.domain.technical_assessment import (
    AssessmentContext,
    HistoricalPeerEvidence,
    TechnicalAssessment,
    assess_technical,
)
from market_leadership.application.consolidation_windows import (
    HistoricalMedianEvidence,
    historical_industry_medians,
    historical_window_range,
)
from market_leadership.application.exchange_calendar import get_calendar

_PRICE_USES: tuple[EvidenceUse, ...] = (
    "collection",
    "normalized_retention",
    "display",
    "derived_use",
)


@dataclass(frozen=True, slots=True)
class AcquiredTechnicalAssessment:
    assessment: TechnicalAssessment
    peer_medians: Mapping[date, HistoricalMedianEvidence]
    listing: Listing


type TechnicalHistoryLoader = Callable[..., dict[str, pd.DataFrame]]


def acquire_technical_assessment(
    snapshot: CatalogSnapshot,
    *,
    scope: Scope,
    industry_id: str,
    listing: Listing,
    as_of: date,
    source_id: str,
    fetch_history: TechnicalHistoryLoader,
    representation_id: str | None = None,
    evaluate: Callable[..., TechnicalAssessment] | None = None,
) -> AcquiredTechnicalAssessment:
    """Acquire one verified listing and only its exact industry's historical peers."""
    if (
        listing.region_id != scope.region_id
        or not listing.active_on(as_of)
        or not listing.provider_symbol
        or listing.period is None
    ):
        raise ValueError("An active verified selected listing is required.")

    def eligible_at(cutoff: date) -> bool:
        if not listing.active_on(cutoff):
            return False
        if representation_id is not None:
            return any(
                item.scope == scope
                and item.node_id == industry_id
                and item.representation_id == representation_id
                and item.listing_id == listing.listing_id
                and item.period.active_on(cutoff)
                for item in snapshot.representations
            )
        return any(
            row.instrument_id == listing.instrument_id
            for row in snapshot.members(scope, industry_id, cutoff)
        )

    if representation_id is None:
        resolved = snapshot.listing_for_instrument(
            scope.region_id, listing.instrument_id, as_of, listing_id=listing.listing_id
        )
        if (
            listing.instrument_type != "stock"
            or resolved.listing != listing
            or not eligible_at(as_of)
        ):
            raise ValueError("The selected listing requires verified industry membership.")
    elif (
        listing.instrument_type != "etf"
        or listing not in snapshot.listings
        or not eligible_at(as_of)
    ):
        raise ValueError("The exact approved industry representation is unavailable.")

    calendar = get_calendar("XNYS")
    recent = tuple(calendar.sessions_in_range(as_of - timedelta(days=30), as_of).date)
    if len(recent) < 10 or recent[-1] != as_of:
        raise ValueError("Assessment cutoff must be a completed exchange session.")
    cutoffs = recent[-10:]
    start = consolidation_window_start(cutoffs[0], "1.5y")
    expected = tuple(calendar.sessions_in_range(start, as_of).date)
    history = fetch_history(
        (listing,),
        start=max(start, listing.period.start),
        end=as_of,
        membership_revision=snapshot.cohort_fingerprint(scope, industry_id, as_of),
    ).get(listing.provider_symbol, pd.DataFrame())
    if not history.empty and isinstance(history.index, pd.DatetimeIndex):
        history = history.loc[
            (history.index.date >= max(start, listing.period.start))
            & (history.index.date <= as_of)
        ].copy()

    def fetch_peers(
        symbols: tuple[str, ...], *, start: date, end: date, force: bool = False
    ) -> dict[str, pd.DataFrame]:
        del force
        rows = snapshot.members(scope, industry_id, end)
        by_symbol = {
            row.provider_symbol_on(end): row.listing
            for row in rows
            if row.provider_symbol_on(end) is not None and row.listing is not None
        }
        if any(symbol not in by_symbol for symbol in symbols):
            raise ValueError("Historical peer listing no longer matches the reviewed cohort.")
        verified = tuple(by_symbol[symbol] for symbol in symbols)
        frames = fetch_history(
            verified,
            start=start,
            end=end,
            membership_revision=snapshot.cohort_fingerprint(scope, industry_id, end),
        )
        for item in verified:
            if item.provider_symbol in frames and item.period is not None:
                frame = frames[item.provider_symbol]
                if isinstance(frame.index, pd.DatetimeIndex):
                    frames[item.provider_symbol] = frame.loc[
                        frame.index.date >= item.period.start
                    ].copy()
        return frames

    peers = historical_industry_medians(
        snapshot, scope=scope, industry_id=industry_id, source_id=source_id,
        cutoffs=cutoffs, fetch_history=fetch_peers,
    )
    peers = {cutoff: evidence for cutoff, evidence in peers.items() if eligible_at(cutoff)}
    observed = (
        history.index.max().date()
        if not history.empty and isinstance(history.index, pd.DatetimeIndex)
        else None
    )
    context = AssessmentContext(
        entity_id=listing.instrument_id,
        industry_id=industry_id,
        source_id=source_id,
        as_of=as_of,
        observed_on=observed,
        state="available",
        expected_sessions=expected,
    )
    return AcquiredTechnicalAssessment(
        (evaluate or assess_reviewed_history)(history, context=context, peer_medians=peers),
        peers,
        listing,
    )


def with_price_authority[Result](
    *,
    source_id: str,
    checked_on: date,
    catalog_revision: str,
    load_revision: Callable[[], str],
    load_assessment: Callable[[], SourceAssessment],
    action: Callable[[], Result],
) -> Result:
    """Reject results if the current reviewed price authority or catalog changes."""
    if not source_id or not catalog_revision:
        raise ValueError("A source and catalog revision are required.")

    def checked_assessment() -> SourceAssessment:
        if load_revision() != catalog_revision:
            raise ValueError("The reviewed catalog changed during assessment.")
        assessment = load_assessment()
        if assessment.source_id != source_id or any(
            not assessment.permits(use, checked_on, role="price") for use in _PRICE_USES
        ):
            raise PermissionError("Current reviewed price-source permission is required.")
        return assessment

    original = checked_assessment()
    result = action()
    if checked_assessment() != original:
        raise PermissionError("The reviewed price-source assessment changed during acquisition.")
    return result


def assess_reviewed_history(
    history: pd.DataFrame,
    *,
    context: AssessmentContext,
    peer_medians: Mapping[date, HistoricalMedianEvidence],
) -> TechnicalAssessment:
    """Score only evidence whose identity and authorization the caller has verified."""
    windows: dict[date, ConsolidationResult] = {}
    peer_evidence: list[HistoricalPeerEvidence] = []
    if isinstance(history.index, pd.DatetimeIndex) and context.state == "available":
        calendar = get_calendar("XNYS")
        for cutoff in tuple(day for day in context.expected_sessions if day <= context.as_of)[-10:]:
            peers = peer_medians.get(cutoff)
            if (
                peers is None
                or peers.cutoff != cutoff
                or peers.industry_id != context.industry_id
                or peers.source_id != context.source_id
            ):
                continue
            result = detect_consolidation(
                context.entity_id, history, as_of=cutoff, industry_median_range_pct=peers.medians
            )
            checked_windows: list[ConsolidationWindow] = []
            for window in result.windows:
                expected = set(
                    calendar.sessions_in_range(
                        consolidation_window_start(cutoff, window.length), cutoff
                    ).date
                )
                _, reason = historical_window_range(
                    history, cutoff=cutoff, length=window.length, expected=expected
                )
                checked_windows.append(
                    replace(window, state="insufficient", reason_codes=(reason,))
                    if reason is not None
                    else window
                )
            checkable = [item for item in checked_windows if item.state != "insufficient"]
            screening = (
                "insufficient"
                if not checkable
                else "consolidating"
                if checkable[-1].state == "qualifies"
                else "none_detected"
            )
            windows[cutoff] = replace(
                result,
                windows=tuple(checked_windows),
                state="sufficient" if checkable else "insufficient",
                screening_state=screening,
            )
            peer_evidence.append(
                HistoricalPeerEvidence(
                    cutoff=cutoff,
                    industry_id=peers.industry_id,
                    medians=tuple(peers.medians[length] for length in CONSOLIDATION_WINDOW_LENGTHS),
                    valid_counts=tuple(
                        peers.valid_counts[length] for length in CONSOLIDATION_WINDOW_LENGTHS
                    ),
                )
            )
    return assess_technical(
        history, context=replace(context, peer_evidence=tuple(peer_evidence)), windows=windows
    )
