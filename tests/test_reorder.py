"""Check the reorder sums with numbers small enough to do by hand."""

import pandas as pd
import pytest

from src import reorder

TEN_A_DAY = pd.Series([10.0] * 14)


def make_results(actual, unavailable=None):
    return pd.DataFrame({
        "date": pd.date_range("2017-01-01", periods=len(actual)),
        "fold": 1,
        "actual": [float(value) for value in actual],
        "forecast": 10.0,
        "suspected_unavailable": unavailable or [False] * len(actual),
    })


def test_errors_are_added_up_over_the_days_at_risk():
    # A lead time of 1 means 2 days at risk. Daily misses of +5, -5 and +2
    # become 0 and -3.
    errors = reorder.errors_while_at_risk(make_results([15, 5, 12]), lead_time=1)
    assert errors.tolist() == [0, -3]


def test_windows_never_join_two_forecasts():
    first, second = make_results([10, 10]), make_results([10, 10]).assign(fold=2)
    second["date"] += pd.Timedelta(days=2)
    errors = reorder.errors_while_at_risk(pd.concat([first, second]), lead_time=1)
    assert len(errors) == 2  # one window each, none across the join


def test_unavailable_days_are_not_treated_as_low_demand():
    results = make_results([10, 0, 10, 13], unavailable=[False, True, False, False])
    assert reorder.errors_while_at_risk(results, lead_time=1).tolist() == [3]


def test_safety_stock_covers_the_chosen_share_of_past_errors():
    errors = pd.Series(range(101))  # 0 to 100
    assert reorder.safety_stock(errors, 0.95) == 95
    assert reorder.safety_stock(errors, 0.50) == 50


def test_safety_stock_is_never_negative():
    assert reorder.safety_stock(pd.Series([-5.0, -3.0]), 0.95) == 0


@pytest.mark.parametrize("wrong", [0, 1, 95])
def test_service_level_must_be_a_probability(wrong):
    with pytest.raises(ValueError, match="between 0 and 1"):
        reorder.safety_stock(pd.Series([1.0]), wrong)


def test_reorder_point():
    # 3 days of lead time + 1 day until the next check = 4 days x 10, plus 5.
    assert reorder.reorder_point(TEN_A_DAY, lead_time=3, spare=5) == 45


def test_order_quantity():
    order = {"forecast": TEN_A_DAY, "lead_time": 3, "cover_days": 7, "spare": 5}
    # Target: 10 days x 10 units + 5 spare = 105. We have 30, so order 75.
    assert reorder.order_quantity(stock=30, **order) == 75
    assert reorder.order_quantity(stock=45, **order) == 60  # exactly at the point
    assert reorder.order_quantity(stock=46, **order) == 0  # still above it


def test_days_until_order():
    order = {"forecast": TEN_A_DAY, "lead_time": 3, "spare": 5}
    assert reorder.days_until_order(stock=20, **order) == 0
    # 65 falls by 10 a day: 55 after one day, then 45 (the reorder point).
    assert reorder.days_until_order(stock=65, **order) == 2
    assert reorder.days_until_order(stock=1000, **order) is None


def test_stock_lasts_until_delivery_when_the_forecast_is_right():
    # With a perfect forecast and no safety stock, ordering on the suggested day
    # must leave enough to sell during the whole lead time.
    lead_time = 3
    for stock in range(40, 100):
        day = reorder.days_until_order(stock, TEN_A_DAY, lead_time, spare=0)
        stock_when_ordering = stock - 10 * day
        assert stock_when_ordering >= 10 * lead_time


def test_order_needs_a_long_enough_forecast():
    with pytest.raises(ValueError, match="too short"):
        reorder.order_quantity(10, TEN_A_DAY, lead_time=10, cover_days=7, spare=0)
