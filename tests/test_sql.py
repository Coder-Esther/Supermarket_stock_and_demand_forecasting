"""Run the real SQL files on tiny made-up tables with known answers."""

import duckdb
import pandas as pd
import pytest

from src import config


@pytest.fixture
def database():
    connection = duckdb.connect()  # no file name = a temporary database in memory
    yield connection
    connection.close()


def run_query(connection, file_name):
    return connection.execute((config.SQL_DIR / file_name).read_text(encoding="utf-8")).df()


def make_daily_sales(sales, start="2017-03-06"):
    """One family with one row per day. 6 March 2017 is a Monday."""
    return pd.DataFrame({
        "date": pd.date_range(start, periods=len(sales)),
        "family": "A",
        "sales": sales,
        "is_closed": False,
        "suspected_unavailable": False,
    })


def test_zero_runs_need_seven_open_days(database):
    # Six zeros (too short), a sale, then seven zeros split by a closed day.
    daily_sales = make_daily_sales([0.0] * 6 + [5.0] + [0.0] * 8 + [5.0])
    daily_sales.loc[10, "is_closed"] = True
    database.register("daily_sales", daily_sales)

    result = run_query(database, "07_zero_sales_runs.sql")

    assert len(result) == 1  # the closed day did not split the run
    assert result.loc[0, "zero_days"] == 7
    assert result.loc[0, "first_day"] == pd.Timestamp("2017-03-13")


def test_recent_trend_uses_the_right_days(database):
    # 28 days at 10, then 7 days at 15. The 999 is too old to count.
    database.register("daily_sales", make_daily_sales([999.0] + [10.0] * 28 + [15.0] * 7))
    result = run_query(database, "04_recent_trend.sql").loc[0]
    assert result["avg_previous_28_days"] == 10
    assert result["avg_last_7_days"] == 15
    assert result["pct_change"] == 50


def test_holiday_is_compared_with_the_same_weekday(database):
    # Four Mondays in March: three ordinary days selling 10, one holiday selling
    # 20. The other days sell 100, and must not affect the Monday comparison.
    daily_sales = make_daily_sales(([10.0] + [100.0] * 6) * 3 + [20.0])
    calendar = pd.DataFrame({"date": daily_sales["date"]})
    for flag in ["is_day_off", "is_near_holiday", "is_event",
                 "is_make_up_work_day", "is_earthquake_period"]:
        calendar[flag] = False
    calendar.loc[21, "is_day_off"] = True
    database.register("daily_sales", daily_sales)
    database.register("calendar", calendar)

    result = run_query(database, "06_holiday_effect.sql")

    assert result["day_type"].tolist() == ["day off"]
    assert result.loc[0, "sales_index"] == 200
