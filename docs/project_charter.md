# Project Charter: Diesel Radar Upper Rhine
Date: 26.11.2026 · Version 2 · Contact: Mohammed Laabidi
Changes in V2: main question (detours), detour cost, hypotheses can now be rejected, baseline, FR data source


## Fleet (made-up example data)
- 40 trucks, 120,000 km per year each, 33 l/100 km
- Diesel per truck: 39,600 l/year. Whole fleet: 1,584,000 l/year
- Lever: 1 ct/l saved = 15,840 €/year

## Scenarios (savings per year, 15,840 € per ct/l)
- careful:    1 ct/l → 15,840 €
- target:     3 ct/l → 47,520 €
- optimistic: 5 ct/l → 79,200 €


## Main question
When and where should our trucks refuel around Kehl/Strasbourg to lower diesel costs? A detour is only OK if the saving is bigger than the detour cost.

## Decision we want to improve
A refuel rule for drivers and dispatch: at which stations (DE/FR) and at what time to refuel.


## KPI

- Main KPI: savings vs. market (ct/l) = market price − paid price
- Market price: average diesel price of all stations within 30 km of Kehl, same time period, not weighted
- Paid price: average diesel price paid by the fleet, weighted by liters
- Baseline: 0 ct/l (assumption: today the fleet pays the market average, made-up)
- Extra info: average price in October 2026 (about 210 ct/l, Tankerkönig history data, value from M2)
- Measured: automatically by the pipeline (DuckDB → dbt), updated daily


## Success / stop
- Success: saving ≥ 3 ct/l below market price, which is ≥ 47,520 €/year ("target" scenario)
- Stop: data coverage < 80 % or saving < detour cost
- Detour cost = 2 × detour km × 0.33 l × diesel price + detour time × driver hourly rate (35 €/h, made-up)
- Example Strasbourg: 5 km detour → 10 km × 0.33 l × 2.10 € = 6.93 € + 15 min × 35 €/h = 8.75 € → 15.68 € per stop
- Break-even: 15.68 € ÷ 500 l ≈ 3.1 ct/l (the detour pays off from this price gap)

## Scope
- In: area 30 km around Kehl + Bas-Rhin, diesel, 2025–2026
- Out: route planning, real-time alerts, other fuels

## Hypotheses (first draft)
- H1 (decides refuel time): There is a time of day when diesel is on average at least 3 ct/l cheaper than the daily average. Rejected if the biggest gap is < 3 ct/l.
- H2 (lower priority): On some weekdays diesel is on average at least 2 ct/l cheaper. Rejected if the gap between weekdays is < 2 ct/l.
- H3 (decides station choice): Independent stations are on average at least 2 ct/l cheaper than brand stations. Rejected if the gap is < 2 ct/l.
- H4 (decides country/station): Refueling in FR (Strasbourg) pays off even with the detour. Rejected if the average FR price gap is smaller than the break-even (≈ 3.1 ct/l).

## Assumptions and risks
- Drivers can choose the station: partly (only stations near the route). If not, the refuel rule cannot be used.
- Fuel card discount: unknown, assumed 0 ct/l (made-up). Risk: a discount only at some brands could cancel the saving.
- Data source DE: Tankerkönig (live API + history data)
- Data source FR: Prix des carburants (open data from the French government), license: Licence Ouverte 2.0
- Driver hourly rate: 35 €/h (made-up, assumption)
- Pump prices ≠ paid prices (discounts, invoicing)
- 500 l per refuel stop

## Dates
First end-to-end run: 13.12.2026 · Decision meeting: 24.01.2027 · End of pilot: 28.03.2027
