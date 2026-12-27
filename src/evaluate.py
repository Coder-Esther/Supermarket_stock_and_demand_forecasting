"""Score every model on the final test period, 26 April to 15 August 2017.

Run from the project folder:  python -m src.evaluate

The model settings were committed before this script was first run. They must
not be changed in response to these scores, or the test stops being fair.
"""

import pandas as pd

from src import backtest, baseline, config, models

MODELS = {
    "Baseline": baseline.forecast_same_day_last_week,
    "Holt-Winters": models.forecast_holt_winters,
    "LightGBM": models.forecast_lightgbm,
}
RESULTS_FILE = config.PROCESSED_DIR / "backtest_results.csv"


def add_improvement(scores):
    """Add the change in WAPE against the baseline, in percentage points."""
    scores = scores.copy()
    baseline_wape = scores["wape"].xs("Baseline", level="model")
    families = scores.index.get_level_values("family")
    scores["points_better"] = 100 * (baseline_wape.loc[families].to_numpy() - scores["wape"])
    return scores


def count_wins(results):
    """In how many periods did each model have a lower MAE than the baseline?

    MAE is used here because WAPE is undefined in a period with no sales. Within
    one period both give the same winner.
    """
    by_fold = backtest.score(results, by=("family", "fold", "model"))["mae"].unstack("model")
    wins = by_fold.lt(by_fold["Baseline"], axis=0).groupby("family", sort=False).sum()
    return wins.drop(columns="Baseline")


def score_fortnight_totals(results):
    """Score the 14-day TOTAL, which is what a manager orders against.

    Daily misses partly cancel out: too many on Monday, too few on Tuesday.
    """
    totals = results.groupby(["family", "model", "fold"], sort=False)[["actual", "forecast"]].sum()
    return backtest.score(totals.reset_index())


def main():
    data = backtest.load_model_data()
    results = backtest.run_backtest(data, MODELS, last_day=data["date"].max())
    if results["date"].min() != pd.Timestamp(config.BACKTEST_START):
        raise ValueError("The test period does not start on BACKTEST_START")

    results.to_csv(RESULTS_FILE, index=False)
    print(f"Saved {len(results):,} forecasts to {RESULTS_FILE.name}")
    print(add_improvement(backtest.score(results)).round(3).to_string())


if __name__ == "__main__":
    main()
