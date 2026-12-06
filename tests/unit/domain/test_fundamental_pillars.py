from datetime import date

from market_data.domain.fundamental_pillars import (
    ScoreQuarterInput,
    round_half_up,
    score_company_reading,
)


def test_empty_facts_are_unavailable_and_not_score_zero() -> None:
    reading = score_company_reading({})

    assert reading.state == "unavailable", (
        "If no pillar is counted, state is `unavailable`, score is absent, "
        "and the value 0 is not shown as the score."
    )
    assert reading.score is None
    assert reading.statement is None
    assert reading.reason is not None
    assert "0" not in reading.reason


def test_one_gross_margin_uses_quality_budget_half_up_and_exact_label() -> None:
    reading = score_company_reading({"gross_margin": 70})

    assert [item.name for item in reading.pillars] == [
        "Quality",
        "Growth",
        "Cash flow",
        "Stability",
        "Valuation",
        "Ownership",
        "Dividends",
    ]
    assert [item.nominal_budget for item in reading.pillars] == [30, 20, 10, 10, 10, 15, 10]
    quality = reading.pillars[0]
    assert quality.state == "counted"
    assert quality.available_count == 1
    assert quality.defined_count == 4
    assert reading.counted_budget == 30
    assert reading.score == round_half_up(100 * reading.exact_earned / reading.counted_budget)
    assert reading.statement == "30 of 30 counted points = Company score 100"
    assert reading.label == "Strong"
    assert round_half_up(2.5) == 3
    assert round(2.5) == 2


def test_labels_use_exact_share_before_display_rounding() -> None:
    mixed = score_company_reading({"gross_margin": 28})
    strong = score_company_reading({"gross_margin": 56})

    assert mixed.exact_earned / mixed.counted_budget == 0.4
    assert mixed.label == "Mixed"
    assert strong.exact_earned / strong.counted_budget == 0.8
    assert strong.label == "Strong"
    assert score_company_reading({"gross_margin": 27.9}).label == "Weak"
    assert score_company_reading({"gross_margin": 41.9}).label == "Mixed"
    assert score_company_reading({"gross_margin": 42}).label == "Good"


def test_component_rules_exclude_missing_and_not_meaningful_facts() -> None:
    reading = score_company_reading(
        {
            "gross_margin": 0,
            "operating_margin": 30,
            "pe": 8,
            "net_income": -1,
            "dividend_yield": 0,
            "free_cash_flow": -5,
            "operating_cash_flow": 20,
            "current_ratio": 2.5,
            "eps_consistency": 1,
        },
        eps_pairs=((1, 2), (1, 0), (1, 3)),
    )

    quality = reading.pillars[0]
    margin = next(item for item in quality.components if item.key == "gross_margin")
    assert margin.state == "reported_zero"
    assert margin.state != "missing"
    pe = next(
        item
        for item in next(
            pillar for pillar in reading.pillars if pillar.name == "Valuation"
        ).components
        if item.key == "pe"
    )
    assert pe.state == "not_meaningful"
    growth = next(item for item in reading.pillars if item.name == "Growth")
    consistency = next(item for item in growth.components if item.key == "eps_consistency")
    assert consistency.state == "missing"
    cash = next(item for item in reading.pillars if item.name == "Cash flow")
    sign = next(item for item in cash.components if item.label == "Cash flow sign")
    assert sign.value == -5
    assert sign.exact_points == 0
    dividends = next(item for item in reading.pillars if item.name == "Dividends")
    assert dividends.state == "not_counted"
    yield_component = dividends.components[0]
    assert yield_component.state == "reported_zero"
    stability = next(item for item in reading.pillars if item.name == "Stability")
    cover = next(item for item in stability.components if item.key == "interest_cover")
    assert cover.state == "missing"
    ownership = next(item for item in reading.pillars if item.name == "Ownership")
    assert ownership.components[0].state == "missing"
    assert ownership.state == "not_counted"
    assert stability.state == "counted"


def test_positive_dividend_and_four_eps_pairs_are_scored() -> None:
    pairs = ((1.0, 2.0), (1.0, 0.5), (2.0, 3.0), (1.0, 1.5), (1.0, 0.0))
    reading = score_company_reading(
        {"dividend_yield": 6, "diluted_eps": 1, "pe": 8},
        eps_pairs=pairs,
    )

    dividends = next(item for item in reading.pillars if item.name == "Dividends")
    assert dividends.state == "counted"
    growth = next(item for item in reading.pillars if item.name == "Growth")
    consistency = next(item for item in growth.components if item.key == "eps_consistency")
    assert consistency.state == "scored"
    assert consistency.value == 60
    valuation = next(item for item in reading.pillars if item.name == "Valuation")
    pe = next(item for item in valuation.components if item.key == "pe")
    assert pe.state == "scored"


def test_zero_dividend_yield_and_positive_payout_count_both_components() -> None:
    reading = score_company_reading({"dividend_yield": 0, "payout": 25})

    dividends = next(item for item in reading.pillars if item.name == "Dividends")
    yield_component = next(item for item in dividends.components if item.key == "dividend_yield")
    payout_component = next(item for item in dividends.components if item.key == "payout")
    assert dividends.state == "counted"
    assert dividends.available_count == dividends.defined_count == 2
    assert yield_component.state == "reported_zero"
    assert yield_component.exact_points == 0
    assert payout_component.state == "scored"
    assert payout_component.exact_points == 5
    assert dividends.exact_earned == 5
    assert reading.counted_budget == 10
    assert reading.score == 50


def test_dividends_exclude_zero_only_and_explicit_non_payer() -> None:
    for facts in (
        {"dividend_yield": 0},
        {"dividend_yield": 0, "payout": 25, "pays_dividend": 0},
    ):
        reading = score_company_reading(facts)
        dividends = next(item for item in reading.pillars if item.name == "Dividends")
        assert dividends.state == "not_counted"
        assert reading.score is None


def test_non_dividend_pillar_counts_its_only_reported_zero() -> None:
    reading = score_company_reading({"gross_margin": 0})

    quality = next(item for item in reading.pillars if item.name == "Quality")
    margin = next(item for item in quality.components if item.key == "gross_margin")
    assert quality.state == "counted"
    assert quality.available_count == 1
    assert margin.state == "reported_zero"
    assert reading.counted_budget == 30
    assert reading.score == 0


def test_history_omits_unscored_quarters_and_later_valuation() -> None:
    reading = score_company_reading(
        {"gross_margin": 70},
        quarters=(
            ScoreQuarterInput(date(2023, 12, 31), {"gross_margin": 0}),
            ScoreQuarterInput(date(2024, 3, 31), {"gross_margin": 70}),
            ScoreQuarterInput(
                date(2024, 6, 30),
                {"gross_margin": 0, "pe": 8, "diluted_eps": 1},
                valuation_observed_on=date(2024, 7, 2),
            ),
            ScoreQuarterInput(date(2024, 9, 30), {}),
            ScoreQuarterInput(date(2024, 12, 31), {"gross_margin": 35}),
            ScoreQuarterInput(date(2025, 3, 31), {"gross_margin": 70}),
            ScoreQuarterInput(date(2025, 6, 30), {"gross_margin": 35}),
        ),
    )

    assert [item.period_end for item in reading.history] == [
        date(2024, 3, 31),
        date(2024, 6, 30),
        date(2024, 12, 31),
        date(2025, 3, 31),
        date(2025, 6, 30),
    ]
    excluded = reading.history[1]
    assert excluded.valuation_counted is False
    assert excluded.score == 0
    assert reading.change == reading.history[-1].score - reading.history[0].score
    assert reading.change == -50
    one = score_company_reading(
        {},
        quarters=(ScoreQuarterInput(date(2024, 3, 31), {"gross_margin": 70}),),
    )
    assert len(one.history) == 1
    assert one.change is None
