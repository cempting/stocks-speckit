from dataclasses import replace
from datetime import UTC, date, datetime, timedelta

import pytest

from market_data.domain.company_evidence_reset import (
    CompanyEvidenceRequest,
    CompanyEvidenceResult,
    CompanyExecution,
    EvidenceCategory,
    EvidenceState,
    SelectedCompanyContext,
)


@pytest.fixture
def context() -> SelectedCompanyContext:
    return SelectedCompanyContext(
        instrument_id="instrument-a",
        listing_id="listing-a",
        company_id=None,
        provider_id="yfinance",
        provider_symbol="SYNTHA",
        catalog_revision="catalog-1",
        mapping_revision="mapping-1",
        association_revision="association-1",
        as_of=date(2026, 1, 15),
        detail_generation=1,
    )


def test_result_keeps_nullable_company_and_original_time(context: SelectedCompanyContext) -> None:
    request = CompanyEvidenceRequest(context, ("cash_flow", "business", "moat", "orders"))
    retrieved_at = datetime(2026, 1, 15, tzinfo=UTC)
    unavailable = EvidenceCategory("unavailable", reason="No explicit claim")
    result = CompanyEvidenceResult(
        request.context,
        "yfinance",
        retrieved_at,
        EvidenceCategory("available", evidence="reported cash flow"),
        EvidenceCategory("partial", evidence="description", reason="Publication date unknown"),
        unavailable,
        unavailable,
    )
    assert result.context.company_id is None
    assert result.retrieved_at == retrieved_at
    assert result.cash_flow.evidence == "reported cash flow"


@pytest.mark.parametrize(
    ("state", "evidence", "reason"),
    [
        ("available", None, None),
        ("failed", None, None),
        ("failed", "not a successful value", "error"),
        ("partial", "value", None),
        ("stale", "old value", "refresh failed"),
    ],
)
def test_invalid_category_states_are_rejected(
    state: EvidenceState, evidence: object | None, reason: str | None
) -> None:
    with pytest.raises(ValueError):
        EvidenceCategory(state, evidence, reason)


def test_stale_data_requires_age_and_failed_refresh() -> None:
    value = EvidenceCategory(
        "stale",
        evidence="old value",
        age=timedelta(hours=2),
        failed_refresh="provider timed out",
    )
    assert value.age == timedelta(hours=2)
    assert value.failed_refresh == "provider timed out"
    with pytest.raises(ValueError):
        replace(value, age=timedelta(seconds=-1))


def test_context_and_result_reject_inconsistent_identity(
    context: SelectedCompanyContext,
) -> None:
    with pytest.raises(ValueError, match="company_id"):
        replace(context, company_id="")
    with pytest.raises(ValueError, match="generation"):
        replace(context, detail_generation=-1)
    with pytest.raises(ValueError, match="duplicates"):
        CompanyEvidenceRequest(context, ("cash_flow", "cash_flow"))
    unavailable = EvidenceCategory("unavailable", reason="No explicit claim")
    with pytest.raises(ValueError, match="provider"):
        CompanyEvidenceResult(
            context, "another-provider", datetime(2026, 1, 15, tzinfo=UTC),
            unavailable, unavailable, unavailable, unavailable,
        )
    with pytest.raises(ValueError, match="UTC"):
        CompanyEvidenceResult(
            context, "yfinance", datetime(2026, 1, 15),
            unavailable, unavailable, unavailable, unavailable,
        )


def test_queued_time_does_not_consume_execution_deadline(
    context: SelectedCompanyContext,
) -> None:
    request = CompanyEvidenceRequest(context, ("cash_flow",))
    queued = CompanyExecution(request, "annual", 1, "queued")
    assert queued.deadline is None
    assert not queued.holds_slot
    running = replace(queued, state="running", started_at=100.0)
    assert running.deadline == 110.0
    assert running.holds_slot


def test_timeout_fences_late_results_without_releasing_slot(
    context: SelectedCompanyContext,
) -> None:
    request = CompanyEvidenceRequest(context, ("cash_flow",))
    running = CompanyExecution(request, "annual", 1, "running", started_at=100.0)
    assert running.accepts_result(request, 1, now=109.9)
    assert not running.accepts_result(request, 1, now=110.0)
    assert not running.accepts_result(request, 1, now=float("nan"))
    assert not running.accepts_result(request, 2, now=101.0)
    changed_request = replace(request, context=replace(context, detail_generation=2))
    assert not running.accepts_result(changed_request, 1, now=101.0)
    timed_out = replace(running, state="stopping", timed_out=True)
    assert not timed_out.accepts_result(request, 1, now=111.0)
    assert timed_out.holds_slot
    assert not replace(timed_out, state="stopped").holds_slot


def test_execution_rejects_impossible_timing(context: SelectedCompanyContext) -> None:
    request = CompanyEvidenceRequest(context, ("cash_flow",))
    with pytest.raises(ValueError, match="queued"):
        CompanyExecution(request, "annual", 1, "queued", started_at=100.0)
    with pytest.raises(ValueError, match="execution start"):
        CompanyExecution(request, "annual", 1, "running")
    with pytest.raises(ValueError, match="timed-out"):
        CompanyExecution(request, "annual", 1, "running", started_at=100.0, timed_out=True)
