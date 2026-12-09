import time

import duckdb
import pandas as pd

from diesel_radar.config import BRONZE, RADIUS_KM, WAREHOUSE
from diesel_radar.geo import dist_to_kehl_km

start = time.perf_counter()

# Read bronze
df = pd.read_parquet(BRONZE / "fr_prices_67.parquet")
n0 = len(df)
print(f"Bronze rows total:           {n0}")

# Rule 1: diesel only (Gazole)
df = df[df["fuel"] == "Gazole"]
n1 = len(df)
print(f"After fuel = Gazole:         {n1}  (removed: {n0 - n1})")

# Rule 2: coordinates must exist
df = df.dropna(subset=["lat", "lon"])
n2 = len(df)
print(f"After coordinates check:     {n2}  (removed: {n1 - n2})")

# Rule 3: price check 1.00–3.50 €
df = df[(df["price"] >= 1.00) & (df["price"] <= 3.50)]
n3 = len(df)
print(f"After price check:           {n3}  (removed: {n2 - n3})")

# Distance to Kehl
df["dist_km"] = df.apply(lambda row: dist_to_kehl_km(row["lat"], row["lon"]), axis=1)

# Rule 4: inside the 30 km radius around Kehl
df = df[df["dist_km"] <= RADIUS_KM]
n4 = len(df)
print(f"After {RADIUS_KM} km radius around Kehl: {n4}  (removed: {n3 - n4})")

print(f"Stations in radius:          {df['station_id'].nunique()}")
print(f"Avg diesel price:            {df['price'].mean():.3f} €")


WAREHOUSE.parent.mkdir(parents=True, exist_ok=True)
con = duckdb.connect(str(WAREHOUSE))
con.sql("DROP TABLE IF EXISTS silver_fr_prices")
con.sql("CREATE TABLE silver_fr_prices AS SELECT * FROM df")
con.close()

print(f"Saved: silver_fr_prices → {WAREHOUSE}")
print(f"Runtime: {time.perf_counter() - start:.1f} s")
