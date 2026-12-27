"""Work out when to reorder and how much. Every function is simple arithmetic.

Words used here
- Lead time: days between placing an order and being able to sell it.
- Safety stock: spare units, in case we sell more than forecast.
- Reorder point: when stock falls to this level, order now.
- Service level: how often we want stock to last until the delivery arrives.
- Days at risk: lead time plus one day (see below).

Why one extra day? We count stock once, at the end of each day. If we decide not
to order tonight, our next chance is tomorrow night. So tonight's stock must
last through tomorrow AND the lead time that follows.
"""

import math

import pandas as pd


def days_at_risk(lead_time):
    """Days that today's stock must last if we wait one more day to order."""
    return lead_time + 1


def errors_while_at_risk(results, lead_time):
    """How far past forecasts were out, over every window of days at risk.

    Positive means we sold MORE than forecast, which is what causes a stock-out.
    We add up whole windows because daily misses partly cancel out.
    """
    window = days_at_risk(lead_time)
    errors = []
    for _, period in results.sort_values("date").groupby("fold"):
        miss = (period["actual"] - period["forecast"]).rolling(window).sum()
        # Low sales from an empty shelf are not low demand, so skip any window
        # that contains a day when the product was probably unavailable.
        unavailable = period["suspected_unavailable"].astype(int).rolling(window).sum()
        errors.append(miss[unavailable == 0])
    return pd.concat(errors)


def safety_stock(errors, service_level):
    """Spare units that would have been enough in `service_level` of past windows.

    We read the answer straight from past errors instead of assuming they follow
    a bell curve, because sales often have a few very large days.
    """
    if not 0 < service_level < 1:
        raise ValueError("service_level must be between 0 and 1, for example 0.95")
    if len(errors) == 0:
        raise ValueError("There are no past errors to learn from")
    return max(0, math.ceil(errors.quantile(service_level)))


def reorder_point(forecast, lead_time, spare):
    """Expected sales over the days at risk, plus safety stock."""
    return math.ceil(forecast.iloc[: days_at_risk(lead_time)].sum()) + spare


def order_quantity(stock, forecast, lead_time, cover_days, spare):
    """Units to order today, or 0 if stock is still above the reorder point.

    The order must last through the wait AND the days it is meant to cover.
    """
    if lead_time + cover_days > len(forecast):
        raise ValueError("The forecast is too short for this lead time and cover")
    if stock > reorder_point(forecast, lead_time, spare):
        return 0
    target = math.ceil(forecast.iloc[: lead_time + cover_days].sum()) + spare
    return max(0, target - math.floor(stock))


def days_until_order(stock, forecast, lead_time, spare):
    """Days until stock is expected to reach the reorder point (0 = today).

    Returns None if that is not expected within the days we can check.
    """
    for day in range(len(forecast) - days_at_risk(lead_time) + 1):
        expected_stock = stock - forecast.iloc[:day].sum()
        if expected_stock <= reorder_point(forecast.iloc[day:], lead_time, spare):
            return day
    return None
