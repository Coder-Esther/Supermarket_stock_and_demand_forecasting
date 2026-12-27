# Supermarket stock and demand forecasting

Forecasting 14 days of sales for a supermarket, and turning the forecast into
reorder suggestions. **Work in progress: Stage 9 of 10 (dashboard) is complete.**

Data: [Kaggle Store Sales - Time Series Forecasting](https://www.kaggle.com/competitions/store-sales-time-series-forecasting)
(Corporación Favorita, Ecuador). It contains sales, but no stock levels or lead
times. Any such values in this project are labelled assumptions.

## Setup (Windows PowerShell, Python 3.14)

1. Download the data from Kaggle and save the zip in `data/raw/` as
   `store-sales-time-series-forecasting.zip`.
2. Run these commands from the project folder:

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

## Data checks

Unusual days are flagged, not deleted. See the
[cleaning log](reports/cleaning_log.md) for every decision and the
[data checks notebook](notebooks/01_data_checks.ipynb) for the evidence.

## SQL

Eight business questions are answered with DuckDB. Read the [queries](sql) or the
[results](reports/sql_results.md).

## Exploration

The [exploration notebook](notebooks/02_exploration.ipynb) covers trend, weekly pattern,
promotions and holidays, and what each means for the manager. It uses only dates before
the test period.

## Baseline

The baseline repeats the latest known sales for each weekday. The
[baseline notebook](notebooks/03_baseline.ipynb) scores it on practice dates (4 January to 25
April 2017), before the final test period.

## Models

Holt-Winters and LightGBM are compared with the baseline on practice dates in the
[models notebook](notebooks/04_models.ipynb), which also explains how data leakage is
prevented.

## Results

Total miss as a share of sales (WAPE), over eight 14-day forecasts from 26 April to
15 August 2017. Lower is better.

| Family | Baseline | Holt-Winters | LightGBM |
|---|---|---|---|
| Dairy | 11.9% | 9.5% | **8.1%** |
| Home and Kitchen I | 42.5% | 32.8% | **29.2%** |
| Home Appliances | 107.3% | **93.6%** | 100.7% |

Home Appliances is not reliable with any model: always forecasting zero would score
100%. It also appears to have been unavailable for part of the test. Details are in the
[evaluation notebook](notebooks/05_evaluation.ipynb).

## Reordering

Safety stock comes from the size of past forecast errors. **Lead times, service level and
cover days are assumptions, and stock on hand is simulated**, because the data contains none
of them. They are set in [src/config.py](src/config.py).

The [reordering notebook](notebooks/06_reordering.ipynb) shows the plan, tests the safety
stock on later dates, and shows how the results change when the assumptions change.

## Dashboard

![Dashboard showing the Dairy forecast, safety stock and reorder point](reports/figures/09_dashboard.jpg)

The manager can enter their own stock, delivery time and service level, and the reorder
point updates at once. After the setup commands, start it with:

```powershell
.venv\Scripts\python.exe -m streamlit run app/dashboard.py
```

`src.export_powerbi` also saves clean CSV files for Power BI in `data/processed/powerbi`.
Connect the tables to `dates` on `date` and to `families` on `family`.

## Folders

| Folder | Contents |
|---|---|
| `data/raw` | Original Kaggle files, never edited and not in Git |
| `data/processed` | Cleaned data and database, rebuilt by the code |
| `src` | Reusable code |
| `notebooks` | Exploration |
| `sql` | Business queries |
| `tests` | Automated checks |
| `app` | Streamlit dashboard |
| `reports` | Charts and the manager summary |
