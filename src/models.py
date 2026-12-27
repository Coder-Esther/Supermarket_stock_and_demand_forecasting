"""The two models that try to beat the baseline.

Both take (history, future) and return one forecast per future day. Both
estimate DEMAND, meaning sales if the product is on the shelf. If a product is
out of stock during the test, they will look wrong, and we accept that.

The settings were chosen once, before any scoring, and kept simple.
"""

import lightgbm as lgb
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from src import config, features

HOLT_WINTERS_DAYS = 365  # one year is plenty to learn level and weekly pattern

LIGHTGBM_SETTINGS = {
    # Learn typical (median) sales. Training on squared error instead would let
    # a single 1,935-unit day pull the forecast up.
    "objective": "regression_l1",
    "n_estimators": 300,
    "learning_rate": 0.03,  # many small steps are steadier than a few big ones
    "num_leaves": 15,  # small trees, because we have under 1,300 rows
    "min_child_samples": 20,  # each rule must rest on at least 20 days
    # These three make the result identical every time it runs.
    "random_state": 42,
    "deterministic": True,
    "n_jobs": 1,
    "verbose": -1,
}


def forecast_holt_winters(history, future):
    """Level + trend + weekly pattern, giving recent days more weight."""
    recent = history.sort_values("date").tail(HOLT_WINTERS_DAYS)
    hidden = recent["is_closed"] | recent["suspected_unavailable"]
    # The method needs a number for every day. Closed or unavailable days take
    # the previous known value for that weekday.
    weekday = recent["date"].dt.day_of_week
    sales = recent["sales"].mask(hidden).groupby(weekday).ffill()
    sales = sales.loc[sales.first_valid_index():]
    # Only the first week can still have gaps, if the period starts on one.
    sales = sales.fillna(sales.median())

    fitted = ExponentialSmoothing(
        sales.to_numpy(),
        trend="add",
        damped_trend=True,  # flattens the trend so it cannot run away
        seasonal="add",  # adding works even when sales are zero
        seasonal_periods=7,
        initialization_method="estimated",
    ).fit()
    return pd.Series(fitted.forecast(len(future)), index=future.index)


def train_lightgbm(history, future):
    """Train on the history. Return the model and the features to predict."""
    df = features.add_features(history, future)
    is_future = df["date"] >= future["date"].min()
    training = df[
        ~is_future & df["use_for_training"] & (df["date"] >= config.TRAIN_START)
    ]
    model = lgb.LGBMRegressor(**LIGHTGBM_SETTINGS)
    model.fit(training[features.FEATURES], training["sales"])
    return model, df.loc[is_future, features.FEATURES]


def forecast_lightgbm(history, future):
    model, future_features = train_lightgbm(history, future)
    return pd.Series(model.predict(future_features), index=future.index)
