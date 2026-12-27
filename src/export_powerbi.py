"""Save tidy CSV files for Power BI in data/processed/powerbi.

Run from the project folder:  python -m src.export_powerbi
(Run src.evaluate and src.plan first, because this uses their results.)

The files form a "star": two lookup tables (dates and families) that every other
table connects to. In Power BI, link them on `date` and `family`.
"""

import pandas as pd

from src import backtest, config, evaluate, plan

EXPORT_DIR = config.PROCESSED_DIR / "powerbi"


def make_dates(calendar):
    """One row per date, with the columns people like to filter by."""
    dates = calendar.copy()
    dates["year"] = dates["date"].dt.year
    dates["month_number"] = dates["date"].dt.month
    dates["month"] = dates["date"].dt.strftime("%b")
    dates["weekday_number"] = dates["date"].dt.day_of_week + 1  # sorts Monday first
    dates["weekday"] = dates["date"].dt.strftime("%a")
    return dates


def make_tables():
    def read(path):
        return pd.read_csv(path, parse_dates=["date"])

    results = read(evaluate.RESULTS_FILE)
    # WAPE is calculated here because averaging daily percentages in Power BI
    # would give a different, wrong answer.
    scores = evaluate.add_improvement(backtest.score(results)).reset_index()
    results["absolute_error"] = (results["forecast"] - results["actual"]).abs()

    return {
        "dates": make_dates(read(config.PROCESSED_DIR / "calendar.csv")),
        "families": pd.DataFrame(config.FAMILIES.items(), columns=["family", "sales_pattern"]),
        "sales": read(config.PROCESSED_DIR / "daily_sales.csv"),
        "forecast": read(plan.FORECAST_FILE),
        "test_results": results,
        "model_scores": scores,
        "reorder_plan": pd.read_csv(plan.PLAN_FILE),
        "reorder_sensitivity": pd.read_csv(plan.SENSITIVITY_FILE),
    }


def check_links(tables):
    """Every table must connect to the lookup tables, or Power BI loses rows."""
    lookups = {"date": tables["dates"]["date"], "family": tables["families"]["family"]}
    for column, values in lookups.items():
        if values.duplicated().any():
            raise ValueError(f"The {column} lookup has repeated values")
        for name, table in tables.items():
            if column in table and not table[column].isin(values).all():
                raise ValueError(f"{name} has a {column} missing from the lookup table")


def main():
    tables = make_tables()
    check_links(tables)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        table.to_csv(EXPORT_DIR / f"{name}.csv", index=False)
        print(f"{name}.csv: {len(table):,} rows, {len(table.columns)} columns")


if __name__ == "__main__":
    main()
