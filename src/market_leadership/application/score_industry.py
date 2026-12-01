"""Load a complete eligible peer cohort and calculate contract-defined block scores."""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from datetime import date
from hashlib import sha256
from typing import Literal, Protocol

from market_data.catalog import CatalogSnapshot
from market_data.domain.catalog import HierarchyNode, Scope
from market_data.domain.fundamentals import FundamentalBundle, FundamentalRequest
from market_data.domain.peer_scores import (
    MIN_VALID_PEERS,
    PeerFacts,
    PeerScorecard,
    calculate_peer_scores,
)
from market_data.domain.stock_selection import MembershipEntry
from market_leadership.bootstrap import load_selected_fundamentals
from market_leadership.infrastructure.provider_errors import ProviderRequestError
from market_leadership.infrastructure.stock_membership import membership_entry
from market_leadership.infrastructure.yfinance_fundamentals import adapt_yfinance_peer_facts

PEER_SCORE_RULES_REVISION = "peer-score-v1"
PEER_OBSERVATION_BASIS = "published-statements;dated-ttm;dated-market-cap;currency-matched"
ScoreState = Literal["available", "insufficient", "unavailable", "error"]


class FundamentalLoader(Protocol):
    def __call__(
        self,
        request: FundamentalRequest,
        *,
        refresh: bool = False,
    ) -> FundamentalBundle: ...


@dataclass(frozen=True, slots=True)
class StockScoreEvidence:
    instrument_id: str
    scorecard: PeerScorecard
    state: ScoreState
    reason: str | None = None
    market_cap: float | None = None
    market_cap_as_of: date | None = None


@dataclass(frozen=True, slots=True)
class StockPeerScoreSelection:
    score: StockScoreEvidence | None
    context: PeerComparisonContext | None
    state: ScoreState
    reason: str | None = None
    comparison_label: str | None = None
    fallback_reason: str | None = None


@dataclass(frozen=True, slots=True)
class PeerComparisonContext:
    scope: Scope
    comparison_level: Literal["industry", "sector"]
    comparison_node_id: str
    comparison_name: str
    membership_as_of: date
    analysis_cutoff: date
    eligible_instrument_ids: tuple[str, ...]
    eligible_listing_ids: tuple[tuple[str, str], ...]
    cohort_fingerprint: str
    rules_revision: str
    observation_basis: str
    selected_instrument_id: str | None = None
    selected_listing_id: str | None = None
    fact_fingerprint: str | None = None

    def __post_init__(self) -> None:
        if self.comparison_level not in ("industry", "sector"):
            raise ValueError("Peer comparison context has an unsupported comparison level")
        if not self.comparison_node_id.strip() or not self.comparison_name.strip():
            raise ValueError("Peer comparison context requires a verified hierarchy node")
        if not self.cohort_fingerprint.strip():
            raise ValueError("Peer comparison context requires a cohort fingerprint")
        if not self.rules_revision.strip() or not self.observation_basis.strip():
            raise ValueError("Peer comparison context requires rules and observation basis")
        if len(set(self.eligible_instrument_ids)) != len(self.eligible_instrument_ids):
            raise ValueError("Peer comparison context has duplicate instruments")
        if len(set(self.eligible_listing_ids)) != len(self.eligible_listing_ids):
            raise ValueError("Peer comparison context has duplicate listings")
        if any(
            instrument_id not in self.eligible_instrument_ids
            for instrument_id, _ in self.eligible_listing_ids
        ):
            raise ValueError("Peer comparison listing does not belong to an eligible instrument")
        if (self.selected_instrument_id is None) != (self.selected_listing_id is None):
            raise ValueError("Selected instrument and listing must be provided together")
        if self.selected_instrument_id is not None:
            if self.selected_listing_id is None or (
                self.selected_instrument_id not in self.eligible_instrument_ids
                or (self.selected_instrument_id, self.selected_listing_id)
                not in self.eligible_listing_ids
            ):
                raise ValueError(
                    "Selected listing is not part of its verified comparison cohort"
                )


@dataclass(frozen=True, slots=True)
class IndustryScoreResult:
    analysis_cutoff: date
    eligible_instrument_ids: tuple[str, ...]
    stocks: tuple[StockScoreEvidence, ...]
    cohort_fingerprint: str | None = None
    context: PeerComparisonContext | None = None

    def __post_init__(self) -> None:
        if self.context is not None and (
            self.context.eligible_instrument_ids != self.eligible_instrument_ids
            or self.context.cohort_fingerprint != self.cohort_fingerprint
            or self.context.analysis_cutoff != self.analysis_cutoff
        ):
            raise ValueError("Peer comparison result does not match its context")

    @property
    def result_fingerprint(self) -> str | None:
        if self.context is None:
            return None
        payload = json.dumps(
            {
                "scope": self.context.scope,
                "comparison_level": self.context.comparison_level,
                "comparison_node_id": self.context.comparison_node_id,
                "comparison_name": self.context.comparison_name,
                "membership_as_of": self.context.membership_as_of,
                "analysis_cutoff": self.analysis_cutoff,
                "eligible_instrument_ids": self.context.eligible_instrument_ids,
                "eligible_listing_ids": self.context.eligible_listing_ids,
                "cohort_fingerprint": self.context.cohort_fingerprint,
                "rules_revision": self.context.rules_revision,
                "observation_basis": self.context.observation_basis,
                "selected_instrument_id": self.context.selected_instrument_id,
                "selected_listing_id": self.context.selected_listing_id,
                "fact_fingerprint": self.context.fact_fingerprint,
            },
            sort_keys=True,
            default=str,
            separators=(",", ":"),
        )
        return sha256(payload.encode()).hexdigest()


def score_industry(
    members: tuple[MembershipEntry, ...],
    *,
    cutoff: date,
    refresh: bool = False,
    loader: FundamentalLoader = load_selected_fundamentals,
    cohort_fingerprint: str | None = None,
    comparison_context: PeerComparisonContext | None = None,
) -> IndustryScoreResult:
    active_members = tuple(entry for entry in members if entry.active_on(cutoff))
    ids = tuple(entry.instrument_id for entry in active_members)
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("Industry scoring requires nonempty, unique active membership")
    if comparison_context is not None and (
        comparison_context.eligible_instrument_ids != ids
        or comparison_context.cohort_fingerprint != cohort_fingerprint
        or comparison_context.membership_as_of != cutoff
        or comparison_context.analysis_cutoff != cutoff
    ):
        raise ValueError("Peer comparison context does not match active membership")

    facts: list[PeerFacts] = []
    errors: dict[str, str] = {}
    unavailable: dict[str, str] = {}
    market_caps: dict[str, tuple[float | None, date | None]] = {}
    fact_references: dict[str, str] = {}
    for member in active_members:
        request = FundamentalRequest(
            member.symbol,
            provider_id="yfinance",
            cutoff=cutoff,
        )
        try:
            bundle = loader(request, refresh=refresh)
            fact_references[member.instrument_id] = bundle.fingerprint
            market_caps[member.instrument_id] = (bundle.market_cap, bundle.market_cap_as_of)
            peer_facts = adapt_yfinance_peer_facts(bundle, instrument_id=member.instrument_id)
            facts.append(peer_facts)
            if peer_facts.facts_available_on is None:
                unavailable[member.instrument_id] = (
                    peer_facts.unavailable_reason
                    or "Fact publication availability is unverified."
                )
        except (ProviderRequestError, ValueError) as error:
            errors[member.instrument_id] = str(error)
            fact_references[member.instrument_id] = f"{type(error).__name__}:{error}"

    scorecards = calculate_peer_scores(
        tuple(facts),
        eligible_instrument_ids=ids,
        cutoff=cutoff,
    )
    stocks_list: list[StockScoreEvidence] = []
    for scorecard in scorecards:
        instrument_id = scorecard.instrument_id
        blocks = (scorecard.quality, scorecard.growth, scorecard.cash_flow)
        if instrument_id in errors:
            state = "error"
            reason = errors[instrument_id]
        elif instrument_id in unavailable:
            state = "unavailable"
            reason = unavailable[instrument_id]
        elif all(block.state == "available" and block.value is not None for block in blocks):
            state = "available"
            reason = None
        else:
            state = "insufficient"
            reasons = tuple(
                dict.fromkeys(
                    reason
                    for block in blocks
                    for reason in (
                        block.reason,
                        *(metric.reason for metric in block.metrics),
                    )
                    if reason
                )
            )
            reason = "; ".join(reasons) or "Verified point-in-time peer evidence is insufficient."
        stocks_list.append(
            StockScoreEvidence(
                instrument_id,
                scorecard,
                state,
                reason,
                *market_caps.get(instrument_id, (None, None)),
            )
        )
    stocks = tuple(stocks_list)
    if comparison_context is not None and comparison_context.selected_instrument_id is not None:
        cohort_errors = tuple(
            item for item in stocks if item.state in {"error", "unavailable"}
        )
        selected_scores = {item.instrument_id: item for item in stocks}
        selected = selected_scores.get(comparison_context.selected_instrument_id)
        if selected is not None and selected.state == "insufficient" and cohort_errors:
            state = (
                "error"
                if any(item.state == "error" for item in cohort_errors)
                else "unavailable"
            )
            cause = "; ".join(
                dict.fromkeys(item.reason or item.state for item in cohort_errors)
            )
            stocks = tuple(
                replace(item, state=state, reason=cause)
                if item.instrument_id == selected.instrument_id
                else item
                for item in stocks
            )
    if comparison_context is not None:
        fact_payload = json.dumps(
            sorted(fact_references.items()),
            separators=(",", ":"),
        )
        comparison_context = replace(
            comparison_context,
            fact_fingerprint=sha256(fact_payload.encode()).hexdigest(),
        )
    return IndustryScoreResult(cutoff, ids, stocks, cohort_fingerprint, comparison_context)


def score_selected_stock(
    snapshot: CatalogSnapshot,
    *,
    scope: Scope,
    instrument_id: str,
    listing_id: str,
    as_of: date,
    industry_id: str | None = None,
    refresh: bool = False,
    loader: FundamentalLoader = load_selected_fundamentals,
) -> StockPeerScoreSelection:
    paths = snapshot.memberships_for_instrument(scope, instrument_id, as_of)
    if industry_id is None:
        if len(paths) != 1:
            return StockPeerScoreSelection(
                None,
                None,
                "unavailable",
                "A single verified membership path is required for peer comparison.",
            )
        path = paths[0]
    else:
        matching_paths = tuple(
            path
            for path in paths
            if any(node.node_id == industry_id for node in path.hierarchy)
        )
        if len(matching_paths) != 1:
            return StockPeerScoreSelection(
                None,
                None,
                "unavailable",
                "The selected industry is not on one unique verified membership path.",
            )
        path = matching_paths[0]

    sector_node = next(
        (node for node in path.hierarchy if node.node_type == "sector"),
        None,
    )
    if sector_node is None:
        return StockPeerScoreSelection(
            None, None, "unavailable", "No verified sector membership is available."
        )
    industry_node = next(
        (node for node in reversed(path.hierarchy) if node.node_type == "industry"),
        None,
    )
    if industry_id is not None:
        selected_path_node = next(
            node for node in path.hierarchy if node.node_id == industry_id
        )
        if selected_path_node.node_type == "industry":
            industry_node = selected_path_node

    levels: list[tuple[Literal["industry", "sector"], HierarchyNode, str | None]] = []
    fallback_reason: str | None = None
    if industry_node is not None:
        levels.append(("industry", industry_node, None))
    else:
        fallback_reason = "No verified industry cohort; using the verified sector cohort."
    levels.append(("sector", sector_node, fallback_reason))

    for level, node, reason_for_level in levels:
        rows = snapshot.members(scope, node.node_id, as_of)
        eligible_rows: list[tuple[MembershipEntry, str]] = []
        for row in rows:
            entry = membership_entry(
                snapshot,
                row,
                as_of,
                selected_node_id=node.node_id,
            )
            if entry is not None and row.listing is not None:
                eligible_rows.append((entry, row.listing.listing_id))
        target_listing = next(
            (
                member_listing
                for entry, member_listing in eligible_rows
                if entry.instrument_id == instrument_id
            ),
            None,
        )
        if target_listing != listing_id:
            if level == "industry":
                fallback_reason = (
                    "No verified industry cohort is bound to the selected listing; "
                    "using the verified sector cohort."
                )
                continue
            return StockPeerScoreSelection(
                None,
                None,
                "unavailable",
                "No verified comparison cohort is bound to the selected listing.",
                fallback_reason=fallback_reason,
            )
        members = tuple(entry for entry, _ in eligible_rows)
        if not members:
            if level == "industry":
                fallback_reason = (
                    "No eligible verified industry cohort; using the verified sector cohort."
                )
                continue
            return StockPeerScoreSelection(
                None,
                None,
                "unavailable",
                "The verified sector cohort has no eligible listing-bound members.",
                fallback_reason=fallback_reason,
            )
        ids = tuple(entry.instrument_id for entry in members)
        listing_pairs = tuple(
            (entry.instrument_id, member_listing)
            for entry, member_listing in eligible_rows
        )
        cohort_fingerprint = snapshot.cohort_fingerprint(scope, node.node_id, as_of)
        comparison_context = PeerComparisonContext(
            scope=scope,
            comparison_level=level,
            comparison_node_id=node.node_id,
            comparison_name=node.name,
            membership_as_of=as_of,
            analysis_cutoff=as_of,
            eligible_instrument_ids=ids,
            eligible_listing_ids=listing_pairs,
            cohort_fingerprint=cohort_fingerprint,
            rules_revision=PEER_SCORE_RULES_REVISION,
            observation_basis=PEER_OBSERVATION_BASIS,
            selected_instrument_id=instrument_id,
            selected_listing_id=listing_id,
        )
        result = score_industry(
            members,
            cutoff=as_of,
            refresh=refresh,
            loader=loader,
            cohort_fingerprint=cohort_fingerprint,
            comparison_context=comparison_context,
        )
        selected_score = next(
            (item for item in result.stocks if item.instrument_id == instrument_id),
            None,
        )
        if selected_score is None:
            return StockPeerScoreSelection(
                None,
                comparison_context,
                "unavailable",
                "The selected instrument is not present in the calculated cohort.",
                comparison_label=f"{level.title()}: {node.name}",
                fallback_reason=reason_for_level,
            )
        if level == "industry" and selected_score.state == "insufficient":
            fallback_reason = (
                "Industry evidence was insufficient under the existing valid-peer rules; "
                "using the verified sector cohort."
            )
            continue
        return StockPeerScoreSelection(
            selected_score,
            result.context,
            selected_score.state,
            selected_score.reason,
            f"{level.title()}: {node.name}",
            reason_for_level or fallback_reason,
        )

    return StockPeerScoreSelection(
        None,
        None,
        "unavailable",
        "No verified comparison cohort is available.",
        fallback_reason=fallback_reason,
    )


def _industry_result_is_valid_peer_insufficient(result: IndustryScoreResult) -> bool:
    """True only when the cohort itself misses the existing minimum valid-peer rule."""
    if any(item.state in {"error", "unavailable"} for item in result.stocks):
        return False
    if not result.stocks:
        return True
    metrics = (
        *result.stocks[0].scorecard.quality.metrics,
        *result.stocks[0].scorecard.growth.metrics,
        *result.stocks[0].scorecard.cash_flow.metrics,
    )
    return any(metric.valid_peer_count < MIN_VALID_PEERS for metric in metrics)


def score_contained_list(
    snapshot: CatalogSnapshot,
    *,
    scope: Scope,
    instrument_id: str,
    listing_id: str,
    as_of: date,
    industry_id: str | None = None,
    refresh: bool = False,
    loader: FundamentalLoader = load_selected_fundamentals,
) -> IndustryScoreResult:
    """Score one verified industry or sector cohort for every listing-bound member."""
    paths = snapshot.memberships_for_instrument(scope, instrument_id, as_of)
    if industry_id is None:
        if len(paths) != 1:
            return IndustryScoreResult(as_of, (), ())
        path = paths[0]
    else:
        matching_paths = tuple(
            path
            for path in paths
            if any(node.node_id == industry_id for node in path.hierarchy)
        )
        if len(matching_paths) != 1:
            return IndustryScoreResult(as_of, (), ())
        path = matching_paths[0]

    sector_node = next(
        (node for node in path.hierarchy if node.node_type == "sector"),
        None,
    )
    if sector_node is None:
        return IndustryScoreResult(as_of, (), ())
    industry_node = next(
        (node for node in reversed(path.hierarchy) if node.node_type == "industry"),
        None,
    )
    if industry_id is not None:
        selected_path_node = next(
            node for node in path.hierarchy if node.node_id == industry_id
        )
        if selected_path_node.node_type == "industry":
            industry_node = selected_path_node

    levels: list[tuple[Literal["industry", "sector"], HierarchyNode]] = []
    if industry_node is not None:
        levels.append(("industry", industry_node))
    levels.append(("sector", sector_node))

    for level, node in levels:
        rows = snapshot.members(scope, node.node_id, as_of)
        eligible_rows: list[tuple[MembershipEntry, str]] = []
        for row in rows:
            entry = membership_entry(
                snapshot,
                row,
                as_of,
                selected_node_id=node.node_id,
            )
            if entry is not None and row.listing is not None:
                eligible_rows.append((entry, row.listing.listing_id))
        target_listing = next(
            (
                member_listing
                for entry, member_listing in eligible_rows
                if entry.instrument_id == instrument_id
            ),
            None,
        )
        if target_listing != listing_id or not eligible_rows:
            if level == "industry":
                continue
            return IndustryScoreResult(as_of, (), ())
        members = tuple(entry for entry, _ in eligible_rows)
        ids = tuple(entry.instrument_id for entry in members)
        listing_pairs = tuple(
            (entry.instrument_id, member_listing)
            for entry, member_listing in eligible_rows
        )
        cohort_fingerprint = snapshot.cohort_fingerprint(scope, node.node_id, as_of)
        comparison_context = PeerComparisonContext(
            scope=scope,
            comparison_level=level,
            comparison_node_id=node.node_id,
            comparison_name=node.name,
            membership_as_of=as_of,
            analysis_cutoff=as_of,
            eligible_instrument_ids=ids,
            eligible_listing_ids=listing_pairs,
            cohort_fingerprint=cohort_fingerprint,
            rules_revision=PEER_SCORE_RULES_REVISION,
            observation_basis=PEER_OBSERVATION_BASIS,
        )
        result = score_industry(
            members,
            cutoff=as_of,
            refresh=refresh,
            loader=loader,
            cohort_fingerprint=cohort_fingerprint,
            comparison_context=comparison_context,
        )
        if level == "industry" and _industry_result_is_valid_peer_insufficient(result):
            continue
        return result

    return IndustryScoreResult(as_of, (), ())
