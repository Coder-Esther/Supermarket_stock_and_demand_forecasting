-- Question: Should we stock up for holidays?
-- Shows: JOIN, CTEs, window function
-- Holidays are compared with ordinary days in the same month and weekday.

WITH labelled AS (
    SELECT
        s.family,
        s.date,
        s.sales,
        CASE
            WHEN c.is_day_off THEN 'day off'
            WHEN c.is_near_holiday THEN 'day near a holiday'
            WHEN c.is_event THEN 'event (e.g. Mother''s Day)'
            WHEN c.is_make_up_work_day OR c.is_earthquake_period THEN 'other'
            ELSE 'ordinary'
        END AS day_type
    FROM daily_sales AS s
    JOIN calendar AS c ON c.date = s.date
    WHERE NOT s.is_closed
      AND NOT s.suspected_unavailable
),
compared AS (
    SELECT
        *,
        -- FILTER keeps holidays out of the "ordinary" yardstick.
        AVG(sales) FILTER (WHERE day_type = 'ordinary') OVER (
            PARTITION BY family, DATE_TRUNC('month', date), ISODOW(date)
        ) AS ordinary_sales
    FROM labelled
)
SELECT
    family,
    day_type,
    COUNT(*) AS days,
    ROUND(100 * MEDIAN(sales / ordinary_sales)) AS sales_index  -- 100 = ordinary
FROM compared
WHERE day_type NOT IN ('ordinary', 'other')
  AND ordinary_sales > 0
GROUP BY family, day_type
ORDER BY family, day_type;
