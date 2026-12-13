import time

import duckdb
import numpy as np
import pandas as pd

from diesel_radar.config import WAREHOUSE

N_STOPS = 10000
SEED = 42
DETOUR_COST_CT = 3.1
EUR_PER_CT_PER_YEAR = 15_840  # 1,584,000 l/year fleet -> 1 ct/l saved = 15,840 EUR/year
SUCCESS_THRESHOLD_CT = 3.0
start = time.perf_counter()
con = duckdb.connect(str(WAREHOUSE))


hours = con.sql("""
    SELECT DISTINCT hour_ts
    FROM gold_fr_price_hourly
    ORDER BY hour_ts
""").df()["hour_ts"]

print(f"Available hours: {len(hours)}")

rng = np.random.default_rng(SEED)
idx = rng.integers(0, len(hours), size=N_STOPS)


stops = pd.DataFrame(
    {
        "stop_id": range(1, N_STOPS + 1),
        "hour_ts": hours.iloc[idx].values,
        "u_a": rng.random(N_STOPS),
    }
)


result = con.sql("""
    WITH market AS (
        SELECT hour_ts, AVG(price) AS market_price
        FROM gold_fr_price_hourly
        GROUP BY hour_ts
    ),

    candidates_a AS (
        SELECT
            s.stop_id,
            h.price,
            s.u_a,
            ROW_NUMBER() OVER (PARTITION BY s.stop_id ORDER BY h.station_id) AS rn,
            COUNT(*)     OVER (PARTITION BY s.stop_id)                      AS n_stations
        FROM stops s
        JOIN gold_fr_price_hourly h ON s.hour_ts = h.hour_ts
    ),

    choice_a AS (
        SELECT stop_id, price AS price_a
        FROM candidates_a
        WHERE rn = FLOOR(u_a * n_stations) + 1
    ), 

    top5 AS ( 
         SELECT station_id
         FROM gold_fr_station_rank
         ORDER BY avg_dev_ct ASC
         LIMIT 5
    ),

    pick_b AS ( 
       SELECT 
       s.stop_id,
       MIN(price) AS price_b

       FROM stops s 
       JOIN gold_fr_price_hourly h ON s.hour_ts = h.hour_ts
       JOIN top5 t ON h.station_id = t.station_id
       GROUP BY s.stop_id
       
       
       
       )

    SELECT
        s.stop_id,
        s.hour_ts,
        m.market_price,
        a.price_a,
        b.price_b
    FROM stops s
    JOIN market   m ON s.hour_ts = m.hour_ts
    JOIN choice_a a ON s.stop_id = a.stop_id
    LEFT JOIN pick_b b ON s.stop_id = b.stop_id
    ORDER BY s.stop_id
""").df()
print(result.head())

con.sql("CREATE OR REPLACE TABLE sim_fr_refuels AS SELECT * FROM result")
con.close()


avg_market = result["market_price"].mean()
avg_a = result["price_a"].mean()
avg_b = result["price_b"].mean()

savings_a_ct = (avg_market - avg_a) * 100
savings_b_ct = (avg_market - avg_b) * 100
savings_b_net_ct = savings_b_ct - DETOUR_COST_CT

annual_value_eur = savings_b_net_ct * EUR_PER_CT_PER_YEAR
success = savings_b_net_ct >= SUCCESS_THRESHOLD_CT

print(f"Stops without price_b: {result['price_b'].isna().sum()}")
print(f"Number of stops: {len(result)}")
print(f"Avg market price: {avg_market:.3f} EUR/l")
print(f"Avg price A:      {avg_a:.3f} EUR/l")
print(f"Avg price B:      {avg_b:.3f} EUR/l")
print(f"Savings A (gross): {savings_a_ct:.2f} ct/l")
print(f"Savings B (gross): {savings_b_ct:.2f} ct/l")
print(f"Savings B (net):   {savings_b_net_ct:.2f} ct/l")
print(f"Annual value:      {annual_value_eur:,.0f} EUR")
print(f"Success (>= {SUCCESS_THRESHOLD_CT} ct/l net): {'yes' if success  else 'no'}")

if abs(savings_a_ct) < 0.5:
    print("Health check OK: strategy A saves ~0 ct/l")
else:
    print("WARNING: strategy A should save ~0 ct/l - check the sampling")

print(f"Runtime: {time.perf_counter() - start:.1f} s")
