from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from enum import StrEnum
from typing import Any, Literal, Protocol

import pandas as pd

from market_data.domain.catalog import Listing, Scope
from market_data.domain.company_evidence import EvidenceUse, SourceAssessment
from market_data.domain.models import ClassificationNode, Market
from market_data.domain.proxies import DocumentedRepresentation


@dataclass(frozen=True, slots=True)
class DataPointRequest:
    data_point: str
    market_id: str
    identifiers: tuple[str, ...]
    frequency: str
    start: date
    end: date
    currency: str
    return_basis: str

    def __post_init__(self) -> None:
        if not self.data_point.strip() or not self.market_id.strip():
            raise ValueError("data point and market ID must not be empty")
        if not self.identifiers or any(not identifier.strip() for identifier in self.identifiers):
            raise ValueError("at least one non-empty identifier is required")
        if self.end < self.start:
            raise ValueError("request end date must not precede its start")
        if (
            len(self.currency) != 3
            or not self.currency.isascii()
            or not self.currency.isalpha()
            or not self.currency.isupper()
        ):
            raise ValueError("currency must be a three-letter ISO 4217 code")
        if not self.frequency.strip() or not self.return_basis.strip():
            raise ValueError("frequency and return basis must not be empty")


@dataclass(frozen=True, slots=True)
class ProviderCapability:
    data_point: str
    markets: frozenset[str]
    frequencies: frozenset[str]
    currencies: frozenset[str]
    return_bases: frozenset[str]
    identifiers: frozenset[str] | None = None
    excluded_identifiers: frozenset[str] = frozenset()
    effective_from: date | None = None
    effective_to: date | None = None
    available_on: date | None = None

    def __post_init__(self) -> None:
        if (
            self.effective_from is not None
            and self.effective_to is not None
            and self.effective_to < self.effective_from
        ):
            raise ValueError("capability effective end must not precede its start")

    def covers(self, request: DataPointRequest) -> bool:
        return (
            self.data_point == request.data_point
            and request.market_id in self.markets
            and request.frequency in self.frequencies
            and request.currency in self.currencies
            and request.return_basis in self.return_bases
            and (self.identifiers is None or set(request.identifiers).issubset(self.identifiers))
            and not self.excluded_identifiers.intersection(request.identifiers)
            and (self.effective_from is None or request.start >= self.effective_from)
            and (self.effective_to is None or request.end <= self.effective_to)
            and (self.available_on is None or request.end <= self.available_on)
        )


class SelectionReason(StrEnum):
    CANONICAL_SCHEMA = "CANONICAL_SCHEMA"
    REQUESTED_COVERAGE = "REQUESTED_COVERAGE"
    CONFIGURED_PRIORITY = "CONFIGURED_PRIORITY"
    PROVIDER_ID = "PROVIDER_ID"


@dataclass(frozen=True, slots=True)
class ProviderCandidate:
    provider_id: str
    provider: "MarketDataProvider"
    capability: ProviderCapability
    configured_priority: int
    canonical_schema_compatible: bool = True
    coverage_days: int = 0


@dataclass(frozen=True, slots=True)
class ProviderSelection:
    selected: ProviderCandidate
    alternatives: tuple[ProviderCandidate, ...]
    reason: SelectionReason


@dataclass(frozen=True, slots=True)
class PriceRequestContext:
    listing: Listing
    mapping_revision: str
    assessment: SourceAssessment | None
    intended_uses: tuple[EvidenceUse, ...]

    def validate_listing(
        self,
        *,
        symbol: str,
        current_mapping_revision: str | None,
        current_listing: Listing | None,
    ) -> None:
        if (
            #not self.listing.eligible or
            not self.listing.provider_symbol
            or self.listing.provider_symbol != symbol
            #or not self.mapping_revision.strip()
            #or self.mapping_revision != current_mapping_revision
            or current_listing is None
            #or not current_listing.eligible
            or current_listing != self.listing
        ):
            raise ValueError("Price requests require the current verified listing and mapping")

    def validate_for(
        self,
        *,
        provider_id: str,
        symbol: str,
        as_of: date,
        current_assessment: SourceAssessment | None,
        current_mapping_revision: str | None,
        current_listing: Listing | None,
        required_uses: tuple[EvidenceUse, ...],
    ) -> None:
        self.validate_listing(
            symbol=symbol,
            current_mapping_revision=current_mapping_revision,
            current_listing=current_listing,
        )
        # Price-source permission checks; currently bypassed by PriceRequestAuthority.
        if (
            self.assessment is None
            or self.assessment.source_id != provider_id
            or self.assessment.role != "price"
            or current_assessment is None
            or current_assessment != self.assessment
        ):
            raise PermissionError("Current reviewed price-source assessment is required")
        if (
            not required_uses
            or not set(required_uses).issubset(self.intended_uses)
            or any(
                not current_assessment.permits(use, as_of, role="price")
                for use in self.intended_uses
            )
        ):
            raise PermissionError("Price-source assessment does not permit the required uses")


@dataclass(frozen=True, slots=True)
class UserPriceRequestContext:
    scope: Scope
    node_id: str
    symbol: str
    effective_from: date
    as_of: date
    mapping_revision: str
    intended_uses: tuple[EvidenceUse, ...]


MarketDataContext = PriceRequestContext | UserPriceRequestContext


class PriceRequestIntent(StrEnum):
    ACQUIRE = "acquire"
    REFRESH = "refresh"
    RETRY = "retry"
    DIAGNOSTIC = "diagnostic"


@dataclass(frozen=True, slots=True)
class PriceRequestIdentity:
    provider_id: str
    listing_id: str
    symbol: str
    mapping_revision: str
    assessment_fingerprint: str
    intended_uses: tuple[EvidenceUse, ...]
    start: date
    end: date
    interval: str
    adjusted: bool
    actions: bool
    schema_revision: str

    def __post_init__(self) -> None:
        for value in (
            self.provider_id,
            self.listing_id,
            self.mapping_revision,
            self.assessment_fingerprint,
            self.interval,
            self.schema_revision,
        ):
            if not value.strip() or value != value.strip():
                raise ValueError("Price request identity fields must be nonempty canonical text")
        if not self.symbol or self.symbol != self.symbol.strip().upper():
            raise ValueError("Price request symbol must be canonical uppercase")
        if self.end < self.start:
            raise ValueError("Price request end must not precede its start")
        if not self.intended_uses or len(set(self.intended_uses)) != len(self.intended_uses):
            raise ValueError("Price request intended uses must be nonempty and unique")
        if any(
            use not in (
                "collection",
                "display",
                "normalized_retention",
                "raw_retention",
                "derived_use",
            )
            for use in self.intended_uses
        ):
            raise ValueError("Price request contains an unknown intended use")


@dataclass(frozen=True, slots=True)
class PriceRequestOutcome:
    identity: PriceRequestIdentity
    state: Literal["available", "unavailable", "error"]
    history: pd.DataFrame | None = field(default=None, repr=False, compare=False)
    reason: str | None = None
    retrieved_at: datetime | None = None
    provider_observed_at: datetime | None = None
    provider_published_at: datetime | None = None

    def __post_init__(self) -> None:
        if self.state not in ("available", "unavailable", "error"):
            raise ValueError("Unknown price outcome state")
        if self.state == "available":
            if self.history is None or self.history.empty or self.retrieved_at is None:
                raise ValueError("Available prices require history and actual retrieval time")
            if self.reason is not None:
                raise ValueError("Available prices cannot have a failure reason")
        elif not self.reason or not self.reason.strip() or self.history is not None:
            raise ValueError("Non-successful prices require a reason and no history")
        elif self.retrieved_at is not None:
            raise ValueError("Non-successful prices cannot have a successful retrieval time")
        for timestamp in (
            self.retrieved_at,
            self.provider_observed_at,
            self.provider_published_at,
        ):
            if timestamp is not None and (
                timestamp.tzinfo is None or timestamp.utcoffset() != UTC.utcoffset(None)
            ):
                raise ValueError("Price outcome timestamps must be UTC-aware")


def select_provider(candidates: tuple[ProviderCandidate, ...]) -> ProviderSelection:
    if not candidates:
        raise ValueError("at least one provider candidate is required")
    ordered = tuple(
        sorted(
            candidates,
            key=lambda candidate: (
                not candidate.canonical_schema_compatible,
                -candidate.coverage_days,
                candidate.configured_priority,
                candidate.provider_id,
            ),
        )
    )
    first, *alternatives = ordered
    reason = SelectionReason.PROVIDER_ID
    if alternatives:
        second = alternatives[0]
        if first.canonical_schema_compatible != second.canonical_schema_compatible:
            reason = SelectionReason.CANONICAL_SCHEMA
        elif first.coverage_days != second.coverage_days:
            reason = SelectionReason.REQUESTED_COVERAGE
        elif first.configured_priority != second.configured_priority:
            reason = SelectionReason.CONFIGURED_PRIORITY
    return ProviderSelection(first, tuple(alternatives), reason)


class MarketDataProvider(Protocol):
    provider_id: str

    def fetch_daily_history(
        self,
        symbols: tuple[str, ...],
        *,
        start: date,
        end: date,
        force: bool = False,
        context: tuple[MarketDataContext, ...] = (),
        intent: str = "acquire",
    ) -> dict[str, pd.DataFrame]: ...


class MarketDataProviderCatalog(Protocol):
    def discover(self, request: DataPointRequest) -> tuple[ProviderCandidate, ...]: ...


class SnapshotRepository(Protocol):
    def load_latest(self) -> "SnapshotReference": ...

    def load(self, snapshot_id: str) -> dict[str, pd.DataFrame]: ...

    def publish(
        self,
        *,
        snapshot_id: str,
        as_of: date,
        markets: tuple[str, ...],
        ruleset_version: str,
        tables: dict[str, pd.DataFrame],
        sources: tuple[dict[str, str | None], ...],
    ) -> "SnapshotReference": ...


@dataclass(frozen=True, slots=True)
class SnapshotReference:
    snapshot_id: str
    as_of: date
    manifest_checksum: str
    ruleset_version: str | None = None
    source_id: str | None = None


@dataclass(frozen=True, slots=True)
class WeeklyPriceHistory:
    instrument_id: str
    currency: str
    return_basis: str
    closes: pd.Series
    source_id: str
    available_on: date


@dataclass(frozen=True, slots=True)
class WeeklyMarketInputs:
    market: Market
    as_of: date
    classifications: tuple[ClassificationNode, ...]
    representations: tuple[DocumentedRepresentation, ...]
    histories: dict[str, WeeklyPriceHistory]
    classification_version: str
    representation_version: str
    source_id: str


class WeeklyInputProvider(Protocol):
    provider_id: str

    def weekly_inputs(self, market_id: str, *, as_of: date) -> WeeklyMarketInputs: ...


class WeeklySnapshotRepository(Protocol):
    def publish_weekly(
        self,
        *,
        snapshot_id: str,
        market_id: str,
        level: str,
        as_of: date,
        benchmark_id: str,
        currency: str,
        return_basis: str,
        classification_version: str,
        representation_version: str,
        ruleset_version: str,
        tables: dict[str, pd.DataFrame],
        sources: tuple[dict[str, str | None], ...],
    ) -> SnapshotReference: ...

    def load_weekly(self, snapshot_id: str) -> tuple[dict[str, Any], dict[str, pd.DataFrame]]: ...

    def load_latest_weekly(self, market_id: str, level: str) -> SnapshotReference: ...
