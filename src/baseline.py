"""The baseline: next Monday will sell the same as the last Monday we saw.

Every other model must beat this. If one cannot, the manager should not use it.
"""


def forecast_same_day_last_week(history, future):
    """Forecast each future day with the latest known sales for that weekday.

    For days 1 to 7 this is exactly "same day last week". For days 8 to 14, last
    week has not happened yet on the forecast date, so the same known week is
    used again. Looking up real sales for those days would be leakage.
    """
    # A closed day says nothing about demand, so use the open week before it.
    open_days = history[~history["is_closed"]].sort_values("date")
    latest_by_weekday = open_days.groupby(open_days["date"].dt.day_of_week)["sales"].last()
    return future["date"].dt.day_of_week.map(latest_by_weekday)
