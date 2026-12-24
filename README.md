# Supermarket stock and demand forecasting

Forecasting 14 days of sales for a supermarket, and turning the forecast into
reorder suggestions. **Work in progress: Stage 1 of 10 (setup) is complete.**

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
.venv\Scripts\python.exe -m pytest
```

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
