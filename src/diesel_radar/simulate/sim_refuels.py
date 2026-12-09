import time

import duckdb
import numpy as np
import pandas as pd

from diesel_radar.config import WAREHOUSE

N_STOPS = 10
SEED = 42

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
    )

    SELECT
        s.stop_id,
        s.hour_ts,
        m.market_price,
        a.price_a
    FROM stops s
    JOIN market   m ON s.hour_ts = m.hour_ts
    JOIN choice_a a ON s.stop_id = a.stop_id
    ORDER BY s.stop_id
""").df()
print(result.head())

con.close()
print(f"Runtime: {time.perf_counter() - start:.1f} s")
