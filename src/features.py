"""Turn past sales and the calendar into features for LightGBM.

THE KEY RULE: every sales feature looks back at least 14 days.

When we forecast 14 days ahead, the latest sales we know are 14 days older than
the last day we are forecasting. "Sales yesterday" would not exist yet. Using
the same 14-day gap for all 14 days is simple and cannot leak. The cost is that
day 1 ignores some fresher sales that we would really have.
"""

import pandas as pd

from src import config

MIN_LAG = config.HORIZON_DAYS

FEATURES = [
    "lag_14", "lag_21", "lag_28",
    "rolling_mean_28", "rolling_median_28", "same_weekday_mean_4",
    "day_of_week", "day_of_month", "month",
    "onpromotion",
    "is_day_off", "is_near_holiday", "is_event", "is_make_up_work_day",
]


def add_features(history, future):
    """Return history and future together, one row per day, with features."""
    # Future sales are unknown, so they become blank here.
    df = pd.concat([history, future], ignore_index=True).sort_values("date")
    # Blank out days that say nothing about demand, so a closed or empty-shelf
    # day does not drag the averages down.
    hidden = (df["is_closed"].fillna(False).astype(bool)
              | df["suspected_unavailable"].fillna(False).astype(bool))
    known_sales = df["sales"].where(~hidden)

    # Same weekday two, three and four weeks earlier.
    df["lag_14"] = known_sales.shift(14)
    df["lag_21"] = known_sales.shift(21)
    df["lag_28"] = known_sales.shift(28)

    # Shift first, then average, so the 28 days END 14 days before each row.
    past_sales = known_sales.shift(MIN_LAG)
    df["rolling_mean_28"] = past_sales.rolling(28, min_periods=7).mean()
    df["rolling_median_28"] = past_sales.rolling(28, min_periods=7).median()
    df["same_weekday_mean_4"] = pd.concat(
        [known_sales.shift(days) for days in (14, 21, 28, 35)], axis=1
    ).mean(axis=1)

    df["day_of_week"] = df["date"].dt.day_of_week
    df["day_of_month"] = df["date"].dt.day
    df["month"] = df["date"].dt.month

    # Early promotions were not recorded. Blank means "unknown", which LightGBM
    # treats differently from "no promotion".
    not_recorded = df["promo_recorded"].eq(False)
    df["onpromotion"] = df["onpromotion"].astype(float).mask(not_recorded)

    flags = [name for name in FEATURES if name.startswith("is_")]
    df[flags] = df[flags].astype(int)
    df["use_for_training"] = ~hidden & df["sales"].notna()
    return df
