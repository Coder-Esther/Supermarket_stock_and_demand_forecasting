"""Check that the settings make sense before other code relies on them."""

import pandas as pd

from src import config


def test_every_family_has_a_lead_time():
    # Without this, adding a family but forgetting its lead time would only
    # fail much later, in the reordering stage.
    assert set(config.FAMILIES) == set(config.ASSUMED_LEAD_TIME_DAYS)


def test_lead_times_are_positive():
    assert all(days > 0 for days in config.ASSUMED_LEAD_TIME_DAYS.values())


def test_service_level_is_a_probability():
    # 0.95 means a 95% service level, so 95 would be a mistake.
    assert 0 < config.ASSUMED_SERVICE_LEVEL < 1


def test_backtest_start_matches_the_number_of_folds():
    # Changing the horizon or folds without updating the date would let
    # exploration see part of the test period.
    last_day = pd.Timestamp("2017-08-15")  # the last day in train.csv
    test_days = config.HORIZON_DAYS * config.N_BACKTEST_FOLDS
    assert pd.Timestamp(config.BACKTEST_START) == last_day - pd.Timedelta(days=test_days - 1)
