"""Calculate technical assessments from already verified historical evidence."""

from collections.abc import Callable, Mapping
from dataclasses import replace
from datetime import date

import pandas as pd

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
    historical_window_range,
)
from market_leadership.application.exchange_calendar import get_calendar

_PRICE_USES: tuple[EvidenceUse, ...] = (
    "collection",
    "normalized_retention",
    "display",
    "derived_use",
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
