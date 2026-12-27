# SQL results

Created by `python -m src.run_queries`.

## How big is each store, and where does ours rank?

Query: [01_store_ranking.sql](../sql/01_store_ranking.sql)

| sales_rank | store_nbr | city | store_type | total_sales | pct_of_company |
|---|---|---|---|---|---|
| 1 | 44 | Quito | A | 62,087,553 | 5.8 |
| 2 | 45 | Quito | A | 54,498,010 | 5.1 |
| 3 | 47 | Quito | A | 50,948,310 | 4.7 |
| 4 | 3 | Quito | D | 50,481,910 | 4.7 |
| 5 | 49 | Quito | A | 43,420,096 | 4 |
| 6 | 46 | Quito | A | 41,896,062 | 3.9 |
| 7 | 48 | Quito | A | 35,933,130 | 3.3 |
| 8 | 51 | Guayaquil | A | 32,911,490 | 3.1 |
| 9 | 8 | Quito | D | 30,494,287 | 2.8 |
| 10 | 50 | Ambato | A | 28,653,021 | 2.7 |

## Which days of the week are busiest for each family?

Query: [02_weekday_pattern.sql](../sql/02_weekday_pattern.sql)

| family | weekday | avg_sales | index_vs_average | busiest_rank |
|---|---|---|---|---|
| DAIRY | Monday | 2,276.8 | 89 | 5 |
| DAIRY | Tuesday | 2,045 | 80 | 6 |
| DAIRY | Wednesday | 2,381.4 | 93 | 3 |
| DAIRY | Thursday | 1,860.1 | 73 | 7 |
| DAIRY | Friday | 2,369.5 | 93 | 4 |
| DAIRY | Saturday | 3,343.9 | 131 | 2 |
| DAIRY | Sunday | 3,558.6 | 140 | 1 |
| HOME AND KITCHEN I | Monday | 95.8 | 83 | 7 |
| HOME AND KITCHEN I | Tuesday | 102.6 | 89 | 6 |
| HOME AND KITCHEN I | Wednesday | 128.9 | 111 | 2 |
| HOME AND KITCHEN I | Thursday | 119.2 | 103 | 3 |
| HOME AND KITCHEN I | Friday | 116.8 | 101 | 4 |
| HOME AND KITCHEN I | Saturday | 130.3 | 113 | 1 |
| HOME AND KITCHEN I | Sunday | 116.1 | 100 | 5 |
| HOME APPLIANCES | Monday | 2.2 | 89 | 5 |
| HOME APPLIANCES | Tuesday | 2 | 81 | 6 |
| HOME APPLIANCES | Wednesday | 2.3 | 91 | 3 |
| HOME APPLIANCES | Thursday | 1.7 | 68 | 7 |
| HOME APPLIANCES | Friday | 2.2 | 90 | 4 |
| HOME APPLIANCES | Saturday | 3.2 | 127 | 2 |
| HOME APPLIANCES | Sunday | 3.8 | 153 | 1 |

## Is each family growing compared with the same month last year?

Query: [03_year_over_year.sql](../sql/03_year_over_year.sql)

| family | month | avg_daily_sales | same_month_last_year | pct_change | available_days | last_year_days |
|---|---|---|---|---|---|---|
| DAIRY | 2017-01 | 3,141.6 | 3,003 | 4.6 | 30 | 30 |
| DAIRY | 2017-02 | 2,927 | 2,749.1 | 6.5 | 28 | 29 |
| DAIRY | 2017-03 | 3,056.1 | 2,792.8 | 9.4 | 31 | 31 |
| DAIRY | 2017-04 | 2,879.1 | 2,886.5 | -0.3 | 30 | 30 |
| DAIRY | 2017-05 | 2,861 | 2,866.3 | -0.2 | 31 | 31 |
| DAIRY | 2017-06 | 2,833 | 2,655.9 | 6.7 | 30 | 30 |
| DAIRY | 2017-07 | 2,729.2 | 2,651.3 | 2.9 | 31 | 31 |
| HOME AND KITCHEN I | 2017-01 | 159.1 | 103.2 | 54.2 | 30 | 30 |
| HOME AND KITCHEN I | 2017-02 | 136.5 | 62.5 | 118.4 | 28 | 29 |
| HOME AND KITCHEN I | 2017-03 | 91.5 | 119.7 | -23.6 | 31 | 31 |
| HOME AND KITCHEN I | 2017-04 | 87.8 | 105.6 | -16.9 | 30 | 30 |
| HOME AND KITCHEN I | 2017-05 | 107.2 | 104.3 | 2.8 | 31 | 31 |
| HOME AND KITCHEN I | 2017-06 | 148 | 140.4 | 5.4 | 30 | 30 |
| HOME AND KITCHEN I | 2017-07 | 124 | 118.5 | 4.6 | 31 | 31 |
| HOME APPLIANCES | 2017-01 | 2.8 | 2.2 | 27.3 | 30 | 30 |
| HOME APPLIANCES | 2017-02 | 1.7 | 2.2 | -23.9 | 28 | 29 |
| HOME APPLIANCES | 2017-03 | 3.3 | 2.3 | 45.7 | 31 | 31 |
| HOME APPLIANCES | 2017-04 | 2.6 | 2.1 | 22.2 | 30 | 30 |
| HOME APPLIANCES | 2017-05 | 2.8 | 2.6 | 7.5 | 31 | 31 |
| HOME APPLIANCES | 2017-06 | 2.2 | 2.3 | -4.4 | 30 | 30 |
| HOME APPLIANCES | 2017-07 | 1.2 | 2.4 | -51.8 | 24 | 31 |

## Are sales rising or falling right now?

Query: [04_recent_trend.sql](../sql/04_recent_trend.sql)

| family | latest_date | avg_last_7_days | avg_previous_28_days | pct_change |
|---|---|---|---|---|
| DAIRY | 2017-08-15 | 2,323.7 | 2,564.1 | -9.4 |
| HOME AND KITCHEN I | 2017-08-15 | 128.1 | 119.1 | 7.6 |
| HOME APPLIANCES | 2017-08-15 | 0 | 0.7 | -100 |

## Do families sell more on days with more items on promotion?

Query: [05_promotion_effect.sql](../sql/05_promotion_effect.sql)

| family | items_on_promotion | days | sales_index |
|---|---|---|---|
| DAIRY | more than usual | 417 | 101 |
| DAIRY | usual | 422 | 100 |
| DAIRY | fewer than usual | 388 | 99 |
| HOME AND KITCHEN I | more than usual | 165 | 113 |
| HOME AND KITCHEN I | usual | 796 | 100 |
| HOME AND KITCHEN I | fewer than usual | 144 | 88 |
| HOME APPLIANCES | more than usual | 2 | 150 |
| HOME APPLIANCES | usual | 851 | 100 |

## Should we stock up for holidays?

Query: [06_holiday_effect.sql](../sql/06_holiday_effect.sql)

| family | day_type | days | sales_index |
|---|---|---|---|
| DAIRY | day near a holiday | 32 | 118 |
| DAIRY | day off | 50 | 117 |
| DAIRY | event (e.g. Mother's Day) | 25 | 92 |
| HOME AND KITCHEN I | day near a holiday | 23 | 145 |
| HOME AND KITCHEN I | day off | 36 | 112 |
| HOME AND KITCHEN I | event (e.g. Mother's Day) | 16 | 92 |
| HOME APPLIANCES | day near a holiday | 29 | 89 |
| HOME APPLIANCES | day off | 35 | 133 |
| HOME APPLIANCES | event (e.g. Mother's Day) | 9 | 38 |

## When did a product sell nothing for a week or more?

Query: [07_zero_sales_runs.sql](../sql/07_zero_sales_runs.sql)

| family | first_day | last_day | zero_days |
|---|---|---|---|
| HOME AND KITCHEN I | 2013-01-02 | 2013-12-31 | 363 |
| HOME AND KITCHEN I | 2014-02-01 | 2014-02-28 | 28 |
| HOME AND KITCHEN I | 2014-04-01 | 2014-06-30 | 91 |
| HOME AND KITCHEN I | 2014-08-01 | 2014-08-31 | 31 |
| HOME APPLIANCES | 2013-01-02 | 2013-02-23 | 53 |
| HOME APPLIANCES | 2013-10-22 | 2013-10-30 | 9 |
| HOME APPLIANCES | 2014-04-30 | 2014-05-10 | 11 |
| HOME APPLIANCES | 2014-06-20 | 2014-08-14 | 56 |
| HOME APPLIANCES | 2014-10-20 | 2014-12-11 | 53 |
| HOME APPLIANCES | 2015-05-21 | 2015-07-06 | 47 |
| HOME APPLIANCES | 2015-07-08 | 2015-08-10 | 34 |
| HOME APPLIANCES | 2015-08-25 | 2015-10-03 | 40 |
| HOME APPLIANCES | 2016-10-05 | 2016-10-22 | 18 |
| HOME APPLIANCES | 2016-10-24 | 2016-12-13 | 51 |
| HOME APPLIANCES | 2017-07-23 | 2017-07-29 | 7 |
| HOME APPLIANCES | 2017-08-03 | 2017-08-15 | 13 |

## Did sales change because of more shopping trips, or because of more units sold per trip?

Query: [08_shoppers_or_baskets.sql](../sql/08_shoppers_or_baskets.sql)

| family | year | avg_daily_transactions | units_per_1000_transactions | pct_change_in_units |
|---|---|---|---|---|
| DAIRY | 2013 | 3,969 | 408.61 |  |
| DAIRY | 2014 | 4,282 | 605.17 | 48.1 |
| DAIRY | 2015 | 4,292 | 608.12 | 0.5 |
| DAIRY | 2016 | 4,200 | 658.64 | 8.3 |
| DAIRY | 2017 | 4,373 | 659.64 | 0.2 |
| HOME AND KITCHEN I | 2014 | 4,205 | 17.22 |  |
| HOME AND KITCHEN I | 2015 | 4,292 | 23.31 | 35.4 |
| HOME AND KITCHEN I | 2016 | 4,200 | 25.51 | 9.4 |
| HOME AND KITCHEN I | 2017 | 4,373 | 27.7 | 8.6 |
| HOME APPLIANCES | 2013 | 3,983 | 0.72 |  |
| HOME APPLIANCES | 2014 | 4,281 | 0.6 | -17 |
| HOME APPLIANCES | 2015 | 4,317 | 0.65 | 9 |
| HOME APPLIANCES | 2016 | 4,200 | 0.53 | -18 |
| HOME APPLIANCES | 2017 | 4,379 | 0.54 | 2 |
