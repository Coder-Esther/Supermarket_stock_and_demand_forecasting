"""Test a forecast the way it would really be used.

A backtest pretends to stand on a past date, forecasts the next 14 days, then
compares the forecast with what happened. We repeat this over several periods,
because one lucky or unlucky fortnight proves little.
"""

import pandas as pd

from src import clean_data, config

# The only columns a model may see about the days it is forecasting. Sales are
# not on the list, so a model cannot see the answer even by accident.
KNOWN_IN_ADVANCE = [
    "date",
    "family",
    "onpromotion",  # assumes promotions are planned at least 14 days ahead
    "is_day_off",
    "is_near_holiday",
    "is_event",
    "is_make_up_work_day",
]


def load_model_data():
    """Cleaned sales joined to the holiday calendar."""
    daily = pd.read_csv(config.PROCESSED_DIR / "daily_sales.csv", parse_dates=["date"])
    calendar = pd.read_csv(config.PROCESSED_DIR / "calendar.csv", parse_dates=["date"])
    # validate raises an error if the join would duplicate any sales rows.
    return daily.merge(calendar, on="date", how="left", validate="many_to_one")


def mae(actual, forecast):
    """Mean absolute error: how many units we miss by on a typical day."""
    return (actual - forecast).abs().mean()


def wape(actual, forecast):
    """Total error as a share of total sales, so families can be compared.

    Returns NaN if nothing was sold, because the share is then undefined.
    """
    total = actual.sum()
    return (actual - forecast).abs().sum() / total if total > 0 else float("nan")


def make_fold_starts(last_day, n_folds=config.N_BACKTEST_FOLDS, horizon=config.HORIZON_DAYS):
    """Return the first day of each back-to-back test period, oldest first."""
    last_start = pd.Timestamp(last_day) - pd.Timedelta(days=horizon - 1)
    return [last_start - pd.Timedelta(days=horizon * i) for i in reversed(range(n_folds))]


def get_history(family_data, forecast_start):
    """Return only what was known on the evening before `forecast_start`."""
    history = family_data[family_data["date"] < forecast_start].copy()
    # A zero run may only be visible thanks to later days, so the flag has to be
    # worked out again using the history alone.
    open_sales = history.loc[~history["is_closed"], "sales"]
    zero_run = clean_data.flag_zero_runs(open_sales, config.ZERO_RUN_DAYS)
    history["suspected_unavailable"] = zero_run.reindex(history.index, fill_value=False)
    return history


def run_backtest(data, models, last_day, n_folds=config.N_BACKTEST_FOLDS):
    """Forecast every period for every family with every model.

    `models` maps a name to a function that takes (history, future) and returns
    one forecast per row of `future`.
    """
    results = []
    for family, family_data in data.groupby("family", sort=False):
        for fold, start in enumerate(make_fold_starts(last_day, n_folds), start=1):
            end = start + pd.Timedelta(days=config.HORIZON_DAYS - 1)
            history = get_history(family_data, start)
            period = family_data[family_data["date"].between(start, end)]
            future = period[KNOWN_IN_ADVANCE]

            for name, forecast in models.items():
                predicted = forecast(history.copy(), future.copy())
                results.append(pd.DataFrame({
                    "family": family,
                    "model": name,
                    "fold": fold,
                    "date": period["date"],
                    "days_ahead": (period["date"] - start).dt.days + 1,
                    "actual": period["sales"],
                    # Selling a negative number of units is impossible.
                    "forecast": pd.Series(predicted, index=period.index).clip(lower=0),
                    # For reporting only. Models never receive this version.
                    "suspected_unavailable": period["suspected_unavailable"],
                }))
    results = pd.concat(results, ignore_index=True)
    if results["forecast"].isna().any():
        raise ValueError("A model returned a missing forecast")
    return results


def score(results, by=("family", "model")):
    """MAE and WAPE for each group, pooling all of its days."""
    groups = results.groupby(list(by), sort=False)
    return groups.apply(lambda g: pd.Series({
        "average_sales": g["actual"].mean(),
        "mae": mae(g["actual"], g["forecast"]),
        "wape": wape(g["actual"], g["forecast"]),
        # Positive means we forecast too much on average, negative too little.
        "bias": (g["forecast"] - g["actual"]).mean(),
    }))
