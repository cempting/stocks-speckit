"""Session-local identities and states for progressively rendered elements."""

from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, timedelta
from typing import Literal

type ElementStatus = Literal["not_requested", "pending", "ready", "unavailable", "empty", "failed"]
type TerminalStatus = Literal["ready", "unavailable", "empty", "failed"]


@dataclass(frozen=True, slots=True)
class ViewContext:
    session_id: str
    region_id: str
    classification_id: str
    classification_version: str
    catalog_revision: str
    sector_id: str | None
    industry_id: str | None
    instrument_id: str | None
    listing_id: str | None
    as_of: date
    chart_range: str | None
    performance_basis: str
    evidence_mode: str
    permission_fingerprint: str
    provider_parameters: tuple[tuple[str, str], ...]
    generation: int

    def __post_init__(self) -> None:
        if not self.session_id or self.generation < 0:
            raise ValueError("A session and non-negative generation are required")


@dataclass(frozen=True, slots=True)
class ElementIdentity:
    owner: str
    element: str

    def __post_init__(self) -> None:
        if not self.owner or not self.element:
            raise ValueError("Element owner and identity must be nonempty")


@dataclass(frozen=True, slots=True)
class DisplayElement:
    identity: ElementIdentity
    context: ViewContext
    state: ElementStatus
    value: object | None = None
    provenance: str | None = None
    observed_at: datetime | None = None
    retrieved_at: datetime | None = None
    reason: str | None = None
    stale_value: object | None = None


class ProgressiveState:
    def __init__(self, context: ViewContext) -> None:
        self.context = context
        self._elements: dict[ElementIdentity, DisplayElement] = {}

    def get(self, identity: ElementIdentity) -> DisplayElement:
        return self._elements.get(identity, DisplayElement(identity, self.context, "not_requested"))

    def request(self, identity: ElementIdentity) -> None:
        if self.get(identity).state != "not_requested":
            raise ValueError("Only a not-requested element can be requested")
        self._elements[identity] = DisplayElement(identity, self.context, "pending")

    def publish(
        self,
        context: ViewContext,
        identity: ElementIdentity,
        state: TerminalStatus,
        *,
        value: object | None = None,
        provenance: str | None = None,
        observed_at: datetime | None = None,
        retrieved_at: datetime | None = None,
        reason: str | None = None,
    ) -> bool:
        if context != self.context:
            return False
        current = self.get(identity)
        if current.state != "pending":
            raise ValueError("Only a pending element can receive an outcome")
        if state not in ("ready", "unavailable", "empty", "failed"):
            raise ValueError("Invalid terminal state")
        if state == "ready" and value is None:
            raise ValueError("A ready element requires a value")
        if state != "ready" and value is not None:
            raise ValueError("Only ready elements can have a value")
        for timestamp in (observed_at, retrieved_at):
            if timestamp is not None and (
                state != "ready" or timestamp.tzinfo is None or timestamp.utcoffset() is None
            ):
                raise ValueError("Timestamps require a ready element and a time zone")
        if state == "failed" and not reason:
            raise ValueError("A failed element requires an actionable reason")
        self._elements[identity] = DisplayElement(
            identity,
            context,
            state,
            value=value,
            provenance=provenance if value is not None else current.provenance,
            observed_at=observed_at if value is not None else current.observed_at,
            retrieved_at=retrieved_at if value is not None else current.retrieved_at,
            reason=reason,
            stale_value=current.stale_value if state != "ready" else None,
        )
        return True

    def change_context(self, context: ViewContext) -> None:
        if context.session_id != self.context.session_id:
            raise ValueError("A session cannot adopt another session's context")
        if context != self.context:
            if context.generation <= self.context.generation:
                raise ValueError("A changed context requires a newer generation")
            self.context = context
            self._elements.clear()

    def refresh(
        self,
        identity: ElementIdentity,
        *,
        generation: int,
        allow_stale: bool = False,
        now: datetime | None = None,
    ) -> None:
        if generation <= self.context.generation:
            raise ValueError("Refresh generation must increase")
        now = now or datetime.now(UTC)
        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("Refresh time must include a time zone")
        previous = self.get(identity)
        self.change_context(replace(self.context, generation=generation))
        eligible = (
            allow_stale
            and previous.state == "ready"
            and previous.retrieved_at is not None
            and timedelta(0) <= now - previous.retrieved_at <= timedelta(hours=24)
        )
        stale_value = previous.value if eligible else None
        self._elements[identity] = DisplayElement(
            identity,
            self.context,
            "pending",
            provenance=previous.provenance if stale_value is not None else None,
            observed_at=previous.observed_at if stale_value is not None else None,
            retrieved_at=previous.retrieved_at if stale_value is not None else None,
            stale_value=stale_value,
        )
