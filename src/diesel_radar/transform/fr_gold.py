import time

import duckdb

from diesel_radar.config import WAREHOUSE

start = time.perf_counter()

con = duckdb.connect(str(WAREHOUSE))

# a) Stundenraster + ASOF JOIN  -> gold_fr_price_hourly

con.sql("""
    CREATE OR  REPLACE TABLE gold_fr_price_hourly AS
    
    WITH 
    bounds AS ( 
           SELECt
               station_id,
               dist_km,
               date_trunc('hour', MIN(ts)) AS first_hour,
               date_trunc('hour', MAX(ts)) AS last_hour

           FROM silver_fr_prices
           GROUP BY station_id, dist_km
               ),



    hours AS (
         SELECT
             station_id, 
             dist_km,
             UNNEST(generate_series(first_hour, last_hour, INTERVAL '1 hour')) AS hour_ts
         FROM bounds
    
    
        )

    SELECT 
       h.station_id,
       h.dist_km,
       h.hour_ts,
       s.price
    FROM hours h
    ASOF JOIN silver_fr_prices s 
         ON h.station_id = s.station_id AND h.hour_ts >= s.ts               

    """)


# b) Preisprofil: 0-Preis je Wochentag * Stunde -> 168 Zeilen


con.sql(""" 
       CREATE OR REPLACE TABLE gold_fr_price_by_hour AS 
       SELECT
            DAYOFWEEK(hour_ts) AS weekday,
            HOUR(hour_ts) AS hour,
            AVG(price) AS avg_price
       FROM gold_fr_price_hourly
       GROUP BY weekday, hour
       ORDER BY weekday, hour
""")


# Ausgabe

n = con.sql("SELECT COUNT(*) FROM gold_fr_price_hourly").fetchall()[0][0]
kpi = con.sql("SELECT AVG(price) FROM gold_fr_price_hourly").fetchall()[0][0]


billig = con.sql(""" 
    SELECT weekday, hour, avg_price FROM gold_fr_price_by_hour
    ORDER by avg_price ASC LIMIT 1
""").fetchall()[0]

teuer = con.sql("""
    SELECt weekday, hour, avg_price FROM gold_fr_price_by_hour
    ORDER by avg_price DESC LIMIT 1 
""").fetchall()[0]

spanne_ct = (teuer[2] - billig[2]) * 100
wochentage = ["So", "Mo", "Di", "Mi", "Do", "Fr", "Sa"]


print(f"Zeilen gold_fr_price_hourly: {n}")
print(f"KPI - Marktpreis:     {kpi:.3f} € (naiv vorher: 2.105 €)")
print(f"Günstigste Stunde: {wochentage[billig[0]]} {billig[1]:02d}:00 - {billig[2]:.3f}€")
print(f"Teuerste Stunde:  {wochentage[teuer[0]]} {teuer[1]:02d}:00 - {teuer[2]:.3f} €")
print(f"Spanne: {spanne_ct:.3f} ct/l")
print("H1: BESTÄTIGT   ✓ (≥ 3 ct/l) " if spanne_ct >= 3.0 else "H1: WIDERLEGT   ✗ (< 3 ct/l)")

con.close()
print(f"Laufzeit: {time.perf_counter() - start:.1f} s")
