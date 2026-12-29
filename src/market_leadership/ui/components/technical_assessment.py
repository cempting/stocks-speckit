"""Technical score evidence shared by stock and industry detail views."""

from collections.abc import Mapping
from datetime import UTC, date, datetime
from pathlib import Path
from uuid import uuid4

import pandas as pd
import streamlit as st

from market_data.catalog import CatalogSnapshot
from market_data.company_evidence import CompanyEvidenceFiles
from market_data.domain.catalog import Listing, Scope
from market_data.domain.consolidation import CONSOLIDATION_WINDOW_LENGTHS
from market_data.domain.technical_assessment import (
    AssessmentContext,
    ComponentEvidence,
    TechnicalAssessment,
)
from market_leadership.application.catalog_listings import catalog_listings
from market_leadership.application.consolidation_windows import HistoricalMedianEvidence
from market_leadership.application.market_sessions import latest_completed_us_session
from market_leadership.application.technical_assessment import (
    AcquiredTechnicalAssessment,
    acquire_technical_assessment,
    with_price_authority,
)
from market_leadership.config import Settings
from market_leadership.infrastructure.yfinance_provider import YFinanceProvider
from market_leadership.ui.cache import (
    TechnicalHistoryRequest,
    evaluate_technical_assessment,
    load_catalog_snapshot,
    load_technical_history,
)


def render_assessment_message(reason: str) -> None:
    st.subheader("Technical score")
    st.info(reason)
    st.caption("Historical screening evidence, not a prediction or investment recommendation.")


def _component(label: str, component: ComponentEvidence, maximum: int) -> None:
    points = f"{component.points}/{maximum}" if component.points is not None else "Unavailable"
    st.write(f"**{label}: {points}**")
    if component.reason:
        st.caption(component.reason)
    elif component.points == 0:
        st.caption("No qualifying signal detected.")


def render_assessment_evidence(
    result: AcquiredTechnicalAssessment,
    *,
    requested_as_of: date | None = None,
    representation_id: str | None = None,
) -> None:
    assessment = result.assessment
    context = assessment.context
    st.subheader("Technical score")
    st.write(
        f"**{assessment.total}/100**"
        if assessment.total is not None
        else f"**Unavailable ({assessment.state})**"
    )
    if assessment.reason:
        st.info(assessment.reason)
    representation_label = f"Representation {representation_id} · " if representation_id else ""
    st.caption(
        f"{result.listing.provider_symbol} · Listing {result.listing.listing_id} · "
        f"{representation_label}"
        f"Industry {context.industry_id} · Source {context.source_id} · "
        f"Requested {requested_as_of or context.as_of} · "
        f"Completed session {context.as_of} · Observed {context.observed_on or 'unavailable'}"
    )
    _component("Breakout", assessment.breakout, 50)
    breakout = assessment.breakout
    if breakout.event_date is not None and breakout.resistance is not None:
        st.caption(f"Breakout: {breakout.event_date} · Resistance: {breakout.resistance:.2f}")
    if breakout.current is not None and breakout.sma50 is not None and breakout.sma150 is not None:
        st.caption(
            f"Latest close {breakout.current:.2f} · SMA50 {breakout.sma50:.2f} · "
            f"SMA150 {breakout.sma150:.2f}"
        )
        st.caption(
            f"Close is {'above' if breakout.current > breakout.sma50 else 'not above'} SMA50 "
            f"and {'above' if breakout.current > breakout.sma150 else 'not above'} SMA150."
        )
    _component("Volume", assessment.volume, 25)
    volume = assessment.volume
    if volume.ratio is not None:
        st.caption(f"Highest recent volume: {volume.ratio:.2f}× on {volume.event_date}")
    _component("SMA50 slope", assessment.sma50_slope, 25)
    slope = assessment.sma50_slope
    if slope.current is not None and slope.previous is not None:
        st.caption(
            f"Current SMA50 {slope.current:.2f} · Five sessions earlier {slope.previous:.2f}"
        )
    window = assessment.window
    peers = None
    peer_length = None
    if window is not None and window.lower is not None and window.upper is not None:
        st.caption(
            f"Qualifying {window.length} window: {window.start_session}–{window.end_session} · "
            f"{assessment.duration_sessions} observed sessions · "
            f"Range {window.lower:.2f}–{window.upper:.2f}"
        )
        peers = result.peer_medians.get(window.end_session)
        peer_length = window.length
        if peers is not None:
            st.caption(
                f"Peer coverage: {peers.valid_counts[window.length]}/{peers.requested_count} "
                f"valid reviewed members for {window.length}."
            )
    elif result.peer_medians:
        latest = result.peer_medians[max(result.peer_medians)]
        peers = latest
        counts = ", ".join(
            f"{length}: {latest.valid_counts[length]}/{latest.requested_count}"
            for length in CONSOLIDATION_WINDOW_LENGTHS
        )
        st.caption(f"Latest peer coverage (valid/requested): {counts}.")
    if peers is not None:
        lengths = (peer_length,) if peer_length is not None else CONSOLIDATION_WINDOW_LENGTHS
        reasons = sorted(
            {reason for length in lengths for _, reason in peers.excluded_by_window[length]}
        )
        if reasons:
            st.caption("Peer coverage limitations: " + ", ".join(reasons) + ".")
    st.caption(
        "Duration breaks equal-score ties; insufficient coverage cannot qualify. "
        "Historical screening evidence is not a prediction or investment recommendation."
    )


def render_technical_assessment(
    snapshot: CatalogSnapshot,
    *,
    scope: Scope,
    industry_id: str,
    listing: Listing,
    settings: Settings,
    as_of: date,
    widget_prefix: str,
    representation_id: str | None = None,
    refresh: bool = False,
) -> None:
    context_key = widget_prefix + "technical_context"
    generation_key = widget_prefix + "technical_generation"
    identity = (
        snapshot.catalog_revision, scope, industry_id, listing.listing_id, as_of, representation_id
    )
    if st.session_state.get(context_key) != identity:
        st.session_state[context_key] = identity
        st.session_state[generation_key] = str(uuid4())
    clicked = st.button("Refresh technical score", key=widget_prefix + "technical_refresh")
    if clicked or refresh:
        st.session_state[generation_key] = str(uuid4())
    generation = str(st.session_state[generation_key])
    source_id = "yfinance"
    store = CompanyEvidenceFiles(Path(settings.company_evidence_root))

    try:
        cutoff = latest_completed_us_session(as_of)
        assessment = store.load_source_assessment(source_id, role="price")

        def revision() -> str:
            return load_catalog_snapshot(settings.catalog_manifest_path).catalog_revision

        def current_assessment():
            return store.load_source_assessment(source_id, role="price")

        def fetch(
            listings: tuple[Listing, ...], *, start: date, end: date, membership_revision: str
        ) -> dict[str, pd.DataFrame]:
            symbols = tuple(item.provider_symbol or "" for item in listings)

            def validate() -> None:
                current = load_catalog_snapshot(settings.catalog_manifest_path)
                if current.catalog_revision != snapshot.catalog_revision:
                    raise ValueError("The reviewed catalog changed; reopen the detail.")
                current_listings = set(catalog_listings(current))
                if any(
                    item not in current_listings or not item.active_on(end) for item in listings
                ):
                    raise ValueError("A reviewed listing changed or is no longer effective.")
                reviewed = current_assessment()
                if reviewed != assessment or any(
                    not reviewed.permits(use, datetime.now(UTC).date(), role="price")
                    for use in ("collection", "normalized_retention", "display", "derived_use")
                ):
                    raise PermissionError("Current reviewed price-source permission is required.")

            request = TechnicalHistoryRequest(
                provider_id=source_id,
                industry_id=industry_id,
                listing_ids=tuple(item.listing_id for item in listings),
                symbols=symbols,
                start=start,
                end=end,
                catalog_revision=snapshot.catalog_revision,
                membership_revision=membership_revision,
                authority_revision=assessment.fingerprint,
                generation=generation,
            )
            def request_history() -> dict[str, pd.DataFrame]:
                return YFinanceProvider(retry_limit=settings.retry_limit).fetch_daily_history(
                    symbols, start=start, end=end
                )

            return load_technical_history(request, validate=validate, fetch=request_history)

        def evaluate(
            history: pd.DataFrame,
            *,
            context: AssessmentContext,
            peer_medians: Mapping[date, HistoricalMedianEvidence],
        ) -> TechnicalAssessment:
            return evaluate_technical_assessment(
                history,
                context=context,
                peer_medians=peer_medians,
                cache_context=(
                    snapshot.catalog_revision, scope, industry_id, listing.listing_id,
                    representation_id, assessment.fingerprint, generation, cutoff,
                    "industry-range-windows-v1",
                ),
            )

        result = with_price_authority(
            source_id=source_id,
            checked_on=datetime.now(UTC).date(),
            catalog_revision=snapshot.catalog_revision,
            load_revision=revision,
            load_assessment=current_assessment,
            action=lambda: acquire_technical_assessment(
                snapshot,
                scope=scope,
                industry_id=industry_id,
                listing=listing,
                as_of=cutoff,
                source_id=source_id,
                fetch_history=fetch,
                representation_id=representation_id,
                evaluate=evaluate,
            ),
        )
    except (OSError, RuntimeError, ValueError, PermissionError) as error:
        render_assessment_message(f"Technical assessment unavailable: {error}")
        return
    render_assessment_evidence(
        result, requested_as_of=as_of, representation_id=representation_id
    )
