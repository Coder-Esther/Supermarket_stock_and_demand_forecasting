"""Check the evaluation sums on numbers small enough to do by hand."""

import pandas as pd
import pytest

from src import backtest, evaluate


@pytest.fixture
def results():
    # Two periods of two days, with 10 sold every day.
    rows = [
        # model, fold, forecast
        ("Baseline", 1, 20), ("Baseline", 1, 20),
        ("Baseline", 2, 10), ("Baseline", 2, 10),
        ("LightGBM", 1, 15), ("LightGBM", 1, 5),
        ("LightGBM", 2, 12), ("LightGBM", 2, 12),
    ]
    df = pd.DataFrame(rows, columns=["model", "fold", "forecast"])
    return df.assign(family="A", actual=10.0)


def test_improvement_over_baseline(results):
    scores = evaluate.add_improvement(backtest.score(results))
    # Baseline misses 20 of 40 sold (50%). LightGBM misses 14 of 40 (35%).
    assert scores.loc[("A", "LightGBM"), "points_better"] == pytest.approx(15)


def test_wins_are_counted_per_period(results):
    assert evaluate.count_wins(results).loc["A", "LightGBM"] == 1


def test_daily_misses_can_cancel_in_the_total(results):
    totals = evaluate.score_fortnight_totals(results)
    # Period 1: +5 and -5 cancel. Period 2: 4 too many. So 4 missed of 40 sold.
    assert totals.loc[("A", "LightGBM"), "wape"] == pytest.approx(0.1)
