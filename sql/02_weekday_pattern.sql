-- Question: Which days of the week are busiest for each family?
-- Shows: CTE, window function (PARTITION BY)
-- An index of 100 is that family's average day; 130 means 30% above it.

WITH weekday_average AS (
    SELECT
        family,
        ISODOW(date) AS day_number,  -- 1 = Monday, 7 = Sunday
        DAYNAME(date) AS weekday,
        AVG(sales) AS avg_sales
    FROM daily_sales
    WHERE NOT is_closed
      AND NOT suspected_unavailable
    GROUP BY family, day_number, weekday
)
SELECT
    family,
    weekday,
    ROUND(avg_sales, 1) AS avg_sales,
    ROUND(100 * avg_sales / AVG(avg_sales) OVER (PARTITION BY family)) AS index_vs_average,
    RANK() OVER (PARTITION BY family ORDER BY avg_sales DESC) AS busiest_rank
FROM weekday_average
ORDER BY family, day_number;
