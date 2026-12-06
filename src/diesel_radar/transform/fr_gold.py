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
           SELECT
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


# b) Preisprofil: Ø-Preis je Wochentag * Stunde -> 168 Zeilen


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

n = con.sql(" SELECT COUNT(*) FROM gold_fr_price_hourly").fetchall()[0][0]
kpi = con.sql(" SELECT AVG(price) FROM gold_fr_price_hourly").fetchall()[0][0]


billig = con.sql(""" 
    SELECT weekday, hour, avg_price FROM gold_fr_price_by_hour
    ORDER by avg_price ASC LIMIT 1
""").fetchall()[0]

teuer = con.sql("""
     SELECT weekday, hour, avg_price FROM gold_fr_price_by_hour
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


con.sql(""" 
CREATE OR REPLACE TABLE gold_fr_station_rank AS 
WITH 


meldungen AS (
    SELECT station_id, COUNT(*) AS n_meldungen
    FROM silver_fr_prices
    GROUP BY station_id

),
market AS (
    SELECT hour_ts, AVG(price) AS market_price
    FROM gold_fr_price_hourly
    GROUP BY hour_ts
),

deviations AS (
    SELECT 
        h.station_id,
        h.dist_km,
        (h.price -m.market_price) * 100 AS dev_ct
    FROM gold_fr_price_hourly h
    JOIN market m ON h.hour_ts = m.hour_ts
)

SELECT 
    d.station_id,
    d.dist_km,
    COUNT(*)         AS n_hours,
    mel.n_meldungen,
    AVG(dev_ct)      AS avg_dev_ct

    FROM deviations d
    JOIN meldungen mel ON d.station_id = mel.station_id
    WHERE mel.n_meldungen >= 50
    GROUP BY d.station_id, d.dist_km, mel.n_meldungen
    ORDER BY avg_dev_ct ASC
    
""")


n_rank = con.sql("SELECT COUNT(*) FROM gold_fr_station_rank WHERE n_meldungen >= 50").fetchall()[0][
    0
]
print(f"\nZeilen gold_fr_station_rank: {n_rank}")

print("\nTop 5 günstigste Stationen:")
con.sql(""" 
    SELECT station_id, ROUND(dist_km,1) AS km, ROUND(avg_dev_ct,2) AS ct, n_meldungen
    FROM gold_fr_station_rank 
    WHERE n_meldungen >= 50
    ORDER BY avg_dev_ct ASC LIMIT 5

""").show()


print("Top 5 teuerste Stationen: ")
con.sql(""" 
    SELECT station_id, ROUND(dist_km,1) AS km, ROUND(avg_dev_ct,2) AS ct, n_meldungen
    FROM gold_fr_station_rank 
    WHERE n_meldungen >= 50
    ORDER BY avg_dev_ct DESC LIMIT 5
""").show()


billigste_id, billigste_ct, billigste_n = con.sql("""

SELECT station_id, avg_dev_ct, n_meldungen
FROM gold_fr_station_rank
WHERE n_meldungen >= 50
ORDER BY avg_dev_ct ASC LIMIT 1""").fetchall()[0]


median_ct = con.sql(
    "SELECT MEDIAN(avg_dev_ct) FROM gold_fr_station_rank WHERE n_meldungen >= 50"
).fetchall()[0][0]

abstand = median_ct - billigste_ct
print(
    f"Günstigste Station: {billigste_id}   {billigste_ct:.2f} ct/l unter Market"
    f" {billigste_n} Meldungen"
)
print(f"Abstand günstigste -> Median: {abstand:.2f} ct/l")
print("Break-even erreicht ✓" if abstand >= 3.1 else "Break-even nicht erreicht ✗ (< 3.1 ct/l)")

con.close()
print(f"Laufzeit: {time.perf_counter() - start:.1f} s")
