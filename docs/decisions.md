# Decision Log

## 001 – Project charter version 2 approved
- Date: 2026-11-24
- Status: accepted
- Context: Version 1 had typos, a conflict (main question vs. H4), hypotheses that could not be rejected, and a baseline based on only one day.
- Decision: The project charter is reworked as version 2 and approved.
- Options:
  - Keep version 1 and fix the errors later. Rejected: the errors would have made the analysis wrong.
- Result: The pipeline must also calculate the market price. This is the average diesel price of all stations within 30 km of Kehl, not weighted, in the same time period as the paid price. The fleet data is made-up, so the baseline of 0 ct/l is an assumption (the fleet pays the market average) until real refuel data exists.
- Who: proposed by Mohammed, decided by client


## 002 – KPI is measured against the market average
- Date: 2026-11-22
- Status: accepted
- Context: The diesel price depends a lot on the oil price, and the fleet has no control over it. If we compare the paid price with a fixed old value (for example October 2026), a falling oil price could look like a success, and a rising oil price like a failure.
- Decision: Savings = market price minus paid price, in the same time period (in ct/l). Market price = average of all stations within 30 km of Kehl (not weighted). Paid price = average of the fleet (weighted by liters). Baseline 0 ct/l. Success from 3 ct/l below market.
- Options:
  - Absolute price vs. October 2026. Rejected: oil price changes would distort the result.
  - Compare with the month before. Rejected: the reference moves too, so the saving looks smaller over time.
  - Compare with the same month last year. Rejected: oil price and market can be very different one year later.
- Result: docs/project_charter.md is the main reference for all next steps.
- Who: proposed by Mohammed, decided by client


## 003 – Paid price comes from a simulation

- Date: 2026-11-26
- Status: accepted
- Context: We have no real fuel card data, so we cannot see which price a fleet actually pays.
- Decision: We simulate 10,000 refuel stops with a fixed seed (42) :strategy A picks a random station, strategy B the cheapest of the top 5.
- Options: Real fuel card data (not public); assume the fleet always pays the market average (no control group to check the simulation).
- Result: Strategy A works as a health check (saves ~0 ct/l). The fleet (40 trucks, 1,584,000 l per year) is an assumption from `project_charter.md`.
- Who: client

## 004 – German price history blocked

- Date: 2026-12-13
- Status: accepted
- Context: Tankerkönig's terms do not allow us to redistribute German price data, and our request for history (27 Nov) got no answer by the deadline of 11 Dec.
- Decision: Use the French history from roulez-eco.fr (Licence Ouverte 2.0) and collect our own German time series via the live API (plan C2).
- Options: Wait longer (blocks the project); scrape other websites (licence risk); buy data (not allowed, free data only).
- Result: German price data never goes into the public repo. The French source must be credited because of its licence.
- Who: client

## 005 – FR yearly XML stored as Parquet in bronze

- Date: 2026-11-30
- Status: accepted
- Context: The French yearly file is one large XML file with all stations in France.
- Decision: We parse it with `lxml.iterparse` (streaming, element by element) and store the result as Parquet in bronze.
- Options: Load the whole XML into memory (too much RAM); save as CSV (no data types, bigger files).
- Result: 86,339 rows in bronze for the stations in département 67 (Bas-Rhin).
- Who: client

## 006 – Silver rules

- Date: 2026-12-03
- Status: accepted
- Context: Bronze contains all fuel types, stations without coordinates and implausible prices.
- Decision: Silver keeps only diesel, stations with coordinates, prices between 1.00 and 3.50 €/l, and stations within 30 km of Kehl.
- Options: A relative outlier rule based on the daily median (backlog); a larger radius (longer detours).
- Result: 17,759 rows from 87 stations. Every rule and its effect is listed in `data_quality.md`.
- Who: client

## 007 – Ranking only for stations with at least 50 reports

- Date: 2026-12-06
- Status: accepted
- Context: Stations with very few reports can look extremely cheap or expensive by chance.
- Decision: Only stations with at least 50 price reports enter `gold_fr_station_rank`.
- Options: No filter (cheapest vs. median 10.83 ct/l); a stricter limit.
- Result: 7 stations removed, 79 remain. Cheapest vs. median changes only slightly (10.28 instead of 10.83 ct/l).
- Who: proposed by Mohammed, decided by client

## 008 – Success criterion is measured net

- Date: 2026-12-07
- Status: accepted
- Context: Driving to a cheaper station costs extra fuel and time. At 500 l per stop the break-even is 3.1 ct/l.
- Decision: Success (≥ 3 ct/l) is measured on strategy B net, i.e. gross saving minus the 3.1 ct/l detour.
- Options: Gross saving (overstates the benefit); an individual detour per station (backlog).
- Result: The gross saving is only shown as information.
- Who: question by Mohammed, decided by client

## 009 – First end-to-end run moved

- Date: 2026-12-19
- Status: accepted
- Context: The first run planned for 13 Dec would have published wrong numbers because of stale prices.
- Decision: The first run moved to 20 Dec, with the stale-price rule. README and Streamlit page follow by 27 Dec.
- Options: Keep 13 Dec with wrong numbers; drop the Streamlit page completely.
- Result: Correct numbers first, the app later.
- Who: client

## 010 – Notes removed from Git history

- Date: 2026-12-14
- Status: accepted
- Context: Private notes (`docs/notizen.md`, `docs/befehl.md`) had been committed, and the repo will become public.
- Decision: On 6 Dec they were removed from all commits with `git filter-repo` and pushed with `--force`. New rule: history is only rewritten after agreement.
- Options: Delete them in a new commit only (they would stay visible in old commits).
- Result: All commit hashes changed. Notes now live in `notes/`, which is in `.gitignore`.
- Who: done by Mohammed, rule by client

## 011 – Stale-price rule: maximum price age

- Date: 2026-12-19
- Status: accepted
- Context: The ASOF JOIN carried old prices forward without limit. Station 67000026 kept 1.998 €/l for about 148 days.
- Decision: A price is valid for at most 14 days (`MAX_PRICE_AGE_DAYS`). X = 7 is run as a sensitivity check.
- Options: X = 3 (removes ~20 % of hours and cuts normal behaviour); X = 10 (also above p99); X = 7 (stricter, removes ~6 %).
- Result: 12,184 forward-filled station-hours removed. Strategy B saves 6.24 ct/l net (5.98 with X = 7), success in both cases.
- Who: proposed by Mohammed, decided by client
