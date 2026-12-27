"""Run the real dashboard without a browser and check how it behaves.

These tests need the saved results, which are not in Git, so they are skipped
until the README commands have been run.
"""

import pytest
from streamlit.testing.v1 import AppTest

from src import config, evaluate, plan

NEEDED = [plan.FORECAST_FILE, plan.ERRORS_FILE, evaluate.RESULTS_FILE]
pytestmark = pytest.mark.skipif(
    not all(path.exists() for path in NEEDED), reason="run the README commands first"
)


@pytest.fixture
def app():
    return AppTest.from_file(str(config.PROJECT_ROOT / "app" / "dashboard.py"), default_timeout=30).run()


def get_metric(app, label):
    value = next(metric.value for metric in app.metric if metric.label == label)
    return int(value.replace(",", ""))


@pytest.mark.parametrize("family", config.FAMILIES)
def test_every_family_opens_without_an_error(app, family):
    app.selectbox[0].select(family).run()
    assert not app.exception


def test_slower_delivery_raises_the_reorder_point(app):
    before = get_metric(app, "Reorder point")
    app.slider(key="lead DAIRY").set_value(6).run()
    assert get_metric(app, "Reorder point") > before


def test_an_empty_shelf_means_order_today(app):
    app.number_input(key="stock DAIRY").set_value(0).run()
    assert get_metric(app, "Suggested order today") > 0
    assert "today" in app.warning[0].value


def test_plenty_of_stock_means_no_order(app):
    app.number_input(key="stock DAIRY").set_value(1_000_000).run()
    assert get_metric(app, "Suggested order today") == 0
    assert not app.warning


def test_unreliable_family_never_says_order_today(app):
    assert not app.error  # Dairy forecasts well
    app.selectbox[0].select("HOME APPLIANCES").run()
    assert len(app.error) == 2  # poor test score, and no recent sales
    assert app.warning[0].value.startswith("**Check before ordering.**")
