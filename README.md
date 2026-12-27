# Diesel-Radar

Where should a truck fleet refuel around Kehl (DE) / Strasbourg (FR)?
An end-to-end data pipeline on open fuel-price data – from raw XML to a savings simulation.

![CI](https://github.com/Mamine-ai/diesel-radar/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.12-blue)

## Key results (French stations, 2026, 30 km around Kehl)

| Question | Result |
|---|---|
| Market price (time-weighted) | 2.117 €/l |
| H1: Is there a cheap time of day (≥ 3 ct/l)? | **No** – spread only 0.75 ct/l |
| Cheapest station vs. median station | 8.40 ct/l |
| Strategy B (cheapest of top 5) vs. market, after detour cost | **6.24 ct/l net** (5.98 with a stricter rule) |
| Annual value for a 40-truck fleet (made-up) | **≈ 99,000 €** |
| Success criterion (≥ 3 ct/l net) | **met** |

> The lever is *where* to refuel, not *when*.
> The fleet is fictional and the station ranking is still in-sample – see Limitations.

## Business question
Can we lower fuel costs for a 40-truck fleet (1,584,000 l/year) by choosing specific refuel stations around Kehl and Strasbourg?
The economic lever is high: 1 ct/l saved = €15,840 per year. 
We test whether the saving from using cheaper stations outweighs the detour cost (break-even at ~3.1 ct/l).


## Data

- **France:** "Prix des carburants" yearly file from roulez-eco.fr / data.gouv.fr,
  licensed under Licence Ouverte 2.0 (Etalab). Source: Ministère de l'Économie.
- **Germany:** Tankerkönig live API (planned). Raw German data is never stored in this repo (terms of use).

## Architecture

```
raw XML ──► bronze (Parquet) ──► silver (DuckDB) ──► gold (DuckDB) ──► simulation
fr_history.py    fr_silver.py         fr_gold.py           sim_refuels.py
```

- **raw:** the French yearly XML file, unchanged, in `data/raw/fr/`.
- **bronze** (`fr_history.py`): the XML is parsed with lxml and saved as Parquet, one row per price report.
- **silver** (`fr_silver.py`): cleaning rules (diesel only, 30 km around Kehl, prices 1.00–3.50 €/l) → `silver_fr_prices`.
- **gold** (`fr_gold.py`): hourly price grid per station (ASOF JOIN, max price age 14 days), price profile and station ranking → `gold_fr_price_hourly`, `gold_fr_price_by_hour`, `gold_fr_station_rank`.
- **simulation** (`sim_refuels.py`): 10,000 refuel stops, strategy A vs. B → `sim_fr_refuels`.

## Data quality
- Silver keeps 17,759 of 86,339 bronze rows (diesel, coordinates, plausible price, distance).
- The ranking only uses stations with at least 50 price reports (7 stations excluded).
- Prices older than 14 days are no longer carried forward (12,184 station-hours removed). Without this rule the saving looked about 5 ct/l too high.

Details: [docs/data_quality.md](docs/data_quality.md)

## Method

We simulate 10,000 refuel stops at random hours (seed 42).
Strategy A refuels at a random station and works as a control group: it should save about 0 ct/l.
Strategy B refuels at the cheapest of the top 5 stations that has a price in that hour.
Savings are measured against the market price in the same hour and counted net, i.e. minus a flat 3.1 ct/l detour cost.

## How to run

```bash
uv sync

# 1. Download the 2026 yearly file (Prix des carburants) from roulez-eco.fr or data.gouv.fr and unzip it into data/raw/fr/

uv run python -m diesel_radar.ingest.fr_history
uv run python -m diesel_radar.transform.fr_silver
uv run python -m diesel_radar.transform.fr_gold
uv run python -m diesel_radar.simulate.sim_refuels
uv run streamlit run app/streamlit_app.py

```

## Tech stack (in use)

Python 3.12 · uv · DuckDB (SQL: CTEs, window functions, ASOF JOIN) · pandas · lxml · Parquet ·
ruff · pre-commit · GitHub Actions · GitHub Codespaces · Linux/WSL

## Limitations

- The fleet is fictional (40 trucks, 1,584,000 l per year, from the project charter).
- The top 5 stations are chosen and tested on the same data (in-sample bias). An out-of-sample test is the next step.
- The detour cost is a flat 3.1 ct/l for every station, not the real distance.
- Only French data so far. German prices are not included yet.
- The timestamps in the French file have no time zone.

## Next steps

Out-of-sample test · Streamlit app · tests with pytest · dbt · Docker · Prefect ·
own German time series · price forecast (LightGBM)

## Docs

- [Project charter](docs/project_charter.md)
- [Decision log](docs/decisions.md)
- [Data quality](docs/data_quality.md)

## Author

Mohammed Amine Laabidi · Logistics trainee with a finance background · Building data pipelines to solve real logistics problems.