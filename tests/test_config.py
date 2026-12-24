"""Check that the settings make sense before other code relies on them."""

from src import config


def test_every_family_has_a_lead_time():
    # Without this, adding a family but forgetting its lead time would only
    # fail much later, in the reordering stage.
    assert set(config.FAMILIES) == set(config.ASSUMED_LEAD_TIME_DAYS)


def test_lead_times_are_positive():
    assert all(days > 0 for days in config.ASSUMED_LEAD_TIME_DAYS.values())
