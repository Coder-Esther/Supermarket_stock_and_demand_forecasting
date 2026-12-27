"""Load the raw and cleaned data into one DuckDB database file.

Run from the project folder:  python -m src.build_database
(Run src.clean_data first, because the cleaned tables come from its output.)
"""

import duckdb

from src import config

# Table name -> the CSV it comes from.
TABLES = {
    # Every store and family, exactly as downloaded.
    "all_sales": config.RAW_DIR / "train.csv",
    "stores": config.RAW_DIR / "stores.csv",
    "transactions": config.RAW_DIR / "transactions.csv",
    # Our store and families, cleaned in Stage 2.
    "daily_sales": config.PROCESSED_DIR / "daily_sales.csv",
    "calendar": config.PROCESSED_DIR / "calendar.csv",
}

# The columns that identify one row. If a key repeats, a join would duplicate
# sales, so we check for this when loading.
KEYS = {
    "all_sales": "date, store_nbr, family",
    "stores": "store_nbr",
    "transactions": "date, store_nbr",
    "daily_sales": "date, family",
    "calendar": "date",
}


def build_database(path=config.DATABASE):
    with duckdb.connect(str(path)) as connection:
        for table, csv_file in TABLES.items():
            connection.execute(
                f"CREATE OR REPLACE TABLE {table} AS SELECT * FROM read_csv(?)",
                [str(csv_file)],
            )
            rows, unique_keys = connection.execute(
                f"SELECT (SELECT count(*) FROM {table}), "
                f"(SELECT count(*) FROM (SELECT DISTINCT {KEYS[table]} FROM {table}))"
            ).fetchone()
            if rows == 0 or rows != unique_keys:
                raise ValueError(f"{table}: {rows} rows but {unique_keys} unique keys")
            print(f"{table}: {rows:,} rows")


if __name__ == "__main__":
    build_database()
