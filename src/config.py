"""Project settings in one place.

Change the store or product families here and the rest of the project follows.
Keeping these out of the other files means no setting is hidden or repeated.
"""

from pathlib import Path

# --- Folders ---------------------------------------------------------------
# Built from this file's location, so the code works on any computer.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
RAW_ZIP = RAW_DIR / "store-sales-time-series-forecasting.zip"
DATABASE = PROCESSED_DIR / "store_sales.duckdb"
SQL_DIR = PROJECT_ROOT / "sql"

# --- Scope -----------------------------------------------------------------
STORE_NBR = 44  # Quito

# Names must match the "family" column in train.csv exactly.
FAMILIES = {
    "DAIRY": "steady",
    "HOME AND KITCHEN I": "promotion-affected",
    "HOME APPLIANCES": "irregular",
}

# --- Data cleaning rules ----------------------------------------------------
# On ordinary days Home Appliances sells nothing roughly 1 day in 8, so seven
# zeros in a row is very unlikely to be chance. It suggests "not available".
ZERO_RUN_DAYS = 7

# Flag a day that sells over 5 times the usual amount. Flag only, never delete.
OUTLIER_RATIO = 5

# --- Forecasting -----------------------------------------------------------
HORIZON_DAYS = 14  # the manager asked for the next 14 days
N_BACKTEST_FOLDS = 8  # 8 x 14 = 112 days, 26 April to 15 August 2017
# Exploration and model settings may only use data from before this date.
# Choosing features by looking at the test period would be a form of leakage.
BACKTEST_START = "2017-04-26"
# Dairy sales jumped company-wide in late 2013, so 2013 is a poor guide.
TRAIN_START = "2014-01-01"

# --- Reordering: ASSUMPTIONS, NOT DATA -------------------------------------
# The Kaggle data has no lead times or stock levels. These are placeholders
# that a real manager would replace with their own figures.
ASSUMED_LEAD_TIME_DAYS = {
    "DAIRY": 3,
    "HOME AND KITCHEN I": 7,
    "HOME APPLIANCES": 7,
}
ASSUMED_SERVICE_LEVEL = 0.95

# How many days of sales each order should cover, after it arrives.
ASSUMED_COVER_DAYS = 7

# Pretend stock on hand, measured in days of forecast sales. SIMULATED: the
# data has no stock levels. A real manager would type in a stock count.
SIMULATED_STOCK_DAYS = 7
