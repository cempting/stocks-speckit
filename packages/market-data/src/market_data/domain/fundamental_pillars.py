"""Company-score reading for one stock detail. Separate from peer percentiles."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from math import floor, isfinite

PILLAR_BUDGETS = {
    "Quality": 30,
    "Growth": 20,
    "Cash flow": 10,
    "Stability": 10,
    "Valuation": 10,
    "Ownership": 15,
    "Dividends": 10,
}
PILLAR_NAMES = tuple(PILLAR_BUDGETS)
_VALUATION_KEYS = frozenset({"pe", "ps", "ev_ebitda", "fcf_yield"})
_EARNINGS_KEYS = ("earnings", "net_income", "diluted_eps")
_DIVIDEND_KEYS = ("dividend_yield", "payout")


@dataclass(frozen=True, slots=True)
class ScoreComponent:
    key: str
    label: str
    state: str
    value: float | None
    unit: str | None
    period: date | None
    ends: str
    exact_points: float | None
    component_budget: float | None


@dataclass(frozen=True, slots=True)
class ScorePillar:
    name: str
    nominal_budget: int
    state: str
    exact_earned: float | None
    displayed_earned: int | None
    label: str | None
    defined_count: int
    available_count: int
    components: tuple[ScoreComponent, ...]


@dataclass(frozen=True, slots=True)
class ScoreHistoryPoint:
    period_end: date
    score: int
    counted_budget: int
    valuation_counted: bool


@dataclass(frozen=True, slots=True)
class ScoreQuarterInput:
    period_end: date
    facts: Mapping[str, float | None]
    valuation_observed_on: date | None = None
    eps_pairs: tuple[tuple[float | None, float | None], ...] = ()


@dataclass(frozen=True, slots=True)
class CompanyScoreReading:
    state: str
    reason: str | None
    score: int | None
    label: str | None
    exact_earned: float | None
    counted_budget: int | None
    displayed_earned: int | None
    statement: str | None
    sentence: str | None
    as_of_period: date | None
    pillars: tuple[ScorePillar, ...]
    history: tuple[ScoreHistoryPoint, ...]
    change: int | None


def round_half_up(value: float) -> int:
    """Round a non-negative .5 away from zero. Do not use banker's rounding."""

    if value < 0:
        return -round_half_up(-value)
    return floor(value + 0.5)


def strength_label(share: float) -> str:
    if share < 0.40:
        return "Weak"
    if share < 0.60:
        return "Mixed"
    if share < 0.80:
        return "Good"
    return "Strong"


def company_score_error(reason: str) -> CompanyScoreReading:
    return CompanyScoreReading(
        "error",
        reason,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        _empty_pillars(),
        (),
        None,
    )


def score_company_reading(
    facts: Mapping[str, float | None] | None = None,
    *,
    as_of_period: date | None = None,
    periods: Mapping[str, date] | None = None,
    quarters: Sequence[ScoreQuarterInput] = (),
    eps_pairs: Sequence[tuple[float | None, float | None]] | None = None,
) -> CompanyScoreReading:
    """Score prepared facts. Percent facts are percent points, not ratios."""

    prepared = _prepare(facts or {})
    pillars, exact_earned, counted_budget, _valuation_counted = _score_pillars(
        prepared,
        periods or {},
        eps_pairs if eps_pairs is not None else (),
    )
    history = _history(quarters)
    change = history[-1].score - history[0].score if len(history) >= 2 else None
    if counted_budget == 0:
        return CompanyScoreReading(
            "unavailable",
            "No counted pillar. Missing facts are excluded, not scored as zero.",
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            as_of_period,
            pillars,
            history,
            change,
        )
    displayed = round_half_up(exact_earned)
    score = round_half_up(100 * exact_earned / counted_budget)
    label = strength_label(exact_earned / counted_budget)
    return CompanyScoreReading(
        "available",
        None,
        score,
        label,
        exact_earned,
        counted_budget,
        displayed,
        f"{displayed} of {counted_budget} counted points = Company score {score}",
        _sentence(pillars),
        as_of_period,
        pillars,
        history,
        change,
    )


def _history(quarters: Sequence[ScoreQuarterInput]) -> tuple[ScoreHistoryPoint, ...]:
    points: list[ScoreHistoryPoint] = []
    for quarter in quarters:
        facts = dict(_prepare(quarter.facts))
        if (
            quarter.valuation_observed_on is not None
            and quarter.valuation_observed_on > quarter.period_end
        ):
            for key in _VALUATION_KEYS:
                facts.pop(key, None)
        _pillars, _earned, budget, valuation_counted = _score_pillars(
            facts,
            {},
            quarter.eps_pairs,
        )
        if budget == 0:
            continue
        points.append(
            ScoreHistoryPoint(
                quarter.period_end,
                round_half_up(100 * _earned / budget),
                budget,
                valuation_counted,
            )
        )
    chosen = points[-5:]
    return tuple(chosen)


def _score_pillars(
    prepared: dict[str, float | None],
    periods: Mapping[str, date],
    eps_pairs: Sequence[tuple[float | None, float | None]],
) -> tuple[tuple[ScorePillar, ...], float, int, bool]:
    pillars: list[ScorePillar] = []
    exact_earned = 0.0
    counted_budget = 0
    valuation_counted = False
    for name in PILLAR_NAMES:
        pillar = _score_pillar(name, prepared, periods, eps_pairs)
        pillars.append(pillar)
        if pillar.state == "counted" and pillar.exact_earned is not None:
            exact_earned += pillar.exact_earned
            counted_budget += pillar.nominal_budget
            if name == "Valuation":
                valuation_counted = True
    return tuple(pillars), exact_earned, counted_budget, valuation_counted


def _score_pillar(
    name: str,
    prepared: dict[str, float | None],
    periods: Mapping[str, date],
    eps_pairs: Sequence[tuple[float | None, float | None]],
) -> ScorePillar:
    budget = PILLAR_BUDGETS[name]
    drafts = _component_drafts(name, prepared, periods, eps_pairs)
    if name == "Dividends" and not _positive_dividend(prepared):
        excluded = tuple(
            _excluded_component(item) if item.state in {"scored", "reported_zero"} else item
            for item in drafts
        )
        return _not_counted(name, budget, excluded)
    scored = [item for item in drafts if item.state in {"scored", "reported_zero"}]
    if not scored:
        return _not_counted(name, budget, tuple(drafts))
    share = budget / len(scored)
    components: list[ScoreComponent] = []
    exact = 0.0
    for item in drafts:
        if item.state not in {"scored", "reported_zero"} or item.value is None:
            components.append(item)
            continue
        points = share * _fraction(name, item.key, item.value, prepared)
        exact += points
        components.append(
            ScoreComponent(
                item.key,
                item.label,
                item.state,
                item.value,
                item.unit,
                item.period,
                item.ends,
                points,
                share,
            )
        )
    return ScorePillar(
        name,
        budget,
        "counted",
        exact,
        round_half_up(exact),
        strength_label(exact / budget),
        len(drafts),
        len(scored),
        tuple(components),
    )


def _component_drafts(
    name: str,
    prepared: dict[str, float | None],
    periods: Mapping[str, date],
    eps_pairs: Sequence[tuple[float | None, float | None]],
) -> tuple[ScoreComponent, ...]:
    specs = _SPECS[name]
    drafts: list[ScoreComponent] = []
    for key, label, unit in specs:
        if key == "cash_flow_sign":
            drafts.append(_sign_component(prepared, periods))
            continue
        if key == "eps_consistency":
            drafts.append(_consistency_component(eps_pairs, periods.get(key)))
            continue
        value = prepared.get(key)
        if key == "pe" and value is not None and not _earnings_meaningful(prepared):
            drafts.append(
                ScoreComponent(
                    key,
                    label,
                    "not_meaningful",
                    None,
                    unit,
                    periods.get(key),
                    _ends(key, unit),
                    None,
                    None,
                )
            )
            continue
        if value is None:
            drafts.append(
                ScoreComponent(
                    key,
                    label,
                    "missing",
                    None,
                    unit,
                    periods.get(key),
                    _ends(key, unit),
                    None,
                    None,
                )
            )
            continue
        state = "reported_zero" if value == 0 else "scored"
        drafts.append(
            ScoreComponent(
                key, label, state, value, unit, periods.get(key), _ends(key, unit), None, None
            )
        )
    return tuple(drafts)


def _sign_component(
    prepared: dict[str, float | None], periods: Mapping[str, date]
) -> ScoreComponent:
    if "free_cash_flow" in prepared and prepared["free_cash_flow"] is not None:
        value = prepared["free_cash_flow"]
        key = "free_cash_flow"
    elif "operating_cash_flow" in prepared and prepared["operating_cash_flow"] is not None:
        value = prepared["operating_cash_flow"]
        key = "operating_cash_flow"
    else:
        return ScoreComponent(
            "cash_flow_sign",
            "Cash flow sign",
            "missing",
            None,
            "sign",
            None,
            "positive scores full points; not positive scores 0",
            None,
            None,
        )
    return ScoreComponent(
        key,
        "Cash flow sign",
        "reported_zero" if value == 0 else "scored",
        value,
        "sign",
        periods.get(key),
        "positive scores full points; not positive scores 0",
        None,
        None,
    )


def _consistency_component(
    pairs: Sequence[tuple[float | None, float | None]],
    period: date | None,
) -> ScoreComponent:
    comparable = [
        (earlier, later)
        for earlier, later in list(pairs)[-8:]
        if earlier is not None
        and later is not None
        and isfinite(earlier)
        and isfinite(later)
        and not isinstance(earlier, bool)
        and not isinstance(later, bool)
    ]
    ends = "0 of the comparable pairs scores 0; all of them score full points"
    if len(comparable) < 4:
        return ScoreComponent(
            "eps_consistency",
            "EPS consistency",
            "missing",
            None,
            "share",
            period,
            ends,
            None,
            None,
        )
    growth = sum(later > earlier for earlier, later in comparable)
    share = growth / len(comparable)
    return ScoreComponent(
        "eps_consistency",
        "EPS consistency",
        "reported_zero" if share == 0 else "scored",
        share * 100,
        "percent",
        period,
        ends,
        None,
        None,
    )


def _fraction(
    name: str, key: str, value: float, prepared: dict[str, float | None]
) -> float:
    del name, prepared
    if key in {"free_cash_flow", "operating_cash_flow"}:
        return 1.0 if value > 0 else 0.0
    if key == "eps_consistency":
        return min(1.0, max(0.0, value / 100))
    end_zero, end_full = _ENDS[key]
    span = end_full - end_zero
    if span == 0:
        return 0.0
    return min(1.0, max(0.0, (value - end_zero) / span))


def _ends(key: str, unit: str) -> str:
    if key not in _ENDS:
        return ""
    end_zero, end_full = _ENDS[key]
    suffix = "%" if unit == "percent" else ""
    return (
        f"{_format_end(end_zero)}{suffix} scores 0; "
        f"{_format_end(end_full)}{suffix} scores full points"
    )


def _format_end(value: float) -> str:
    return str(int(value)) if value == int(value) else f"{value:g}"


def _earnings_meaningful(prepared: Mapping[str, float | None]) -> bool:
    present = [prepared[key] for key in _EARNINGS_KEYS if key in prepared]
    if not present or any(value is None or value <= 0 for value in present):
        return False
    return True


def _positive_dividend(prepared: Mapping[str, float | None]) -> bool:
    if prepared.get("pays_dividend") == 0 or prepared.get("dividend_payer") == 0:
        return False
    return any((prepared.get(key) or 0) > 0 for key in _DIVIDEND_KEYS)


def _excluded_component(item: ScoreComponent) -> ScoreComponent:
    return ScoreComponent(
        item.key,
        item.label,
        "reported_zero" if item.value == 0 else item.state,
        item.value,
        item.unit,
        item.period,
        item.ends,
        None,
        None,
    )


def _not_counted(
    name: str, budget: int, components: tuple[ScoreComponent, ...]
) -> ScorePillar:
    return ScorePillar(
        name, budget, "not_counted", None, None, None, len(components), 0, components
    )


def _empty_pillars() -> tuple[ScorePillar, ...]:
    return tuple(
        _not_counted(name, budget, ())
        for name, budget in PILLAR_BUDGETS.items()
    )


def _sentence(pillars: Sequence[ScorePillar]) -> str:
    counted = [
        item for item in pillars if item.state == "counted" and item.exact_earned is not None
    ]
    shares = {item.name: (item.exact_earned or 0) / item.nominal_budget for item in counted}
    best = max(shares.values())
    worst = min(shares.values())
    strongest = [name for name, share in shares.items() if share == best]
    weakest = [name for name, share in shares.items() if share == worst]
    if strongest == weakest:
        named = _join(strongest)
        verb = "is" if len(strongest) == 1 else "are"
        lead = f"{named} {verb} strongest and weakest."
    else:
        lead = (
            f"{_named(strongest, 'strongest')} and {_named(weakest, 'weakest')}."
        )
    return (
        f"{lead} The reading describes reported facts and is not a recommendation."
    )


def _named(names: list[str], role: str) -> str:
    verb = "is" if len(names) == 1 else "are"
    return f"{_join(names)} {verb} {role}"


def _join(names: list[str]) -> str:
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]} and {names[1]}"
    return ", ".join(names[:-1]) + f", and {names[-1]}"


def _prepare(facts: Mapping[str, float | None]) -> dict[str, float | None]:
    prepared = {key: _finite(value) for key, value in facts.items()}
    if prepared.get("roe") is not None:
        prepared["return_on_capital"] = prepared["roe"]
    elif prepared.get("roic") is not None:
        prepared["return_on_capital"] = prepared["roic"]
    elif prepared.get("roce") is not None:
        prepared["return_on_capital"] = prepared["roce"]
    for source, target in (
        ("sales_yoy", "revenue_growth"),
        ("eps_yoy", "eps_growth"),
        ("price_to_earnings", "pe"),
        ("price_to_sales", "ps"),
        ("dividend_payout", "payout"),
        ("interest_coverage", "interest_cover"),
        ("insider_percent", "insider_ownership"),
        ("insider_ownership_percent", "insider_ownership"),
        ("ocf", "operating_cash_flow"),
        ("fcf", "free_cash_flow"),
    ):
        if prepared.get(target) is None and source in prepared:
            prepared[target] = prepared.get(source)
    prepared.pop("eps_consistency", None)
    return prepared


def _finite(value: float | None) -> float | None:
    if value is None or isinstance(value, bool) or not isfinite(value):
        return None
    return float(value)


_SPECS: dict[str, tuple[tuple[str, str, str], ...]] = {
    "Quality": (
        ("gross_margin", "Gross margin", "percent"),
        ("operating_margin", "Operating margin", "percent"),
        ("net_margin", "Net margin", "percent"),
        ("return_on_capital", "Return on capital", "percent"),
    ),
    "Growth": (
        ("revenue_growth", "Revenue growth", "percent"),
        ("eps_growth", "Diluted EPS growth", "percent"),
        ("eps_consistency", "EPS consistency", "percent"),
    ),
    "Cash flow": (
        ("fcf_margin", "FCF margin", "percent"),
        ("cash_flow_sign", "Cash flow sign", "sign"),
    ),
    "Stability": (
        ("debt_to_equity", "Debt-to-equity", "ratio"),
        ("current_ratio", "Current ratio", "ratio"),
        ("interest_cover", "Interest cover", "multiple"),
    ),
    "Valuation": (
        ("pe", "P/E", "multiple"),
        ("ps", "P/S", "multiple"),
        ("ev_ebitda", "EV/EBITDA", "multiple"),
        ("fcf_yield", "FCF yield", "percent"),
    ),
    "Ownership": (("insider_ownership", "Insider ownership", "percent"),),
    "Dividends": (
        ("dividend_yield", "Dividend yield", "percent"),
        ("payout", "Payout", "percent"),
    ),
}

_ENDS = {
    "gross_margin": (0.0, 70.0),
    "operating_margin": (0.0, 30.0),
    "net_margin": (0.0, 20.0),
    "return_on_capital": (0.0, 30.0),
    "revenue_growth": (-10.0, 35.0),
    "eps_growth": (-10.0, 35.0),
    "fcf_margin": (-10.0, 25.0),
    "current_ratio": (0.6, 2.5),
    "interest_cover": (1.0, 8.0),
    "fcf_yield": (0.0, 8.0),
    "insider_ownership": (0.0, 10.0),
    "dividend_yield": (0.0, 6.0),
    "debt_to_equity": (2.0, 0.2),
    "pe": (55.0, 8.0),
    "ps": (10.0, 1.0),
    "ev_ebitda": (30.0, 8.0),
    "payout": (90.0, 25.0),
}
