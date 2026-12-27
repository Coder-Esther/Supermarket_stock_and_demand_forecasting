"""Forecast the next 14 days and turn the forecast into a reorder plan.

Run from the project folder:  python -m src.plan
"""

import pandas as pd

from src import backtest, clean_data, config, models, reorder

# The practice periods and the test periods together: 16 forecasts of 14 days.
# More past errors make a more dependable safety stock.
ERROR_FOLDS = 2 * config.N_BACKTEST_FOLDS

FORECAST_FILE = config.PROCESSED_DIR / "forecast_next_14_days.csv"
ERRORS_FILE = config.PROCESSED_DIR / "forecast_errors.csv"
PLAN_FILE = config.PROCESSED_DIR / "reorder_plan.csv"
SENSITIVITY_FILE = config.PROCESSED_DIR / "reorder_sensitivity.csv"


def forecast_next_14_days(data):
    """Forecast the days straight after the data ends, using planned promotions."""
    start = data["date"].max() + pd.Timedelta(days=1)
    end = start + pd.Timedelta(days=config.HORIZON_DAYS - 1)

    # test.csv lists planned promotions for future dates, but no sales.
    planned = clean_data.load_raw("test")
    planned = planned[(planned["store_nbr"] == config.STORE_NBR) & planned["date"].between(start, end)]
    calendar = pd.read_csv(config.PROCESSED_DIR / "calendar.csv", parse_dates=["date"])
    planned = planned.merge(calendar, on="date", validate="many_to_one")

    forecasts = []
    for family in config.FAMILIES:
        future = planned.loc[planned["family"] == family, backtest.KNOWN_IN_ADVANCE]
        if len(future) != config.HORIZON_DAYS:
            raise ValueError(f"{family}: expected {config.HORIZON_DAYS} future days, got {len(future)}")
        history = backtest.get_history(data[data["family"] == family], start)
        predicted = models.forecast_lightgbm(history, future).clip(lower=0)
        forecasts.append(future[["date", "family", "onpromotion"]].assign(forecast=predicted))
    return pd.concat(forecasts, ignore_index=True)


def make_plan(forecasts, errors, service_level=config.ASSUMED_SERVICE_LEVEL,
              lead_times=config.ASSUMED_LEAD_TIME_DAYS):
    """One row per family. Assumed and simulated columns say so in their names."""
    rows = []
    for family in config.FAMILIES:
        forecast = forecasts.loc[forecasts["family"] == family].sort_values("date")["forecast"]
        lead_time = lead_times[family]
        family_errors = reorder.errors_while_at_risk(errors[errors["family"] == family], lead_time)
        spare = reorder.safety_stock(family_errors, service_level)
        stock = round(forecast.mean() * config.SIMULATED_STOCK_DAYS)
        rows.append({
            "family": family,
            "forecast_14_days": round(forecast.sum()),
            "assumed_lead_time_days": lead_time,
            "assumed_service_level": service_level,
            "assumed_cover_days": config.ASSUMED_COVER_DAYS,
            "expected_sales_at_risk": round(forecast.iloc[: reorder.days_at_risk(lead_time)].sum()),
            "safety_stock": spare,
            "reorder_point": reorder.reorder_point(forecast, lead_time, spare),
            "simulated_stock": stock,
            "days_until_order": reorder.days_until_order(stock, forecast, lead_time, spare),
            "order_today": reorder.order_quantity(
                stock, forecast, lead_time, config.ASSUMED_COVER_DAYS, spare),
        })
    return pd.DataFrame(rows)


def make_sensitivity(forecasts, errors):
    """Repeat the plan for other lead times and service levels."""
    rows = []
    for lead_time in range(1, config.HORIZON_DAYS - config.ASSUMED_COVER_DAYS + 1):
        for service_level in (0.80, 0.90, 0.95):
            same_for_all = dict.fromkeys(config.FAMILIES, lead_time)
            rows.append(make_plan(forecasts, errors, service_level, same_for_all))
    columns = ["family", "assumed_lead_time_days", "assumed_service_level",
               "expected_sales_at_risk", "safety_stock", "reorder_point"]
    return pd.concat(rows, ignore_index=True)[columns]


def main():
    data = backtest.load_model_data()
    errors = backtest.run_backtest(
        data, {"LightGBM": models.forecast_lightgbm},
        last_day=data["date"].max(), n_folds=ERROR_FOLDS,
    )
    forecasts = forecast_next_14_days(data)
    plan = make_plan(forecasts, errors)

    errors.to_csv(ERRORS_FILE, index=False)
    forecasts.to_csv(FORECAST_FILE, index=False)
    plan.to_csv(PLAN_FILE, index=False)
    make_sensitivity(forecasts, errors).to_csv(SENSITIVITY_FILE, index=False)
    print(f"Forecast: {forecasts['date'].min():%d %b %Y} to {forecasts['date'].max():%d %b %Y}")
    print(plan.T.to_string(header=False))


if __name__ == "__main__":
    main()
