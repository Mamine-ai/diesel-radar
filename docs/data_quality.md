# Data Quality

Rules used in the bronze → silver step:

| Rule | Removed | Reason |
|------|---------|--------|
| fuel != 'Gazole' | 59,887 rows | Only diesel matters |
| Missing coordinates (lat or lon = NULL) | 0 rows | All stations have coordinates |
| Price < 1.00 or > 3.50 € | 0 rows | No outliers found |
| Outside 30 km radius around Kehl | 8,693 rows | Outside the study area |

## Other findings

- Only 148 of 233 stations sell diesel (Gazole)
- The lowest price of 1.200 € looks too low. The price check (1.00–3.50 €) does not catch it.


## Gold layer

- Hourly grid: 616,145 rows (station × hour). The last known price is carried forward with an ASOF JOIN.
- 1 station drops out of the hourly grid (only 1 report, so no valid price on a full hour)
- Rule: stations with < 50 reports (about 1 per week) are removed from the ranking,
  because their carried-forward price drifts away from the market → 7 stations removed, 79 left
- Example: 67170012 had only 8 reports in 1,009 hours and wrongly showed up as the cheapest station (−12.09 ct)
- Results:
  - KPI market price (time-weighted): 2.118 € (simple average: 2.105 €)
  - H1 (time-of-day gap ≥ 3 ct/l): REJECTED, gap is only 0.68 ct/l
  - Break-even (cheapest vs. median ≥ 3.1 ct/l): REACHED, 10.28 ct/l
  - Robust: without the filter 10.83 ct/l, same conclusion
