-- Question: When did a product sell nothing for a week or more?
-- Shows: CTEs, the "gaps and islands" pattern using ROW_NUMBER
--
-- How it works: number all open days, then number only the zero days. Within an
-- unbroken run both numbers rise together, so their difference stays the same.
-- That shared difference identifies the run.

WITH open_days AS (
    SELECT
        family,
        date,
        sales,
        ROW_NUMBER() OVER (PARTITION BY family ORDER BY date) AS day_number
    FROM daily_sales
    WHERE NOT is_closed
),
zero_days AS (
    SELECT
        family,
        date,
        day_number - ROW_NUMBER() OVER (PARTITION BY family ORDER BY date) AS run_id
    FROM open_days
    WHERE sales = 0
)
SELECT
    family,
    MIN(date) AS first_day,
    MAX(date) AS last_day,
    COUNT(*) AS zero_days
FROM zero_days
GROUP BY family, run_id
HAVING COUNT(*) >= 7
ORDER BY family, first_day;
