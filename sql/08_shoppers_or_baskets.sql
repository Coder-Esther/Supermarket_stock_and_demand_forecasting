-- Question: Did sales change because of more shopping trips, or because of more
--           units sold per trip?
-- Shows: JOIN across tables, CTE, window function (LAG)
-- Only 1 January to 15 August is used, so that every year is comparable.

WITH yearly AS (
    SELECT
        s.family,
        YEAR(s.date) AS year,
        AVG(t.transactions) AS avg_daily_transactions,
        1000 * SUM(s.sales) / SUM(t.transactions) AS units_per_1000_transactions
    FROM daily_sales AS s
    -- An inner join drops days with no transaction count.
    JOIN transactions AS t
      ON t.date = s.date
     AND t.store_nbr = s.store_nbr
    WHERE NOT s.is_closed
      AND NOT s.suspected_unavailable
      AND STRFTIME(s.date, '%m-%d') <= '08-15'
    GROUP BY s.family, year
)
SELECT
    family,
    year,
    ROUND(avg_daily_transactions) AS avg_daily_transactions,
    ROUND(units_per_1000_transactions, 2) AS units_per_1000_transactions,
    ROUND(100 * (units_per_1000_transactions
        / LAG(units_per_1000_transactions) OVER (PARTITION BY family ORDER BY year) - 1), 1)
        AS pct_change_in_units
FROM yearly
ORDER BY family, year;
