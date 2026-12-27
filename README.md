# Supermarket stock and demand forecasting

A supermarket keeps running out of some products and overstocking others. This project
forecasts sales for the next 14 days, then suggests **when to reorder and how much**.

It covers one store and three product families from Corporación Favorita, a supermarket
chain in Ecuador. Built with Python, DuckDB (SQL), LightGBM and Streamlit.

**Short on time?** Read the [one-page summary for a manager](reports/manager_summary.md).

![Dashboard showing the Dairy forecast, safety stock and reorder point](reports/figures/09_dashboard.jpg)

## Results

Total miss as a share of sales (WAPE), over eight 14-day forecasts from 26 April to
15 August 2017. Lower is better.

| Family | Baseline (same day last week) | Holt-Winters | LightGBM |
|---|---|---|---|
| Dairy | 11.9% | 9.5% | **8.1%** |
| Home and Kitchen I | 42.5% | 32.8% | **29.2%** |
| Home Appliances | 107.3% | **93.6%** | 100.7% |

- **Dairy and Home and Kitchen I:** LightGBM clearly beat the simple baseline.
- **Home Appliances: no model is reliable.** Always forecasting zero would score 100%. For
  14-day totals, the baseline beat both models. The family sells about two units a day and sold
  nothing in the last 13 days of data, so the dashboard tells the manager to check first.

## Limitations

- **Lead times, service level and days of cover are assumptions, and stock on hand is
  simulated.** The data contains none of them, so the order quantities show the method and are
  not ready to use. The dashboard lets a manager enter real values.
- **Sales are not demand.** If a shelf was empty, the data shows low sales, so forecasts may be
  too low.
- **Promotions are assumed to be planned 14 days ahead.** If they are not, that input must go.
- **No shelf life or late deliveries.** Nothing here protects Dairy from going out of date.
- **Families, not products.** The plan says "Dairy", not milk or cheese.
- **One store and 16 weeks of testing.** Other stores or seasons, such as Christmas, may differ.
- **The test period was not perfectly sealed.** The early data checks and SQL queries covered
  every date. Model settings were chosen without using it and were not changed afterwards.

## How it works

| Step | What happens | Where to look |
|---|---|---|
| 1. Clean | Unusual days are flagged, not deleted, and every decision is logged | [Log](reports/cleaning_log.md), [notebook](notebooks/01_data_checks.ipynb) |
| 2. SQL | Eight business questions, using joins, CTEs and window functions | [Queries](sql), [answers](reports/sql_results.md) |
| 3. Explore | Trend, weekly pattern, promotions and holidays | [Notebook](notebooks/02_exploration.ipynb) |
| 4. Baseline | Repeat the latest known sales for each weekday | [Notebook](notebooks/03_baseline.ipynb) |
| 5. Model | Holt-Winters and LightGBM, compared on earlier practice dates | [Notebook](notebooks/04_models.ipynb) |
| 6. Evaluate | Final test on eight later 14-day periods | [Notebook](notebooks/05_evaluation.ipynb) |
| 7. Reorder | Safety stock from the size of past forecast errors | [Notebook](notebooks/06_reordering.ipynb) |

### Preventing data leakage

A forecast may only use what was known on the day it was made.

- **Past sales:** every feature looks back at least 14 days, because "sales yesterday" is unknown
  for most of a 14-day forecast.
- **Known in advance:** weekdays, scheduled holidays and (by assumption) planned promotions.
- **Left out:** customer transactions and oil prices, because their future values are unknown.
  Oil also showed no useful link with Dairy sales.
- **Time order:** data is split by date, never at random.
- **Proof:** a test replaces all future sales with nonsense and checks that no forecast changes.

## Findings worth knowing

- **Dairy** sells 31% above its average on Saturdays and 40% on Sundays.
- **Home and Kitchen I** sells about 16% more on days with more promotions than usual. This is a
  link, not proof of cause.
- **An average can mislead.** Dairy rose 23% to 39% on the day before Mother's Day in 2013 to 2016, while
  New Year's Eve was usually no busier than normal.

## Run it yourself

Windows PowerShell, Python 3.14.

1. Download the data from
   [Kaggle](https://www.kaggle.com/competitions/store-sales-time-series-forecasting) and save the zip
   in `data/raw/` as `store-sales-time-series-forecasting.zip`.
2. Run these commands, in order, from the project folder:

```powershell
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m src.extract_data
.venv\Scripts\python.exe -m src.clean_data
.venv\Scripts\python.exe -m src.build_database
.venv\Scripts\python.exe -m src.run_queries
.venv\Scripts\python.exe -m src.evaluate
.venv\Scripts\python.exe -m src.plan
.venv\Scripts\python.exe -m src.export_powerbi
.venv\Scripts\python.exe -m pytest
```

3. Start the dashboard:

```powershell
.venv\Scripts\python.exe -m streamlit run app/dashboard.py
```

To try another store or family, edit [src/config.py](src/config.py) and rerun the commands. The written
findings here describe store 44 only.

For Power BI, load the files in `data/processed/powerbi`, then connect the tables to `dates` on
`date` and to `families` on `family`.

## Folders

| Folder | Contents |
|---|---|
| `src` | Reusable code |
| `notebooks` | Analysis, with charts and explanations |
| `sql` | Business queries |
| `tests` | Automated checks |
| `app` | Streamlit dashboard |
| `reports` | Manager summary, cleaning log, SQL answers and charts |
| `data` | Raw and processed data, not in Git |

## What I would do next

1. Get real stock counts, delivery times and shelf life, then rerun the reorder plan.
2. Find out why Home Appliances stopped selling.
3. Test more stores, and a full year that includes Christmas.

Data: Corporación Favorita, through Kaggle. It is not included here because it is not mine to share.
