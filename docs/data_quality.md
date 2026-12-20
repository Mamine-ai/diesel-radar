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


## Stale prices

### Problem

The hourly grid in `gold_fr_price_hourly` uses an ASOF JOIN, which carries the last reported price forward until the next report arrives.
If a station stops reporting, its last price stays frozen for weeks or even months.
Example: station `67000026` sent no report between 18 April and 15 September 2026, a gap of about 148 days.
During this gap the ASOF JOIN kept its price at 1.998 €/l, while the regional market price rose to about 2.36 €/l.
Because this station is in the top 5, strategy B looked cheaper than it really was:

| Stop | hour_ts          | Market price | Price B (before) | Price B (after, X = 14) |
|------|------------------|--------------|------------------|-------------------------|
| 2    | 2026-09-13 08:00 | 2.361        | 1.998            | 2.250                   |
| 3    | 2026-08-04 22:00 | 2.305        | 1.998            | 2.250                   |
| 4    | 2026-05-25 19:00 | 2.124        | 1.998            | 2.090                   |

### Gap distribution

We measured the time between two consecutive reports of the same station with `LAG(ts) OVER (PARTITION BY station_id ORDER BY ts)`.
Across all stations there are 17,672 gaps.

| p50    | p90    | p99         | max      |
|--------|--------|-------------|----------|
| 1.00 d | 3.02 d | 9.22 d      | 148.46 d |

A typical station reports about once a day, and 99 % of all gaps are shorter than ten days.
The maximum is far away from p99, so the very long gaps are outliers, not normal behaviour.

### Rule

A reported price is valid for at most 14 days (`MAX_PRICE_AGE_DAYS` in `fr_gold.py`).
An hour is kept only if `hour_ts - report_ts <= INTERVAL 14 DAY`; all older hours are removed.
This removes 12,184 forward-filled station-hours (about 2.0 % of 616,145); real price reports are not touched.
We compared X = 3, 7, 10 and 14 days and chose 14 because it lies above p99 (9.22 days) and removes the fewest forward-filled hours.
The trade-off is that a price can be up to two weeks old, so we also ran X = 7 as a sensitivity check.

### Effect

|                            | Before  | X = 14 (chosen) | X = 7 (sensitivity) |
|----------------------------|---------|-----------------|---------------------|
| Removed station-hours      | –       | 12,184          |37,893          |
| KPI market price (€/l)     | 2.118   | 2.117           | 2.117               |
| Top 5 stations             | 67000026, 67170008, 67640005, 67310004, 67200012 | same | same |
| Cheapest vs. median (ct/l) | 10.28   | 8.40            | 8.04                |
| Strategy B net (ct/l)      | 11.11   | 6.24            | 5.98               |
| Annual value (€)           | 176,041 | 98,889          | 94,658          |
| Success (≥ 3 ct/l net)     | yes     | yes             | yes                 |

The stale prices inflated the net saving of strategy B by about 5 ct/l.
Both rules give the same top 5 and the same conclusion, so the result is robust.