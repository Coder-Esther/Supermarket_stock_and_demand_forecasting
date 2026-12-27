# Supermarket stock and demand forecasting

Forecasting 14 days of sales for a supermarket, and turning the forecast into
reorder suggestions. **Work in progress: Stage 6 of 10 (models) is complete.**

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
[baseline notebook](notebooks/03_baseline.ipynb) scores it on practice dates only. The final
test period stays unused until every model is ready.

## Models

Holt-Winters and LightGBM are compared with the baseline on practice dates in the
[models notebook](notebooks/04_models.ipynb), which also explains how data leakage is
prevented. Final results will come from the unused test period.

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
