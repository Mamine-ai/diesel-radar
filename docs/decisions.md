# Decision Log

## 001 – Project charter version 2 approved
- Date: 24.11.2026
- Status: accepted
- Context: Version 1 had typos, a conflict (main question vs. H4), hypotheses that could not be rejected, and a baseline based on only one day.
- Decision: The project charter is reworked as version 2 and approved.
- Options:
  - Keep version 1 and fix the errors later. Rejected: the errors would have made the analysis wrong.
- Result: The pipeline must also calculate the market price. This is the average diesel price of all stations within 30 km of Kehl, not weighted, in the same time period as the paid price. The fleet data is made-up, so the baseline of 0 ct/l is an assumption (the fleet pays the market average) until real refuel data exists.
- Who: client


## 002 – KPI is measured against the market average
- Date: 22.11.2026
- Status: accepted
- Context: The diesel price depends a lot on the oil price, and the fleet has no control over it. If we compare the paid price with a fixed old value (for example October 2026), a falling oil price could look like a success, and a rising oil price like a failure.
- Decision: Savings = market price minus paid price, in the same time period (in ct/l). Market price = average of all stations within 30 km of Kehl (not weighted). Paid price = average of the fleet (weighted by liters). Baseline 0 ct/l. Success from 3 ct/l below market.
- Options:
  - Absolute price vs. October 2026. Rejected: oil price changes would distort the result.
  - Compare with the month before. Rejected: the reference moves too, so the saving looks smaller over time.
  - Compare with the same month last year. Rejected: oil price and market can be very different one year later.
- Result: docs/project_charter.md is the main reference for all next steps.
- Who: client
