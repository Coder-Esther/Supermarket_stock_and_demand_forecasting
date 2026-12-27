-- Question: How big is each store, and where does ours rank?
-- Shows: JOIN, CTE, window functions (RANK and a total across all rows)

WITH store_totals AS (
    SELECT store_nbr, SUM(sales) AS total_sales
    FROM all_sales
    GROUP BY store_nbr
)
SELECT
    RANK() OVER (ORDER BY t.total_sales DESC) AS sales_rank,
    t.store_nbr,
    s.city,
    s.type AS store_type,
    ROUND(t.total_sales) AS total_sales,
    -- SUM(...) OVER () adds up every row without collapsing them into one.
    ROUND(100 * t.total_sales / SUM(t.total_sales) OVER (), 1) AS pct_of_company
FROM store_totals AS t
JOIN stores AS s ON s.store_nbr = t.store_nbr
ORDER BY sales_rank
LIMIT 10;
