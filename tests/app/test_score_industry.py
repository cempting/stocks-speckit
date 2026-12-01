from dataclasses import dataclass, replace
from datetime import date
from types import SimpleNamespace

import pytest

from market_data.domain.catalog import Scope
from market_data.domain.fundamentals import FundamentalRequest
from market_data.domain.peer_scores import PeerFacts
from market_data.domain.stock_selection import MembershipEntry
from market_leadership.application import score_industry as scoring
from market_leadership.application.score_industry import IndustryScoreResult
from market_leadership.infrastructure.provider_errors import ProviderRequestError

CUTOFF = date(2026, 10, 30)
SCOPE = Scope("US", "TEST_CLASSIFICATION", "TEST_VERSION")


@dataclass(frozen=True)
class _Node:
    node_id: str
    node_type: str
    name: str


@dataclass(frozen=True)
class _Row:
    instrument_id: str
    listing: SimpleNamespace


class _Snapshot:
    def __init__(
        self,
        *,
        industry_count: int = 6,
        industry_path: bool = True,
        sector_count: int = 6,
        extra_sector_only: int = 0,
    ):
        self.sector = _Node("sector-tech", "sector", "Technology")
        self.industry = _Node("industry-cloud", "industry", "Cloud")
        self.nodes = (self.sector, self.industry) if industry_path else (self.sector,)
        self.sector_rows = self._rows(sector_count) + tuple(
            _Row(
                f"sector-only-{index}",
                SimpleNamespace(listing_id=f"sector-listing-{index}"),
            )
            for index in range(extra_sector_only)
        )
        self.industry_rows = self._rows(industry_count)
        self.paths = {
            "instrument-0": SimpleNamespace(
                hierarchy=self.nodes,
            )
        }
        self.member_calls: list[str] = []
        node_rows = [(self.sector, self.sector_rows)]
        if industry_path:
            node_rows.append((self.industry, self.industry_rows))
        self.entries = {
            node.node_id: {
                row.instrument_id: MembershipEntry(
                    row.instrument_id,
                    None,
                    f"SYM_{row.instrument_id}",
                    row.instrument_id,
                    "TESTEX",
                    "USD",
                    self.sector.node_id,
                    self.sector.name,
                    node.node_id,
                    node.name,
                    date(2020, 1, 1),
                    None,
                )
                for row in rows
            }
            for node, rows in node_rows
        }

    @staticmethod
    def _rows(count: int) -> tuple[_Row, ...]:
        return tuple(
            _Row(
                f"instrument-{index}",
                SimpleNamespace(listing_id=f"listing-{index}"),
            )
            for index in range(count)
        )

    def active_nodes(self, _scope, _as_of):
        return self.nodes

    def memberships_for_instrument(self, _scope, instrument_id, _as_of):
        return (self.paths[instrument_id],) if instrument_id in self.paths else ()

    def members(self, _scope, node_id, _as_of):
        self.member_calls.append(node_id)
        return self.sector_rows if node_id == self.sector.node_id else self.industry_rows

    def cohort_fingerprint(self, _scope, node_id, _as_of):
        return f"fingerprint-{node_id}"


def _facts(instrument_id: str, *, unavailable: bool = False) -> PeerFacts:
    return PeerFacts(
        instrument_id=instrument_id,
        facts_available_on=None if unavailable else date(2025, 12, 31),
        current_ttm_start=date(2025, 1, 1),
        current_ttm_end=date(2025, 12, 31),
        prior_ttm_start=date(2024, 1, 2),
        prior_ttm_end=date(2024, 12, 31),
        net_income=10.0,
        revenue=100.0,
        prior_revenue=90.0,
        opening_equity=50.0,
        closing_equity=60.0,
        diluted_eps=2.0,
        prior_diluted_eps=1.0,
        operating_cash_flow=20.0,
        prior_operating_cash_flow=15.0,
        positive_capex_outflow=5.0,
        market_cap=100.0,
        market_cap_date=date(2025, 12, 31),
        currency="USD",
        market_cap_currency="USD",
        unavailable_reason="Publication date is unverified." if unavailable else None,
    )


def _configure_scoring(
    monkeypatch,
    snapshot,
    *,
    unavailable_ids=(),
    error_ids=(),
    processing_error_ids=(),
):
    all_ids = {
        row.instrument_id
        for row in (*snapshot.sector_rows, *snapshot.industry_rows)
    }
    facts = {
        instrument_id: _facts(instrument_id, unavailable=instrument_id in unavailable_ids)
        for instrument_id in all_ids
    }
    monkeypatch.setattr(
        scoring,
        "membership_entry",
        lambda _snapshot, row, _as_of, *, selected_node_id: snapshot.entries[
            selected_node_id
        ].get(row.instrument_id),
        raising=False,
    )
    def adapt(_bundle, *, instrument_id):
        if instrument_id in processing_error_ids:
            raise ValueError("controlled peer processing failure")
        return facts[instrument_id]

    monkeypatch.setattr(scoring, "adapt_yfinance_peer_facts", adapt)

    def loader(request: FundamentalRequest, *, refresh=False):
        del refresh
        if request.symbol == "SYM_INSTRUMENT-0" and "instrument-0" in error_ids:
            raise ProviderRequestError(
                "yfinance",
                "controlled acquisition failure",
                retryable=False,
            )
        return SimpleNamespace(
            fingerprint=f"facts-{request.symbol}",
            market_cap=100.0,
            market_cap_as_of=date(2025, 12, 31),
        )

    return loader


def _select(snapshot, loader):
    return scoring.score_selected_stock(
        snapshot,
        scope=SCOPE,
        instrument_id="instrument-0",
        listing_id="listing-0",
        as_of=CUTOFF,
        industry_id="industry-cloud" if snapshot.industry.node_id in snapshot.entries else None,
        loader=loader,
    )


def test_available_industry_score_uses_only_the_verified_industry_cohort(monkeypatch):
    snapshot = _Snapshot()
    loader = _configure_scoring(monkeypatch, snapshot)

    selected = _select(snapshot, loader)

    assert selected.state == "available"
    assert selected.context.comparison_level == "industry"
    assert selected.context.comparison_node_id == "industry-cloud"
    assert selected.context.eligible_instrument_ids == tuple(
        row.instrument_id for row in snapshot.industry_rows
    )
    assert selected.score.instrument_id == "instrument-0"
    assert snapshot.member_calls == ["industry-cloud"]


def test_industry_evidence_insufficiency_falls_back_to_complete_sector_cohort(monkeypatch):
    snapshot = _Snapshot(industry_count=2)
    loader = _configure_scoring(monkeypatch, snapshot)

    selected = _select(snapshot, loader)

    assert selected.state == "available"
    assert selected.context.comparison_level == "sector"
    assert selected.context.comparison_node_id == "sector-tech"
    assert selected.context.eligible_instrument_ids == tuple(
        row.instrument_id for row in snapshot.sector_rows
    )
    assert selected.score.scorecard.quality.metrics[0].valid_peer_count == 6
    assert selected.fallback_reason
    assert snapshot.member_calls == ["industry-cloud", "sector-tech"]


def test_missing_verified_industry_uses_verified_sector_cohort(monkeypatch):
    snapshot = _Snapshot(industry_path=False)
    loader = _configure_scoring(monkeypatch, snapshot)

    selected = _select(snapshot, loader)

    assert selected.state == "available"
    assert selected.context.comparison_level == "sector"
    assert selected.context.comparison_node_id == "sector-tech"
    assert selected.fallback_reason
    assert snapshot.member_calls == ["sector-tech"]


def test_insufficient_evidence_without_a_complete_sector_score_stays_insufficient(
    monkeypatch,
):
    snapshot = _Snapshot(industry_count=2, sector_count=2)
    loader = _configure_scoring(monkeypatch, snapshot)

    selected = _select(snapshot, loader)

    assert selected.state == "insufficient"
    assert selected.context.comparison_level == "sector"
    assert selected.score.scorecard.quality.value is None
    assert "Fewer than 5 valid peers" in selected.reason


@pytest.mark.parametrize(
    ("unavailable_ids", "error_ids", "expected_state"),
    [
        ({"instrument-0"}, set(), "unavailable"),
        (set(), {"instrument-0"}, "error"),
    ],
)
def test_industry_source_unavailability_or_errors_do_not_trigger_fallback(
    monkeypatch,
    unavailable_ids,
    error_ids,
    expected_state,
):
    snapshot = _Snapshot()
    loader = _configure_scoring(
        monkeypatch,
        snapshot,
        unavailable_ids=unavailable_ids,
        error_ids=error_ids,
    )

    selected = _select(snapshot, loader)

    assert selected.state == expected_state
    assert selected.context.comparison_level == "industry"
    assert snapshot.member_calls == ["industry-cloud"]


def test_peer_processing_error_is_not_hidden_by_sector_fallback(monkeypatch):
    snapshot = _Snapshot(industry_count=5)
    loader = _configure_scoring(
        monkeypatch,
        snapshot,
        processing_error_ids={"instrument-1"},
    )

    selected = _select(snapshot, loader)

    assert selected.state == "error"
    assert selected.context.comparison_level == "industry"
    assert "controlled peer processing failure" in selected.reason
    assert snapshot.member_calls == ["industry-cloud"]


def test_context_fingerprint_separates_cohort_level_node_cutoff_and_basis(monkeypatch):
    snapshot = _Snapshot(industry_count=2)
    loader = _configure_scoring(monkeypatch, snapshot)

    selected = _select(snapshot, loader)

    assert selected.context.comparison_level == "sector"
    assert selected.context.membership_as_of == CUTOFF
    assert selected.context.observation_basis == scoring.PEER_OBSERVATION_BASIS
    assert selected.context.cohort_fingerprint == "fingerprint-sector-tech"
    assert selected.score is not None
    assert len(set(selected.context.eligible_listing_ids)) == len(
        selected.context.eligible_listing_ids
    )
    result = IndustryScoreResult(
        CUTOFF,
        selected.context.eligible_instrument_ids,
        (selected.score,),
        selected.context.cohort_fingerprint,
        selected.context,
    )
    original_fingerprint = result.result_fingerprint
    alternate_context = replace(
        selected.context,
        comparison_level="industry",
        comparison_node_id="industry-alt",
        comparison_name="Different cohort",
    )
    alternate_result = IndustryScoreResult(
        CUTOFF,
        alternate_context.eligible_instrument_ids,
        (selected.score,),
        alternate_context.cohort_fingerprint,
        alternate_context,
    )
    assert original_fingerprint != alternate_result.result_fingerprint
    cutoff_context = replace(
        selected.context,
        analysis_cutoff=date(2026, 10, 29),
        membership_as_of=date(2026, 10, 29),
    )
    cutoff_result = IndustryScoreResult(
        date(2026, 10, 29),
        cutoff_context.eligible_instrument_ids,
        (selected.score,),
        cutoff_context.cohort_fingerprint,
        cutoff_context,
    )
    assert original_fingerprint != cutoff_result.result_fingerprint


def _contained(snapshot, loader):
    return scoring.score_contained_list(
        snapshot,
        scope=SCOPE,
        instrument_id="instrument-0",
        listing_id="listing-0",
        as_of=CUTOFF,
        industry_id=(
            "industry-cloud" if snapshot.industry.node_id in snapshot.entries else None
        ),
        loader=loader,
    )


def _forbid_per_row_scoring(monkeypatch):
    def forbidden(*_args, **_kwargs):
        raise AssertionError(
            "contained-list scoring must not call score_selected_stock"
        )

    monkeypatch.setattr(scoring, "score_selected_stock", forbidden)


def _spy_cohort_calculations(monkeypatch):
    calls: list[tuple[str, ...]] = []
    original = scoring.score_industry

    def spy(members, **kwargs):
        calls.append(tuple(entry.instrument_id for entry in members))
        return original(members, **kwargs)

    monkeypatch.setattr(scoring, "score_industry", spy)
    return calls, original


def _assert_cohort_identity(result, *, level: str, node_id: str, fingerprint: str):
    assert result.context is not None
    assert result.context.comparison_level == level
    assert result.context.comparison_level in {"industry", "sector"}
    assert result.context.comparison_node_id == node_id
    assert result.context.membership_as_of == CUTOFF
    assert result.analysis_cutoff == CUTOFF
    assert result.context.analysis_cutoff == CUTOFF
    assert result.context.cohort_fingerprint == fingerprint
    assert result.cohort_fingerprint == fingerprint
    assert result.context.rules_revision == scoring.PEER_SCORE_RULES_REVISION
    assert result.context.observation_basis == scoring.PEER_OBSERVATION_BASIS
    assert result.context.eligible_instrument_ids == result.eligible_instrument_ids
    assert result.result_fingerprint


def test_contained_list_scores_the_complete_industry_cohort_once(monkeypatch):
    snapshot = _Snapshot(extra_sector_only=2)
    loader = _configure_scoring(monkeypatch, snapshot)
    _forbid_per_row_scoring(monkeypatch)
    calls, _original = _spy_cohort_calculations(monkeypatch)

    result = _contained(snapshot, loader)

    industry_ids = tuple(row.instrument_id for row in snapshot.industry_rows)
    assert calls == [industry_ids]
    assert snapshot.member_calls == ["industry-cloud"]
    assert result.eligible_instrument_ids == industry_ids
    assert result.context.eligible_listing_ids == tuple(
        (row.instrument_id, row.listing.listing_id) for row in snapshot.industry_rows
    )
    assert tuple(stock.instrument_id for stock in result.stocks) == industry_ids
    assert all(stock.state == "available" for stock in result.stocks)
    assert {stock.scorecard.quality.metrics[0].valid_peer_count for stock in result.stocks} == {
        len(industry_ids)
    }
    assert "sector-only-0" not in result.eligible_instrument_ids
    _assert_cohort_identity(
        result,
        level="industry",
        node_id="industry-cloud",
        fingerprint="fingerprint-industry-cloud",
    )


def test_contained_list_falls_back_once_when_industry_is_insufficient(monkeypatch):
    snapshot = _Snapshot(industry_count=2, sector_count=6, extra_sector_only=2)
    loader = _configure_scoring(monkeypatch, snapshot)
    _forbid_per_row_scoring(monkeypatch)
    calls, original = _spy_cohort_calculations(monkeypatch)

    result = _contained(snapshot, loader)

    sector_ids = tuple(row.instrument_id for row in snapshot.sector_rows)
    industry_ids = tuple(row.instrument_id for row in snapshot.industry_rows)
    assert calls == [industry_ids, sector_ids]
    assert snapshot.member_calls == ["industry-cloud", "sector-tech"]
    assert result.eligible_instrument_ids == sector_ids
    assert "sector-only-0" in result.eligible_instrument_ids
    assert "sector-only-1" in result.eligible_instrument_ids
    assert all(stock.state == "available" for stock in result.stocks)
    assert {stock.scorecard.quality.metrics[0].valid_peer_count for stock in result.stocks} == {8}
    direct_sector = original(
        tuple(
            snapshot.entries[snapshot.sector.node_id][row.instrument_id]
            for row in snapshot.sector_rows
        ),
        cutoff=CUTOFF,
        loader=loader,
    )
    direct_industry = original(
        tuple(
            snapshot.entries[snapshot.industry.node_id][row.instrument_id]
            for row in snapshot.industry_rows
        ),
        cutoff=CUTOFF,
        loader=loader,
    )
    result_by_id = {stock.instrument_id: stock for stock in result.stocks}
    for stock in direct_sector.stocks:
        chosen = result_by_id[stock.instrument_id].scorecard.quality.metrics[0]
        sector_metric = stock.scorecard.quality.metrics[0]
        assert chosen.percentile == sector_metric.percentile
        assert chosen.valid_peer_count == sector_metric.valid_peer_count
    industry_metric = direct_industry.stocks[0].scorecard.quality.metrics[0]
    assert industry_metric.valid_peer_count == 2
    assert industry_metric.percentile is None
    assert result_by_id["instrument-0"].scorecard.quality.metrics[0].percentile is not None
    _assert_cohort_identity(
        result,
        level="sector",
        node_id="sector-tech",
        fingerprint="fingerprint-sector-tech",
    )


def test_contained_list_uses_sector_once_when_verified_industry_is_absent(monkeypatch):
    snapshot = _Snapshot(industry_path=False, sector_count=6)
    loader = _configure_scoring(monkeypatch, snapshot)
    _forbid_per_row_scoring(monkeypatch)
    calls, _original = _spy_cohort_calculations(monkeypatch)

    result = _contained(snapshot, loader)

    sector_ids = tuple(row.instrument_id for row in snapshot.sector_rows)
    assert calls == [sector_ids]
    assert snapshot.member_calls == ["sector-tech"]
    assert result.eligible_instrument_ids == sector_ids
    assert tuple(stock.instrument_id for stock in result.stocks) == sector_ids
    assert all(stock.state == "available" for stock in result.stocks)
    _assert_cohort_identity(
        result,
        level="sector",
        node_id="sector-tech",
        fingerprint="fingerprint-sector-tech",
    )


@pytest.mark.parametrize(
    ("unavailable_ids", "error_ids", "processing_error_ids", "failed_id", "expected_state"),
    [
        ({"instrument-0"}, set(), set(), "instrument-0", "unavailable"),
        (set(), {"instrument-0"}, set(), "instrument-0", "error"),
        (set(), set(), {"instrument-1"}, "instrument-1", "error"),
    ],
)
def test_contained_list_does_not_fall_back_on_error_or_unavailable(
    monkeypatch,
    unavailable_ids,
    error_ids,
    processing_error_ids,
    failed_id,
    expected_state,
):
    snapshot = _Snapshot(industry_count=5, sector_count=8)
    loader = _configure_scoring(
        monkeypatch,
        snapshot,
        unavailable_ids=unavailable_ids,
        error_ids=error_ids,
        processing_error_ids=processing_error_ids,
    )
    _forbid_per_row_scoring(monkeypatch)
    calls, _original = _spy_cohort_calculations(monkeypatch)

    result = _contained(snapshot, loader)

    industry_ids = tuple(row.instrument_id for row in snapshot.industry_rows)
    failed = next(stock for stock in result.stocks if stock.instrument_id == failed_id)
    assert calls == [industry_ids]
    assert snapshot.member_calls == ["industry-cloud"]
    assert result.context.comparison_level == "industry"
    assert result.eligible_instrument_ids == industry_ids
    assert "instrument-6" not in result.eligible_instrument_ids
    assert failed.state == expected_state
    assert failed.scorecard.quality.value is None
    assert all(
        stock.scorecard.quality.metrics[0].valid_peer_count < 8 for stock in result.stocks
    )


def test_contained_list_without_available_total_score_does_not_invent_one(monkeypatch):
    snapshot = _Snapshot(industry_count=2, sector_count=2)
    loader = _configure_scoring(monkeypatch, snapshot)
    _forbid_per_row_scoring(monkeypatch)
    calls, _original = _spy_cohort_calculations(monkeypatch)

    result = _contained(snapshot, loader)

    assert calls == [
        tuple(row.instrument_id for row in snapshot.industry_rows),
        tuple(row.instrument_id for row in snapshot.sector_rows),
    ]
    assert snapshot.member_calls == ["industry-cloud", "sector-tech"]
    assert result.context.comparison_level == "sector"
    assert result.eligible_instrument_ids == tuple(
        row.instrument_id for row in snapshot.sector_rows
    )
    assert result.stocks
    assert all(stock.state == "insufficient" for stock in result.stocks)
    assert all(stock.scorecard.quality.value is None for stock in result.stocks)
    assert all(
        stock.scorecard.quality.metrics[0].percentile is None for stock in result.stocks
    )
    assert "Fewer than 5 valid peers" in result.stocks[0].reason
