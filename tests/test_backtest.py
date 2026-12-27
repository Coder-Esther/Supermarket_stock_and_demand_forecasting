"""Test the baseline, the scores, and above all that nothing leaks."""

import pandas as pd
import pytest

from src import backtest, baseline, config


def make_data(sales, start="2017-01-02"):
    """One family with one row per day. 2 January 2017 is a Monday."""
    data = pd.DataFrame({
        "date": pd.date_range(start, periods=len(sales)),
        "family": "A",
        "sales": [float(value) for value in sales],
        "onpromotion": 0,
        "is_closed": False,
        "suspected_unavailable": False,
    })
    for flag in ["is_day_off", "is_near_holiday", "is_event", "is_make_up_work_day"]:
        data[flag] = False
    return data


def split(data, days=14):
    return data.iloc[:-days], data.iloc[-days:][backtest.KNOWN_IN_ADVANCE]


def test_baseline_repeats_the_last_known_week_twice():
    last_week = [1, 2, 3, 4, 5, 6, 7]
    # The final 14 days hold 999, which must never appear in the forecast.
    history, future = split(make_data([50] * 7 + last_week + [999] * 14))
    forecast = baseline.forecast_same_day_last_week(history, future)
    assert forecast.tolist() == last_week * 2


def test_baseline_skips_closed_days():
    data = make_data([10] * 7 + [20] * 7 + [0] * 14)
    data.loc[13, ["sales", "is_closed"]] = [0.0, True]  # the latest Sunday
    forecast = baseline.forecast_same_day_last_week(*split(data))
    assert forecast.tolist() == ([20] * 6 + [10]) * 2


def test_scores_by_hand():
    actual, forecast = pd.Series([10.0, 30.0]), pd.Series([15.0, 25.0])
    assert backtest.mae(actual, forecast) == 5  # misses of 5 and 5
    assert backtest.wape(actual, forecast) == 0.25  # 10 missed out of 40 sold
    assert pd.isna(backtest.wape(pd.Series([0.0]), pd.Series([1.0])))


def test_folds_cover_the_test_period_without_gaps():
    starts = backtest.make_fold_starts("2017-08-15")
    assert starts[0] == pd.Timestamp(config.BACKTEST_START)
    gaps = {(later - earlier).days for earlier, later in zip(starts, starts[1:])}
    assert gaps == {config.HORIZON_DAYS}


def test_models_never_see_the_future():
    data = make_data(range(60))
    seen = []

    def spy(history, future):
        seen.append((history["date"].max(), future["date"].min(), list(future.columns)))
        return pd.Series(0.0, index=future.index)

    backtest.run_backtest(data, {"spy": spy}, data["date"].max(), n_folds=2)
    assert len(seen) == 2
    for last_known, first_forecast, columns in seen:
        assert last_known == first_forecast - pd.Timedelta(days=1)
        assert "sales" not in columns


def test_zero_run_flag_is_rebuilt_from_history_only():
    # Ten zeros in total, but only three have happened by the forecast date.
    data = make_data([5] * 10 + [0] * 10)
    data["suspected_unavailable"] = data["sales"] == 0  # the hindsight version
    history = backtest.get_history(data, data["date"].iloc[13])
    assert len(history) == 13
    assert not history["suspected_unavailable"].any()


def test_a_missing_forecast_is_an_error():
    data = make_data(range(40))
    broken = {"broken": lambda history, future: pd.Series(float("nan"), index=future.index)}
    with pytest.raises(ValueError, match="missing forecast"):
        backtest.run_backtest(data, broken, data["date"].max(), n_folds=1)
