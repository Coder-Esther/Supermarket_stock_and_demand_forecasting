"""Check and clean the raw data for the chosen store and product families.

Run from the project folder:  python -m src.clean_data

The main idea is to FLAG unusual days, not delete or change them. The original
sales number is always kept, so later stages can choose what to do with it.
"""

import pandas as pd

from src import config


def load_raw(name):
    """Read one raw CSV, turning the date column into real dates."""
    return pd.read_csv(config.RAW_DIR / f"{name}.csv", parse_dates=["date"])


def check_sales(sales):
    """Stop with a clear message if a basic rule about the data is broken."""
    key = ["date", "store_nbr", "family"]
    if sales.duplicated(key).any():
        raise ValueError("Duplicate date/store/family rows found")
    if sales[key + ["sales", "onpromotion"]].isna().any().any():
        raise ValueError("Missing values found")
    if (sales["sales"] < 0).any():
        raise ValueError("Negative sales found")


def find_closed_days(store_sales, all_dates):
    """Return the dates when the whole store sold nothing or has no rows.

    We look at all 33 families together. One family selling nothing is normal,
    but every family selling nothing means the store was shut.
    """
    daily_total = store_sales.groupby("date")["sales"].sum()
    # A date missing from the file (25 December) becomes 0 here.
    daily_total = daily_total.reindex(all_dates, fill_value=0)
    return daily_total.index[daily_total == 0]


def flag_zero_runs(sales, min_days):
    """Mark every day in a run of at least `min_days` zero-sales days.

    `sales` must be in date order, with closed days already removed.

    LEAKAGE WARNING: the first day of a run is only flagged because of the days
    after it. When backtesting, run this on data up to the forecast date only.
    """
    is_zero = sales == 0
    # The run number goes up by one each time we switch between zero/non-zero.
    run_number = (is_zero != is_zero.shift()).cumsum()
    run_length = is_zero.groupby(run_number).transform("size")
    return is_zero & (run_length >= min_days)


def flag_outliers(sales, ratio):
    """Mark days that sold more than `ratio` times the recent typical day.

    "Typical" is the median of selling days in the previous 28 rows. The median
    is used because, unlike the mean, one huge day barely moves it. shift(1)
    leaves out the day being checked, so it cannot hide itself.
    """
    selling_days = sales.where(sales > 0)
    typical = selling_days.shift(1).rolling(28, min_periods=7).median()
    return sales > ratio * typical


def clean_sales(sales, store_nbr, families):
    """Return one row per family per calendar day, with quality flags."""
    all_dates = pd.date_range(sales["date"].min(), sales["date"].max(), name="date")
    store_sales = sales[sales["store_nbr"] == store_nbr]
    closed_days = find_closed_days(store_sales, all_dates)

    # Promotions are zero for every store before this date, which suggests they
    # were not being recorded rather than that none took place.
    first_promo_date = sales.loc[sales["onpromotion"] > 0, "date"].min()

    cleaned = []
    for family in families:
        rows = store_sales[store_sales["family"] == family]
        if rows.empty:
            raise ValueError(f"No rows for store {store_nbr}, family {family!r}")

        # Every calendar day must exist, or "7 rows ago" would not always mean
        # "same day last week" when we build lag features.
        df = rows.set_index("date")[["sales", "onpromotion"]].reindex(all_dates)
        df = df.fillna(0)
        df["onpromotion"] = df["onpromotion"].astype(int)
        df.insert(0, "store_nbr", store_nbr)
        df.insert(1, "family", family)

        df["is_closed"] = df.index.isin(closed_days)
        df["promo_recorded"] = df.index >= first_promo_date

        # Closed days are left out so they do not count as "no demand".
        open_sales = df.loc[~df["is_closed"], "sales"]
        zero_run = flag_zero_runs(open_sales, config.ZERO_RUN_DAYS)
        outlier = flag_outliers(open_sales, config.OUTLIER_RATIO)
        df["suspected_unavailable"] = zero_run.reindex(df.index, fill_value=False)
        df["is_outlier"] = outlier.reindex(df.index, fill_value=False)
        cleaned.append(df.reset_index())

    return pd.concat(cleaned, ignore_index=True)


def clean_calendar(holidays, stores, store_nbr, all_dates):
    """Return one row per date with the holidays that apply to this store."""
    store = stores.set_index("store_nbr").loc[store_nbr]
    applies = (
        (holidays["locale"] == "National")
        | ((holidays["locale"] == "Regional") & (holidays["locale_name"] == store["state"]))
        | ((holidays["locale"] == "Local") & (holidays["locale_name"] == store["city"]))
    )
    # transferred=True means the day off was moved, so this date was a normal
    # working day. The new date has its own row, with type "Transfer".
    df = holidays[applies & ~holidays["transferred"]].copy()

    # The file lists the April 2016 earthquake as an "Event". It gets its own
    # column because nobody could have known about it in advance.
    earthquake = df["description"].str.startswith("Terremoto")
    df["is_day_off"] = df["type"].isin(["Holiday", "Transfer", "Bridge"])
    df["is_near_holiday"] = df["type"] == "Additional"  # e.g. Christmas Eve
    df["is_event"] = (df["type"] == "Event") & ~earthquake
    df["is_make_up_work_day"] = df["type"] == "Work Day"
    df["is_earthquake_period"] = earthquake

    # Some dates have two entries. Combining them into one row stops a later
    # join from duplicating sales.
    flags = [column for column in df.columns if column.startswith("is_")]
    calendar = df.groupby("date")[flags].any().reindex(all_dates, fill_value=False)
    names = df.groupby("date")["description"].agg(" | ".join)
    calendar["holiday_name"] = names.reindex(all_dates, fill_value="")
    return calendar.rename_axis("date").reset_index()


def clean_oil(oil, all_dates):
    """Return one price per day, carrying the last known price forward.

    We never fill backwards or draw a line between two prices, because both
    would use a future price.
    """
    price = oil.set_index("date")["dcoilwtico"].reindex(all_dates)
    return pd.DataFrame(
        {"oil_price": price.ffill(), "was_filled": price.isna()}
    ).rename_axis("date").reset_index()


def build_log(raw, cleaned, calendar, oil_daily):
    """List every cleaning decision. All counts come from the data."""
    store = config.STORE_NBR
    one_family = cleaned[cleaned["family"] == cleaned["family"].iloc[0]]
    closed = one_family.loc[one_family["is_closed"], "date"]
    added = closed[~closed.isin(raw["train"]["date"])]

    def by_family(flag):
        counts = cleaned.groupby("family", sort=False)[flag].sum()
        return ", ".join(f"{family}: {count}" for family, count in counts.items())

    transactions = raw["transactions"]
    counted = transactions.loc[transactions["store_nbr"] == store, "date"]
    open_dates = one_family.loc[~one_family["is_closed"], "date"]
    uncounted = open_dates[~open_dates.isin(counted)]
    holidays = raw["holidays_events"]
    first_promo = cleaned.loc[cleaned["promo_recorded"], "date"].min()

    return [
        ("Duplicates, blanks and negative sales",
         "None in the whole sales file",
         "No change. The code stops with an error if any appear",
         "New data could be worse, so the check should run every time"),
        ("Missing dates",
         f"{len(added)} dates absent (all 25 December)" if
         set(added.dt.strftime("%m-%d")) == {"12-25"} else f"{len(added)} dates absent",
         "Add the rows with zero sales and mark `is_closed`",
         "Lag features need every calendar day to exist"),
        ("Store closures",
         f"{len(closed)} days with no sales in any family, including the added dates",
         "Keep and mark `is_closed`",
         "A closed store does not mean customers wanted nothing"),
        ("Long runs of zero sales",
         f"Days in runs of {config.ZERO_RUN_DAYS}+ zeros. {by_family('suspected_unavailable')}",
         "Keep the zeros and mark `suspected_unavailable`",
         "Probably not on sale or out of stock. This is our inference, because "
         "the data has no stock levels to confirm it"),
        ("Short runs of zero sales",
         "Remaining zeros on open days. " + ", ".join(
             f"{family}: {count}" for family, count in
             ((cleaned["sales"] == 0) & ~cleaned["is_closed"]
              & ~cleaned["suspected_unavailable"])
             .groupby(cleaned["family"], sort=False).sum().items()),
         "Keep as real zeros",
         "Slow-moving products genuinely sell nothing on some days"),
        ("Outliers",
         f"Days over {config.OUTLIER_RATIO}x the recent median. {by_family('is_outlier')}",
         "Keep the values and mark `is_outlier`",
         "They may be real bulk purchases or promotions, and we cannot prove "
         "they are errors"),
        ("Early promotions",
         f"No store has a promotion before {first_promo:%d %B %Y}",
         "Mark earlier days `promo_recorded = False`",
         "Treating 'not recorded' as 'no promotion' would mislead a model"),
        ("Moved holidays",
         f"{holidays['transferred'].sum()} holidays in the file were moved",
         "Ignore the original date and use the new one",
         "The original date was a normal working day"),
        ("Holidays that do not apply",
         f"{(calendar['holiday_name'] != '').sum()} dates kept for store {store}",
         "Keep national holidays plus those for the store's own city and state",
         "A holiday in another city should not affect this store"),
        ("Several holidays on one date",
         f"{calendar['holiday_name'].str.contains('|', regex=False).sum()} dates "
         "kept for this store have more than one entry",
         "Combine into one row per date",
         "Joining to several rows would double-count sales"),
        ("Earthquake, April 2016",
         f"{calendar['is_earthquake_period'].sum()} dates are listed as events",
         "Put in a separate column, `is_earthquake_period`",
         "It could not have been known in advance, so it cannot be a forecast input"),
        ("Oil prices",
         f"{oil_daily['was_filled'].sum()} of {len(oil_daily)} days have no price, "
         f"and {oil_daily['oil_price'].isna().sum()} cannot be filled",
         "Carry the last known price forward",
         "Filling backwards would use future information"),
        ("Transactions",
         f"{len(uncounted)} open days have no count: "
         + ", ".join(uncounted.dt.strftime("%d %b %Y")),
         "Leave missing",
         "Used only for exploration, so there is no need to invent values"),
    ]


def save_log(log, path):
    lines = [
        "# Data cleaning log",
        "",
        f"Store {config.STORE_NBR}: {', '.join(config.FAMILIES)}.",
        "",
        "Created by `python -m src.clean_data`. Do not edit by hand.",
        "",
        "| Check | What we found | What we did | Why |",
        "|---|---|---|---|",
    ]
    lines += ["| " + " | ".join(row) + " |" for row in log]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    names = ["train", "test", "transactions", "holidays_events", "oil"]
    raw = {name: load_raw(name) for name in names}
    stores = pd.read_csv(config.RAW_DIR / "stores.csv")
    check_sales(raw["train"])

    cleaned = clean_sales(raw["train"], config.STORE_NBR, config.FAMILIES)
    # The calendar runs to the end of test.csv because future holidays are known.
    all_dates = pd.date_range(raw["train"]["date"].min(), raw["test"]["date"].max())
    calendar = clean_calendar(
        raw["holidays_events"], stores, config.STORE_NBR, all_dates
    )
    oil_daily = clean_oil(raw["oil"], all_dates)

    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    cleaned.to_csv(config.PROCESSED_DIR / "daily_sales.csv", index=False)
    calendar.to_csv(config.PROCESSED_DIR / "calendar.csv", index=False)
    oil_daily.to_csv(config.PROCESSED_DIR / "oil_daily.csv", index=False)
    log = build_log(raw, cleaned, calendar, oil_daily)
    save_log(log, config.PROJECT_ROOT / "reports" / "cleaning_log.md")

    print(f"Saved {len(cleaned):,} cleaned sales rows and {len(log)} decisions")


if __name__ == "__main__":
    main()
