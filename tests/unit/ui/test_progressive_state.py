from dataclasses import replace
from datetime import UTC, date, datetime, timedelta

import pytest

from market_leadership.ui.progressive_state import (
    DisplayElement,
    ElementIdentity,
    ProgressiveState,
    ViewContext,
)


def _context(*, session: str = "session-a", generation: int = 1) -> ViewContext:
    return ViewContext(
        session_id=session,
        region_id="US",
        classification_id="TEST",
        classification_version="v1",
        catalog_revision="revision-1",
        sector_id="sector",
        industry_id="industry",
        instrument_id="instrument",
        listing_id="listing",
        as_of=date(2026, 11, 23),
        chart_range="6m",
        performance_basis="absolute",
        evidence_mode="current",
        permission_fingerprint="permission",
        provider_parameters=(("provider", "yfinance"),),
        generation=generation,
    )


def test_element_transitions_are_independent_and_preserve_identity() -> None:
    context = _context()
    state = ProgressiveState(context)
    chart = ElementIdentity("row-a", "chart")
    metric = ElementIdentity("row-a", "metric")
    state.request(chart)
    state.request(metric)

    assert state.get(chart).state == "pending"
    assert state.publish(context, chart, "ready", value=42, provenance="fixture")
    assert state.get(chart) == DisplayElement(
        chart, context, "ready", value=42, provenance="fixture"
    )
    assert state.get(metric).state == "pending"
    assert state.publish(context, metric, "failed", reason="Request failed")
    assert state.get(metric).reason == "Request failed"


def test_unrequested_element_cannot_be_published_and_failure_requires_reason() -> None:
    context = _context()
    state = ProgressiveState(context)
    element = ElementIdentity("listing", "evidence")

    assert state.get(element).state == "not_requested"
    with pytest.raises(ValueError, match="pending"):
        state.publish(context, element, "ready", value=1)
    state.request(element)
    with pytest.raises(ValueError, match="reason"):
        state.publish(context, element, "failed")


@pytest.mark.parametrize(
    "old",
    [
        _context(session="other"),
        _context(generation=0),
        replace(_context(), region_id="CA"),
        replace(_context(), classification_version="v2"),
        replace(_context(), catalog_revision="revision-2"),
        replace(_context(), sector_id="other"),
        replace(_context(), industry_id="other"),
        replace(_context(), instrument_id="other"),
        replace(_context(), listing_id="other"),
        replace(_context(), as_of=date(2026, 11, 20)),
        replace(_context(), chart_range="1y"),
        replace(_context(), performance_basis="relative"),
        replace(_context(), evidence_mode="historical"),
        replace(_context(), permission_fingerprint="other"),
        replace(_context(), provider_parameters=(("provider", "other"),)),
    ],
)
def test_old_context_or_other_session_cannot_publish(old: ViewContext) -> None:
    state = ProgressiveState(_context())
    element = ElementIdentity("listing", "chart")
    state.request(element)

    assert not state.publish(old, element, "ready", value=99)
    assert state.get(element).state == "pending"


def test_refresh_and_context_change_discard_old_pending_outcomes() -> None:
    original = _context()
    state = ProgressiveState(original)
    element = ElementIdentity("listing", "chart")
    state.request(element)
    state.change_context(replace(original, generation=2))

    assert state.get(element).state == "not_requested"
    state.request(element)
    assert not state.publish(original, element, "ready", value=10)
    assert state.publish(state.context, element, "empty")


def test_context_change_requires_a_newer_generation_and_same_session() -> None:
    context = _context()
    state = ProgressiveState(context)
    with pytest.raises(ValueError, match="generation"):
        state.change_context(replace(context, sector_id="other"))
    with pytest.raises(ValueError, match="session"):
        state.change_context(replace(context, session_id="other", generation=2))


def test_only_matching_stale_data_can_be_retained_during_refresh() -> None:
    context = _context()
    now = datetime(2026, 11, 23, tzinfo=UTC)
    state = ProgressiveState(context)
    element = ElementIdentity("listing", "chart")
    state.request(element)
    state.publish(
        context,
        element,
        "ready",
        value=10,
        provenance="observed",
        observed_at=now - timedelta(days=7),
        retrieved_at=now,
    )

    state.refresh(element, generation=2, allow_stale=True, now=now + timedelta(hours=24))
    refreshed = state.get(element)
    assert refreshed.state == "pending"
    assert refreshed.stale_value == 10
    assert refreshed.provenance == "observed"
    assert refreshed.observed_at == now - timedelta(days=7)
    assert refreshed.retrieved_at == now
    assert not state.publish(context, element, "ready", value=11)
    assert state.publish(state.context, element, "failed", reason="Refresh failed")
    assert state.get(element).state == "failed"
    assert state.get(element).stale_value == 10


@pytest.mark.parametrize(
    ("retrieved_at", "allow_stale"),
    [
        (None, True),
        (datetime(2026, 11, 21, 23, 59, tzinfo=UTC), True),
        (datetime(2026, 11, 23, 0, 1, tzinfo=UTC), True),
        (datetime(2026, 11, 22, tzinfo=UTC), False),
    ],
)
def test_stale_refresh_requires_timestamp_age_and_caller_permission(
    retrieved_at: datetime | None, allow_stale: bool
) -> None:
    context = _context()
    now = datetime(2026, 11, 23, tzinfo=UTC)
    state = ProgressiveState(context)
    element = ElementIdentity("listing", "chart")
    state.request(element)
    state.publish(context, element, "ready", value=10, retrieved_at=retrieved_at)

    state.refresh(element, generation=2, allow_stale=allow_stale, now=now)
    assert state.get(element).stale_value is None
    assert state.get(element).retrieved_at is None
