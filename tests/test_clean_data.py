"""Test the cleaning rules on tiny examples whose answers we can see by eye."""

import pandas as pd
import pytest

from src import clean_data


def make_sales(dates, family, sales, promo=0):
    return pd.DataFrame(
        {"date": pd.to_datetime(dates), "store_nbr": 1, "family": family,
         "sales": sales, "onpromotion": promo}
    )


def test_zero_run_flags_long_runs_only():
    sales = pd.Series([5, 0, 0, 5, 0, 0, 0, 5])
    flagged = clean_data.flag_zero_runs(sales, min_days=3)
    assert flagged.tolist() == [False] * 4 + [True] * 3 + [False]


def test_outlier_is_flagged_but_normal_days_are_not():
    sales = pd.Series([10.0] * 10 + [60.0] + [10.0] * 3)
    flagged = clean_data.flag_outliers(sales, ratio=5)
    assert flagged[flagged].index.tolist() == [10]


def test_outlier_check_ignores_the_future():
    # The answer for the first 11 days must not change when later days arrive.
    past = pd.Series([10.0] * 10 + [60.0])
    with_future = pd.concat([past, pd.Series([900.0] * 5)], ignore_index=True)
    before = clean_data.flag_outliers(past, ratio=5)
    after = clean_data.flag_outliers(with_future, ratio=5)
    assert before.tolist() == after.iloc[:11].tolist()


def test_missing_date_is_added_as_closed_and_sales_are_kept():
    # 25 December is absent, and on the 26th only family B sells.
    dates = ["2016-12-24", "2016-12-26"]
    sales = pd.concat([
        make_sales(dates, "A", [7.0, 0.0], promo=1),
        make_sales(dates, "B", [3.0, 4.0]),
    ])
    result = clean_data.clean_sales(sales, store_nbr=1, families=["A"])
    assert result["sales"].tolist() == [7.0, 0.0, 0.0]
    # The 26th is open: A sold nothing, but B did.
    assert result["is_closed"].tolist() == [False, True, False]


def test_duplicates_stop_the_code():
    sales = make_sales(["2016-01-01", "2016-01-01"], "A", [1.0, 1.0])
    with pytest.raises(ValueError, match="Duplicate"):
        clean_data.check_sales(sales)


def test_calendar_handles_moved_local_and_double_holidays():
    rows = [
        # date, type, locale, locale_name, description, transferred
        ("2016-05-24", "Holiday", "National", "Ecuador", "Moved", True),
        ("2016-05-27", "Transfer", "National", "Ecuador", "New date", False),
        ("2016-05-28", "Holiday", "Local", "Guayaquil", "Other city", False),
        ("2016-05-29", "Holiday", "National", "Ecuador", "One", False),
        ("2016-05-29", "Event", "National", "Ecuador", "Two", False),
        ("2016-05-30", "Event", "National", "Ecuador", "Terremoto Manabi+1", False),
    ]
    columns = ["date", "type", "locale", "locale_name", "description", "transferred"]
    holidays = pd.DataFrame(rows, columns=columns)
    holidays["date"] = pd.to_datetime(holidays["date"])
    stores = pd.DataFrame({"store_nbr": [1], "city": ["Quito"], "state": ["Pichincha"]})
    dates = pd.date_range("2016-05-24", "2016-05-30")

    result = clean_data.clean_calendar(holidays, stores, 1, dates).set_index("date")

    assert len(result) == len(dates)  # one row per date, no duplicates
    assert result.index[result["is_day_off"]].day.tolist() == [27, 29]
    assert result.loc["2016-05-29", "holiday_name"] == "One | Two"
    assert result.index[result["is_event"]].day.tolist() == [29]
    assert result.index[result["is_earthquake_period"]].day.tolist() == [30]


def test_oil_is_only_filled_forwards():
    oil = pd.DataFrame(
        {"date": pd.to_datetime(["2016-01-02", "2016-01-04"]), "dcoilwtico": [50.0, 60.0]}
    )
    result = clean_data.clean_oil(oil, pd.date_range("2016-01-01", "2016-01-04"))
    assert pd.isna(result["oil_price"].iloc[0])  # nothing known yet
    assert result["oil_price"].iloc[1:].tolist() == [50.0, 50.0, 60.0]
