-- Question: Is each family growing compared with the same month last year?
-- Shows: CTEs, window function (LAG)
-- Uses average sales per available day, so closed or missing days do not
-- look like falling demand.

WITH monthly AS (
    SELECT
        family,
        DATE_TRUNC('month', date) AS month,
        AVG(sales) FILTER (WHERE NOT is_closed AND NOT suspected_unavailable) AS avg_daily_sales,
        COUNT(*) FILTER (WHERE NOT is_closed AND NOT suspected_unavailable) AS available_days
    FROM daily_sales
    -- The data stops on 15 August 2017, so that half month is left out.
    WHERE date < (SELECT DATE_TRUNC('month', MAX(date)) FROM daily_sales)
    GROUP BY family, month
),
with_last_year AS (
    SELECT
        *,
        -- Every month has a row, so 12 rows back is the same month last year.
        LAG(avg_daily_sales, 12) OVER (PARTITION BY family ORDER BY month) AS last_year,
        LAG(available_days, 12) OVER (PARTITION BY family ORDER BY month) AS last_year_days
    FROM monthly
)
SELECT
    family,
    STRFTIME(month, '%Y-%m') AS month,
    ROUND(avg_daily_sales, 1) AS avg_daily_sales,
    ROUND(last_year, 1) AS same_month_last_year,
    ROUND(100 * (avg_daily_sales / last_year - 1), 1) AS pct_change,
    available_days,
    last_year_days
FROM with_last_year
WHERE month >= DATE '2017-01-01'
ORDER BY family, month;
