-- Question: Are sales rising or falling right now?
-- Shows: CTEs, window functions with a moving frame (ROWS BETWEEN)
-- Compares the latest 7 days with the 28 days before them. Both are whole
-- weeks, so weekends do not distort the comparison.

WITH moving AS (
    SELECT
        family,
        date,
        AVG(sales) OVER (
            PARTITION BY family ORDER BY date
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ) AS avg_last_7_days,
        AVG(sales) OVER (
            PARTITION BY family ORDER BY date
            ROWS BETWEEN 34 PRECEDING AND 7 PRECEDING
        ) AS avg_previous_28_days
    FROM daily_sales
)
SELECT
    family,
    date AS latest_date,
    ROUND(avg_last_7_days, 1) AS avg_last_7_days,
    ROUND(avg_previous_28_days, 1) AS avg_previous_28_days,
    ROUND(100 * (avg_last_7_days / avg_previous_28_days - 1), 1) AS pct_change
FROM moving
WHERE date = (SELECT MAX(date) FROM daily_sales)
ORDER BY family;
