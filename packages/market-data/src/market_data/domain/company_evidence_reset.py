"""Request, result and execution records for replacement company evidence."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from math import isfinite
from typing import Literal

EvidenceState = Literal[
    "loading", "available", "partial", "unavailable", "failed", "stale", "identity_limited"
]
EvidenceCategoryName = Literal["cash_flow", "business", "moat", "orders"]
CompanyOperation = Literal["profile", "annual", "quarterly"]
ExecutionState = Literal["queued", "running", "stopping", "stopped"]


def _require_text(value: object, field: str) -> None:
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise ValueError(f"{field} must be nonempty text")


@dataclass(frozen=True, slots=True)
class SelectedCompanyContext:
    instrument_id: str
    listing_id: str
    company_id: str | None
    provider_id: str
    provider_symbol: str
    catalog_revision: str
    mapping_revision: str
    association_revision: str
    as_of: date
    detail_generation: int

    def __post_init__(self) -> None:
        for field in (
            "instrument_id", "listing_id", "provider_id", "provider_symbol",
            "catalog_revision", "mapping_revision", "association_revision",
        ):
            _require_text(getattr(self, field), field)
        if self.company_id is not None:
            _require_text(self.company_id, "company_id")
        if isinstance(self.as_of, datetime):
            raise ValueError("as_of must be a date")
        if self.detail_generation < 0:
            raise ValueError("detail_generation must be nonnegative")


@dataclass(frozen=True, slots=True)
class CompanyEvidenceRequest:
    context: SelectedCompanyContext
    categories: tuple[EvidenceCategoryName, ...]
    parameters: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        allowed = {"cash_flow", "business", "moat", "orders"}
        if not self.categories or any(category not in allowed for category in self.categories):
            raise ValueError("categories must contain known evidence categories")
        if len(set(self.categories)) != len(self.categories):
            raise ValueError("categories must not contain duplicates")
        names: set[str] = set()
        for name, value in self.parameters:
            _require_text(name, "parameter name")
            _require_text(value, "parameter value")
            if name in names:
                raise ValueError("parameter names must be unique")
            names.add(name)


@dataclass(frozen=True, slots=True)
class EvidenceCategory:
    state: EvidenceState
    evidence: object | None = None
    reason: str | None = None
    age: timedelta | None = None
    failed_refresh: str | None = None

    def __post_init__(self) -> None:
        if self.state not in (
            "loading", "available", "partial", "unavailable", "failed", "stale",
            "identity_limited",
        ):
            raise ValueError("unknown evidence state")
        has_evidence = self.state in ("available", "partial", "stale")
        if has_evidence != (self.evidence is not None):
            raise ValueError("evidence must be present only for available, partial or stale data")
        if self.reason is not None:
            _require_text(self.reason, "reason")
        if self.state in ("loading", "partial", "unavailable", "failed", "identity_limited"):
            _require_text(self.reason, "reason")
        if self.state == "stale":
            if self.age is None or self.age < timedelta(0):
                raise ValueError("stale evidence must have a nonnegative age")
            _require_text(self.failed_refresh, "failed_refresh")
        elif self.age is not None or self.failed_refresh is not None:
            raise ValueError("age and failed_refresh are only valid for stale evidence")


@dataclass(frozen=True, slots=True)
class CompanyEvidenceResult:
    context: SelectedCompanyContext
    provider: str
    retrieved_at: datetime
    cash_flow: EvidenceCategory
    business: EvidenceCategory
    moat: EvidenceCategory
    orders: EvidenceCategory

    def __post_init__(self) -> None:
        _require_text(self.provider, "provider")
        if self.provider != self.context.provider_id:
            raise ValueError("provider must match the selected context")
        if self.retrieved_at.utcoffset() != UTC.utcoffset(self.retrieved_at):
            raise ValueError("retrieved_at must be timezone-aware UTC")


@dataclass(frozen=True, slots=True)
class CompanyExecution:
    request: CompanyEvidenceRequest
    operation: CompanyOperation
    generation: int
    state: ExecutionState
    started_at: float | None = None
    timed_out: bool = False

    def __post_init__(self) -> None:
        if self.operation not in ("profile", "annual", "quarterly"):
            raise ValueError("unknown company operation")
        if self.state not in ("queued", "running", "stopping", "stopped"):
            raise ValueError("unknown execution state")
        if self.generation < 0:
            raise ValueError("generation must be nonnegative")
        if self.started_at is not None and not isfinite(self.started_at):
            raise ValueError("started_at must be finite")
        if self.state == "queued" and self.started_at is not None:
            raise ValueError("queued work cannot have started")
        if self.state in ("running", "stopping") and self.started_at is None:
            raise ValueError("active work must have an execution start")
        if self.timed_out and (
            self.started_at is None or self.state not in ("stopping", "stopped")
        ):
            raise ValueError("timed-out work must have started and be stopping or stopped")

    @property
    def deadline(self) -> float | None:
        return None if self.started_at is None else self.started_at + 10.0

    @property
    def holds_slot(self) -> bool:
        return self.state in ("running", "stopping")

    def accepts_result(
        self, request: CompanyEvidenceRequest, generation: int, *, now: float
    ) -> bool:
        return (
            self.state == "running"
            and not self.timed_out
            and self.started_at is not None
            and isfinite(now)
            and self.started_at <= now < self.started_at + 10.0
            and self.request == request
            and self.generation == generation
        )
