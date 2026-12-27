"""Prove that the features never use sales from the last 14 days or later."""

import pandas as pd

from src import backtest, features, models
from tests.test_backtest import make_data, split


def make_parts(sales):
    data = make_data(sales)
    data["promo_recorded"] = True
    return split(data)


def test_lag_and_rolling_values_by_hand():
    # Sales are 0, 1, 2, ... so the value tells us which day it came from.
    history, future = make_parts(range(100))
    last_day = features.add_features(history, future).iloc[-1]  # day 99
    assert last_day["lag_14"] == 85
    assert last_day["lag_28"] == 71
    assert last_day["same_weekday_mean_4"] == (85 + 78 + 71 + 64) / 4
    assert last_day["rolling_mean_28"] == sum(range(58, 86)) / 28


def test_no_feature_uses_sales_from_the_last_14_days():
    # Change the 13 newest days. On day 1 the lag of 14 reaches the day just
    # before them, so not a single feature may change.
    history, future = make_parts([10 + day % 7 for day in range(100)])
    changed = history.copy()
    changed.loc[changed.index[-13:], "sales"] = 9999.0

    day_1 = features.add_features(history, future)[features.FEATURES].iloc[-14]
    day_1_changed = features.add_features(changed, future)[features.FEATURES].iloc[-14]
    pd.testing.assert_series_equal(day_1, day_1_changed)


def test_unavailable_days_are_left_out_of_averages():
    history, future = make_parts([10] * 80)
    history.loc[60:65, ["sales", "suspected_unavailable"]] = [0.0, True]
    result = features.add_features(history, future)
    assert result["rolling_mean_28"].iloc[-1] == 10
    assert not result.loc[60:65, "use_for_training"].any()


def test_both_models_learn_a_simple_weekly_pattern():
    weekly = [10, 20, 30, 40, 50, 60, 70]
    history, future = make_parts(weekly * 60)
    for forecast in (models.forecast_holt_winters, models.forecast_lightgbm):
        predicted = forecast(history, future)
        assert predicted.index.equals(future.index)
        assert (predicted - pd.Series(weekly * 2, index=future.index)).abs().max() < 3


def test_changing_the_future_does_not_change_any_forecast():
    # The strongest leakage test: replace everything after the forecast date
    # with nonsense and check that the whole pipeline gives the same answer.
    data = make_data([10 + day % 7 for day in range(150)])
    data["promo_recorded"] = True
    changed = data.copy()
    changed.loc[136:, "sales"] = 9999.0  # the 14 days being forecast

    names = {"holt_winters": models.forecast_holt_winters,
             "lightgbm": models.forecast_lightgbm}
    last_day = data["date"].max()
    before = backtest.run_backtest(data, names, last_day, n_folds=1)
    after = backtest.run_backtest(changed, names, last_day, n_folds=1)
    pd.testing.assert_series_equal(before["forecast"], after["forecast"])
