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

# %% Close connection
wh.close()


# %%
