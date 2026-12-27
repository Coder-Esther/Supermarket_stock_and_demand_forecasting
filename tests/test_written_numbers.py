"""Check that numbers in the README and manager summary match the saved results.

It is easy to rerun the code and forget to update the text. These tests fail if
that happens. They are skipped until the README commands have been run.
"""

import pandas as pd
import pytest

from src import backtest, config, evaluate, plan

NEEDED = [evaluate.RESULTS_FILE, plan.PLAN_FILE, plan.SENSITIVITY_FILE]
pytestmark = pytest.mark.skipif(
    not all(path.exists() for path in NEEDED), reason="run the README commands first"
)
NAMES = {"DAIRY": "Dairy", "HOME AND KITCHEN I": "Home and Kitchen I",
         "HOME APPLIANCES": "Home Appliances"}


def read_rows(path):
    """Return every table row in a Markdown file as a list of plain cells."""
    lines = path.read_text(encoding="utf-8").replace("*", "").splitlines()
    return [[cell.strip() for cell in line.strip("|").split("|")]
            for line in lines if line.startswith("|")]


@pytest.fixture
def summary_rows():
    return read_rows(config.PROJECT_ROOT / "reports" / "manager_summary.md")


def test_readme_scores_match_the_results():
    wape = backtest.score(pd.read_csv(evaluate.RESULTS_FILE))["wape"]
    rows = read_rows(config.PROJECT_ROOT / "README.md")
    for family, name in NAMES.items():
        assert [name] + [f"{wape[family, model]:.1%}" for model in evaluate.MODELS] in rows


def test_summary_forecasts_match_the_plan(summary_rows):
    forecast = pd.read_csv(plan.PLAN_FILE).set_index("family")["forecast_14_days"]
    totals = evaluate.score_fortnight_totals(pd.read_csv(evaluate.RESULTS_FILE))["wape"]
    for family, name in NAMES.items():
        expected = [name, f"{forecast[family]:,} units", f"about {totals[family, 'LightGBM']:.0%}"]
        assert expected in [row[:3] for row in summary_rows]


def test_summary_reorder_points_match_the_plan(summary_rows):
    table = pd.read_csv(plan.PLAN_FILE).set_index("family")
    for family, name in NAMES.items():
        row = table.loc[family]
        expected = [name, f"{row['assumed_lead_time_days']:.0f} days", f"{row['reorder_point']:,.0f}"]
        assert expected in [cells[:3] for cells in summary_rows]
    text = (config.PROJECT_ROOT / "reports" / "manager_summary.md").read_text(encoding="utf-8")
    assert f"Order {table.loc['HOME AND KITCHEN I', 'order_today']:,.0f} today" in text


def test_slower_delivery_example_matches():
    rows = pd.read_csv(plan.SENSITIVITY_FILE).query(
        "family == 'DAIRY' and assumed_lead_time_days == 6 and assumed_service_level == 0.95")
    text = (config.PROJECT_ROOT / "reports" / "manager_summary.md").read_text(encoding="utf-8")
    assert f"reorder at {rows['reorder_point'].item():,}" in text
