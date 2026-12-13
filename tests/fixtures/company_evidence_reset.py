"""Synthetic issuer and provider inputs for the company-evidence reset tests."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

import pandas as pd

from tests.fixtures.progressive_loading import ControlledProvider


@dataclass(frozen=True)
class IssuerReference:
    instrument_id: str
    listing_id: str
    symbol: str
    company_id: str
    regulator_id: str
    domain: str
    source: str
    effective_from: date


@dataclass
class FixtureClock:
    current: datetime = datetime(2026, 1, 15, 12, 0, tzinfo=UTC)

    def now(self) -> datetime:
        return self.current

    def advance(self, delta: timedelta) -> None:
        if delta < timedelta(0):
            raise ValueError("fixture clock cannot move backwards")
        self.current += delta


@dataclass
class EvidenceFixture:
    clock: FixtureClock
    provider: ControlledProvider
    references: tuple[IssuerReference, IssuerReference]
    conflicting_reference: IssuerReference


def create_evidence_fixture() -> EvidenceFixture:
    """Create fresh deterministic provider outcomes without using a network."""
    first = IssuerReference(
        "instrument-a",
        "listing-a",
        "SYNTHA",
        "issuer-a",
        "0000000001",
        "issuer-a.example",
        "independent-regulator-reference-a",
        date(2020, 1, 1),
    )
    second = IssuerReference(
        "instrument-b",
        "listing-b",
        "SYNTHB",
        "issuer-b",
        "0000000002",
        "issuer-b.example",
        "independent-regulator-reference-b",
        date(2020, 1, 1),
    )
    conflicting = IssuerReference(
        first.instrument_id,
        first.listing_id,
        first.symbol,
        second.company_id,
        second.regulator_id,
        second.domain,
        "independent-conflicting-reference",
        first.effective_from,
    )
    provider = ControlledProvider()
    for reference, amount in ((first, 120.0), (second, -40.0)):
        outcomes: dict[str, object] = {
            "profile": {
                "symbol": reference.symbol,
                "cik": reference.regulator_id,
                "website": f"https://{reference.domain}",
                "longBusinessSummary": f"Synthetic description of {reference.company_id}.",
            },
            "annual": pd.DataFrame(
                {pd.Timestamp("2025-12-31"): [amount * 4]},
                index=["Operating Cash Flow"],
            ),
            "quarterly": pd.DataFrame(
                {pd.Timestamp("2025-12-31"): [amount]},
                index=["Operating Cash Flow"],
            ),
            "history": pd.DataFrame(
                {"close": [100.0, 101.0], "volume": [1_000.0, 1_100.0]},
                index=pd.to_datetime(["2026-01-13", "2026-01-14"]),
            ),
        }
        for component, outcome in outcomes.items():
            provider.hold(component, reference.symbol)
            provider.resolve(component, reference.symbol, value=outcome)
    return EvidenceFixture(FixtureClock(), provider, (first, second), conflicting)
