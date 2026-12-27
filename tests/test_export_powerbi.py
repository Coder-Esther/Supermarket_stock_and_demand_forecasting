"""Check the rules that keep the Power BI tables connected."""

import pandas as pd
import pytest

from src import export_powerbi


def make_tables(sales_family="A"):
    day = pd.Timestamp("2017-01-02")
    return {
        "dates": pd.DataFrame({"date": [day]}),
        "families": pd.DataFrame({"family": ["A"]}),
        "sales": pd.DataFrame({"date": [day], "family": [sales_family]}),
    }


def test_connected_tables_pass():
    export_powerbi.check_links(make_tables())


def test_unknown_family_is_caught():
    with pytest.raises(ValueError, match="sales has a family missing"):
        export_powerbi.check_links(make_tables(sales_family="B"))


def test_date_columns():
    calendar = pd.DataFrame({"date": pd.to_datetime(["2017-01-01"])})  # a Sunday
    row = export_powerbi.make_dates(calendar).iloc[0]
    assert (row["year"], row["month"], row["weekday"], row["weekday_number"]) == (2017, "Jan", "Sun", 7)
