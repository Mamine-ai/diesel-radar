# %% Setup


import duckdb
import numpy as np

con = duckdb.connect()  # in-memory, for the raw_prices tests
wh = duckdb.connect("/workspaces/diesel-radar/warehouse.duckdb", read_only=True)  # real warehouse

con.sql("""

CREATE TABLE IF NOT EXISTS raw_prices(

     station_id VARCHAR NOT NULL,
     fetched_at TIMESTAMP NOT NULL,
     status VARCHAR,
     e5 DECIMAL(5,3),
     e10 DECIMAL(5,3),
     diesel DECIMAL(5,3),

     PRIMARY KEY (station_id, fetched_at))
""")


con.sql("""
insert into raw_prices VALUES('stationb', '2026-11-21 19:30:50', 'open' , 1.25, 2.52, 1.65) """)


con.sql("""        SELECT * FROM raw_prices""").show()


con.sql("""
insert into raw_prices VALUES('stationb', '2026-11-21 20:20:25' , 'closed' , NULL, NULL, NULL)

""").show()

con.sql("""  SELECT * FROM raw_prices
""").show()

# %% New query

con.sql("""
 insert into raw_prices VALUES('station12', '2026-11-21 19:30:50', 'open' , 1.25, 2.52, 1.65)

""")

# %% Last query

wh.sql("""

    SELECT COUNT(DISTINCT hour_ts)
    FROM gold_fr_price_hourly

""").show()
# %% New query
wh.sql(""" 
    

     SELECT * FROM gold_fr_price_hourly
     LIMIT 5


""").show()


# %% Seed vs. no seed

with_seed = np.random.default_rng(42)
print("with seed: ", with_seed.integers(0, 100, size=10))

no_seed = np.random.default_rng()
print("no seed:   ", no_seed.integers(0, 100, size=10))


# %% Step 1
r = wh.sql("SELECT DISTINCT hour_ts FROM gold_fr_price_hourly ORDER BY hour_ts")
print(type(r))

# %% Step 2
d = r.df()
print(type(d))
print(d.head())

# %% Step 3
s = d["hour_ts"]
print(type(s))
print(s.head())

# %% which top-5 station has 1.998?
wh.sql("""

SELECT
h.station_id,
h.price
FROM gold_fr_price_hourly h 
WHERE h.hour_ts = '2026-05-23 20:00:00'
      AND h.station_id IN (
            SELECT station_id FROM gold_fr_station_rank
            ORDER BY avg_dev_ct LIMIT 5)              
      
ORDER BY h.price 
 """).show()


# %% REal reports of the suspicious statiom
wh.sql(""" SELECT station_id, ts, price
FROM silver_fr_prices
WHERE station_id = 67000026
AND ts BETWEEN '2026-05-01' AND '2026-09-30'
ORDER BY ts """).show()


# %% LArgest reporting gab per station
wh.sql("""
     WITH gaps AS ( 
        SELECT 
           station_id,
           ts,
           ts-LAG(ts) OVER (PARTITION BY station_id ORDER BY ts) AS gap
           FROM silver_fr_prices     
     )

     SELECT station_id,
            MAX(gap)  AS max_gap
     FROM gaps 
     GROUP BY station_id
     ORDER BY max_gap DESC
     LIMIT 20

""").show()

# %% Test
wh.sql("""
SELECT station_id,
MAX(ts) AS last_report
FROM silver_fr_prices
GROUP BY station_id
ORDER BY last_report
LIMIT 20

""").show()


# %% Are stale stations in the ranking?
wh.sql("""
    
    SELECT station_id, n_reports, avg_dev_ct
    FROM gold_fr_station_rank
    WHERE station_id IN ( 67270002, 67500012, 67120002, 67540006)

""").show()


# %% test
wh.sql(""" 
SELECT  MAX(hour_ts) AS last_hour_in_gold, 
price
FROM gold_fr_price_hourly
WHERE station_id = 67270002
ORDER BY hour_ts DESC
LIMIT 1
""").show()

# %% PARTITION test
con.sql("""
    WITH t AS (
        SELECT * FROM (VALUES
            ('A', TIME '08:00'),
            ('B', TIME '09:00'),
            ('A', TIME '10:00'),
            ('B', TIME '12:00'),
            ('A', TIME '11:00')
        ) AS v(station_id, ts)
    )
    SELECT
        station_id,
        ts,
        LAG(ts) OVER (ORDER BY ts)                         AS lag_ohne_partition,
        LAG(ts) OVER (PARTITION BY station_id ORDER BY ts) AS lag_mit_partition
    FROM t
    ORDER BY station_id, ts
""").show()


# %% price_b

wh.sql("""
    SELECT 
        AVG(market_price) as avg_market,
        AVG(price_b) as avg_price_b,
        AVG((market_price - price_b) * 100) as savings_ct,
        COUNT(*) as n_rows
    FROM sim_fr_refuels
    WHERE price_b IS NOT NULL
""").df()

# %%
wh.close()

# %%
