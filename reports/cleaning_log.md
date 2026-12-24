# Data cleaning log

Store 44: DAIRY, HOME AND KITCHEN I, HOME APPLIANCES.

Created by `python -m src.clean_data`. Do not edit by hand.

| Check | What we found | What we did | Why |
|---|---|---|---|
| Duplicates, blanks and negative sales | None in the whole sales file | No change. The code stops with an error if any appear | New data could be worse, so the check should run every time |
| Missing dates | 4 dates absent (all 25 December) | Add the rows with zero sales and mark `is_closed` | Lag features need every calendar day to exist |
| Store closures | 9 days with no sales in any family, including the added dates | Keep and mark `is_closed` | A closed store does not mean customers wanted nothing |
| Long runs of zero sales | Days in runs of 7+ zeros. DAIRY: 0, HOME AND KITCHEN I: 513, HOME APPLIANCES: 392 | Keep the zeros and mark `suspected_unavailable` | Probably not on sale or out of stock. This is our inference, because the data has no stock levels to confirm it |
| Short runs of zero sales | Remaining zeros on open days. DAIRY: 0, HOME AND KITCHEN I: 0, HOME APPLIANCES: 170 | Keep as real zeros | Slow-moving products genuinely sell nothing on some days |
| Outliers | Days over 5x the recent median. DAIRY: 0, HOME AND KITCHEN I: 11, HOME APPLIANCES: 2 | Keep the values and mark `is_outlier` | They may be real bulk purchases or promotions, and we cannot prove they are errors |
| Early promotions | No store has a promotion before 01 April 2014 | Mark earlier days `promo_recorded = False` | Treating 'not recorded' as 'no promotion' would mislead a model |
| Moved holidays | 12 holidays in the file were moved | Ignore the original date and use the new one | The original date was a normal working day |
| Holidays that do not apply | 148 dates kept for store 44 | Keep national holidays plus those for the store's own city and state | A holiday in another city should not affect this store |
| Several holidays on one date | 4 dates kept for this store have more than one entry | Combine into one row per date | Joining to several rows would double-count sales |
| Earthquake, April 2016 | 31 dates are listed as events | Put in a separate column, `is_earthquake_period` | It could not have been known in advance, so it cannot be a forecast input |
| Oil prices | 529 of 1704 days have no price, and 1 cannot be filled | Carry the last known price forward | Filling backwards would use future information |
| Transactions | 2 open days have no count: 03 Jan 2016, 04 Jan 2016 | Leave missing | Used only for exploration, so there is no need to invent values |
