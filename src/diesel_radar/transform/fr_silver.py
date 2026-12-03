import time

import duckdb
import pandas as pd

from diesel_radar.config import BRONZE, RADIUS_KM, WAREHOUSE
from diesel_radar.geo import dist_to_kehl_km

start = time.perf_counter()

# Bronze einlesen
df = pd.read_parquet(BRONZE / "fr_prices_67.parquet")
n0 = len(df)
print(f"Bronze Zeilen gesamt:        {n0}")

# Regel 1: Nur Diesel (Gazole)
df = df[df["fuel"] == "Gazole"]
n1 = len(df)
print(f"Nach Fuel=Gazole:            {n1}  (entfernt: {n0 - n1})")

# Regel 2: Koordinaten vorhanden
df = df.dropna(subset=["lat", "lon"])
n2 = len(df)
print(f"Nach Koordinaten vorhanden:  {n2}  (entfernt: {n1 - n2})")

# Regel 3: Preis-Plausibilität 1.00–3.50 €
df = df[(df["price"] >= 1.00) & (df["price"] <= 3.50)]
n3 = len(df)
print(f"Nach Preis-Plausibilität:    {n3}  (entfernt: {n2 - n3})")

# Distanz zu Kehl berechnen
df["dist_km"] = df.apply(lambda row: dist_to_kehl_km(row["lat"], row["lon"]), axis=1)

# Regel 4: Innerhalb 30km-Radius um Kehl
df = df[df["dist_km"] <= RADIUS_KM]
n4 = len(df)
print(f"Nach Radius {RADIUS_KM}km um Kehl:     {n4}  (entfernt: {n3 - n4})")

print(f"Stationen im Radius:         {df['station_id'].nunique()}")
print(f"Ø Diesel-Preis:              {df['price'].mean():.3f} €")


WAREHOUSE.parent.mkdir(parents=True, exist_ok=True)
con = duckdb.connect(str(WAREHOUSE))
con.sql("DROP TABLE IF EXISTS silver_fr_prices")
con.sql("CREATE TABLE silver_fr_prices AS SELECT * FROM df")
con.close()

print(f"Gespeichert: silver_fr_prices → {WAREHOUSE}")
print(f"Laufzeit: {time.perf_counter() - start:.1f} s")
