"""Dashboard for the operations manager.

Run from the project folder:  python -m streamlit run app/dashboard.py

The app does no forecasting. It reads the saved forecast, then redoes the reorder
sums whenever the manager changes an input, so it responds instantly.
"""

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# Lets the app find the src folder.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import backtest, config, evaluate, plan, reorder  # noqa: E402

BLUE, ORANGE, GREY = "#257de0", "#f47230", "#8c8c8c"
MODEL = "LightGBM"
UNRELIABLE_WAPE = 0.5  # warn when the total miss is over half of sales


def nice_name(family):
    return family.title().replace(" And ", " and ")


@st.cache_data
def load_data():
    """Read the saved results once, then keep them in memory."""
    def read(path):
        return pd.read_csv(path, parse_dates=["date"])

    return {
        "sales": read(config.PROCESSED_DIR / "daily_sales.csv"),
        "forecast": read(plan.FORECAST_FILE),
        "errors": read(plan.ERRORS_FILE),
        "scores": backtest.score(read(evaluate.RESULTS_FILE)),
    }


st.set_page_config(page_title="Demand forecast and reorder planner", layout="wide")

try:
    data = load_data()
except FileNotFoundError as error:
    st.error(f"A results file is missing: {error.filename}. Run the commands in the README first.")
    st.stop()

# --- Inputs ------------------------------------------------------------------
with st.sidebar:
    family = st.selectbox("Product family", list(config.FAMILIES), format_func=nice_name)
    forecast_rows = data["forecast"][data["forecast"]["family"] == family].sort_values("date")
    forecast = forecast_rows.set_index("date")["forecast"]

    st.subheader("Your numbers")
    st.caption("The data has no stock levels or delivery times. "
               "These starting values are made up, so replace them with yours.")
    # Each key includes the family, so every family keeps its own inputs.
    stock = st.number_input(
        "Stock on hand now (units)", min_value=0, step=1, key=f"stock {family}",
        value=round(forecast.mean() * config.SIMULATED_STOCK_DAYS),
    )
    lead_time = st.slider(
        "Delivery time (days)", 1, 7, config.ASSUMED_LEAD_TIME_DAYS[family], key=f"lead {family}",
        help="Days between placing an order and being able to sell it.",
    )
    service_percent = st.select_slider(
        "Service level (%)", [80, 85, 90, 95], round(100 * config.ASSUMED_SERVICE_LEVEL),
        key=f"service {family}",
        help="How often stock should last until the next delivery. Higher needs more stock.",
    )
    cover_days = st.slider(
        "Days each order should cover", 1, 7, config.ASSUMED_COVER_DAYS, key=f"cover {family}",
    )

# --- Reorder sums --------------------------------------------------------------
family_errors = data["errors"][data["errors"]["family"] == family]
spare = reorder.safety_stock(
    reorder.errors_while_at_risk(family_errors, lead_time), service_percent / 100
)
point = reorder.reorder_point(forecast, lead_time, spare)
order = reorder.order_quantity(stock, forecast, lead_time, cover_days, spare)
wait = reorder.days_until_order(stock, forecast, lead_time, spare)
today = forecast.index[0] - pd.Timedelta(days=1)  # the last day with real sales

# --- Page ----------------------------------------------------------------------
st.title("Demand forecast and reorder planner")
st.caption(f"Store {config.STORE_NBR}. Planned on the evening of {today:%A %d %B %Y}, "
           "when the sales data ends.")

# Warnings come first, so nobody acts on an order before seeing them.
wape = data["scores"].loc[(family, MODEL), "wape"]
sales = data["sales"][data["sales"]["family"] == family].set_index("date")["sales"]
days_without_sales = (sales.index.max() - sales[sales > 0].index.max()).days
needs_checking = wape > UNRELIABLE_WAPE or days_without_sales >= config.ZERO_RUN_DAYS

if days_without_sales >= config.ZERO_RUN_DAYS:
    st.error(f"**Nothing sold for the last {days_without_sales} days.** "
             "Check whether this product is out of stock or no longer sold.")
if wape > UNRELIABLE_WAPE:
    st.error(f"**This forecast is not reliable.** In testing, daily misses "
             f"added up to {wape:.0%} of sales.")

if order > 0 and needs_checking:
    st.warning(f"**Check before ordering.** The sums suggest {order:,} units, "
               "but someone should confirm that this makes sense.")
elif order > 0:
    st.warning(f"**Order {order:,} units of {nice_name(family)} today.** "
               f"Stock of {stock:,} is at or below the reorder point of {point:,}.")
elif wait is None:
    st.success("**No order needed today,** or in the days this forecast can check.")
else:
    st.success(f"**No order needed today.** Expect to order on the evening of "
               f"{today + pd.Timedelta(days=wait):%A %d %B}.")

with st.container(horizontal=True):
    st.metric("Forecast, next 14 days", f"{forecast.sum():,.0f}", border=True)
    st.metric("Safety stock", f"{spare:,}", border=True,
              help="Spare units in case you sell more than forecast.")
    st.metric("Reorder point", f"{point:,}", border=True,
              help="When stock falls to this level, place an order.")
    st.metric("Suggested order today", f"{order:,}", border=True)

forecast_tab, stock_tab, trust_tab = st.tabs(["Forecast", "When to reorder", "Can I trust this?"])

with forecast_tab:
    st.subheader("Recent sales and the next 14 days")
    chart = pd.DataFrame({"Actual sales": sales.tail(42), "Forecast": forecast})
    st.line_chart(chart, color=[GREY, BLUE], x_label="", y_label="Units per day",
                  alt=f"Daily {nice_name(family)} sales for six weeks, then a 14-day forecast")
    table = forecast_rows[["date", "forecast", "onpromotion"]]
    st.dataframe(
        table, hide_index=True, alt="Forecast units and planned promotions for each day",
        column_config={
            "date": st.column_config.DateColumn("Date", format="ddd D MMM YYYY"),
            "forecast": st.column_config.NumberColumn("Forecast units", format="%.0f"),
            "onpromotion": st.column_config.NumberColumn("Items on promotion (planned)"),
        },
    )
    st.download_button("Download forecast (CSV)", table.to_csv(index=False),
                       file_name=f"forecast_{family.lower().replace(' ', '_')}.csv", mime="text/csv")

with stock_tab:
    st.subheader("Expected stock if you order nothing")
    days = range(len(forecast) - reorder.days_at_risk(lead_time) + 1)
    expected = pd.DataFrame({
        # Stock cannot fall below an empty shelf.
        "Expected stock": [max(0, stock - forecast.iloc[:day].sum()) for day in days],
        "Reorder point": [reorder.reorder_point(forecast.iloc[day:], lead_time, spare) for day in days],
    }, index=[today + pd.Timedelta(days=day) for day in days])
    st.line_chart(expected, color=[BLUE, ORANGE], x_label="", y_label="Units",
                  alt="Expected stock falling towards the reorder point")
    st.caption("Order on the first day the blue line is at or below the orange line. "
               "It starts from the stock you entered.")

    st.subheader("How the reorder point is worked out")
    risk_days = reorder.days_at_risk(lead_time)
    st.markdown(
        f"- **Days stock must last:** {lead_time} for delivery + 1 until the next stock count "
        f"= **{risk_days} days**\n"
        f"- **Expected sales in those days:** {point - spare:,} units\n"
        f"- **Safety stock:** {spare:,} units\n"
        f"- **Reorder point:** {point - spare:,} + {spare:,} = **{point:,} units**"
    )

with trust_tab:
    st.subheader("How the forecast did in testing")
    st.write("Total daily misses as a share of sales, over eight 14-day tests. Lower is better.")
    scores = data["scores"].loc[family, ["wape", "mae"]].reset_index()
    scores["wape"] *= 100
    st.dataframe(
        scores, hide_index=True, alt="Test scores for each forecasting method",
        column_config={
            "model": "Method",
            "wape": st.column_config.NumberColumn("Miss as a share of sales", format="%.1f%%"),
            "mae": st.column_config.NumberColumn("Typical miss per day (units)", format="%.1f"),
        },
    )
    st.caption(f"This page uses {MODEL}. The baseline repeats the same day last week.")
    st.subheader("What is real and what is not")
    st.markdown(
        "- **Real:** past sales, promotions and forecast errors, from Corporación Favorita.\n"
        "- **Entered or assumed:** stock on hand, delivery time, service level and days to cover.\n"
        "- **Not included:** shelf life, late deliveries, and sales lost when shelves were empty."
    )
