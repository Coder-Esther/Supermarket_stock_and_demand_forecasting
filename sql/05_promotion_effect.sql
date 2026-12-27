-- Question: Do families sell more on days with more items on promotion?
-- Shows: CTEs, window function (MEDIAN over a group)
-- Each day is compared with a typical day in the SAME month and weekday, so a
-- busy December Saturday is not mistaken for a promotion effect.
-- This is an association. It does not prove that promotions caused the sales.

WITH typical AS (
    SELECT
        family,
        sales,
        onpromotion,
        MEDIAN(sales) OVER same_kind_of_day AS typical_sales,
        MEDIAN(onpromotion) OVER same_kind_of_day AS typical_promotion
    FROM daily_sales
    WHERE promo_recorded
      AND NOT is_closed
      AND NOT suspected_unavailable
    WINDOW same_kind_of_day AS (
        PARTITION BY family, DATE_TRUNC('month', date), ISODOW(date)
    )
),
labelled AS (
    SELECT
        family,
        sales / typical_sales AS sales_vs_typical,
        CASE
            WHEN onpromotion > typical_promotion THEN 'more than usual'
            WHEN onpromotion < typical_promotion THEN 'fewer than usual'
            ELSE 'usual'
        END AS items_on_promotion
    FROM typical
    WHERE typical_sales > 0
)
SELECT
    family,
    items_on_promotion,
    COUNT(*) AS days,
    ROUND(100 * MEDIAN(sales_vs_typical)) AS sales_index  -- 100 = typical day
FROM labelled
GROUP BY family, items_on_promotion
ORDER BY family, sales_index DESC;
