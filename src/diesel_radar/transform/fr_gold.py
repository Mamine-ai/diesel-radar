import time

import duckdb

from diesel_radar.config import WAREHOUSE

start = time.perf_counter()

con = duckdb.connect(str(WAREHOUSE))

MAX_PRICE_AGE_DAYS = 14

# a) Hourly grid + ASOF JOIN -> gold_fr_price_hourly

con.sql("""
    CREATE OR  REPLACE TEMP TABLE hourly_all AS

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
       s.price,
       s.ts AS report_ts
    FROM hours h
    ASOF JOIN silver_fr_prices s
         ON h.station_id = s.station_id AND h.hour_ts >= s.ts
         

    """)

n_removed = con.sql(f""" 
    SELECT COUNT(*) 
    FROM hourly_all
    WHERE hour_ts - report_ts > INTERVAL ({MAX_PRICE_AGE_DAYS}) DAY 


""").fetchall()[0][0]


print(f"Stale station-hours removed(> {MAX_PRICE_AGE_DAYS} days): {n_removed}")


con.sql(f"""  
CREATE OR REPLACE TABLE gold_fr_price_hourly AS 
SELECT * 
FROM hourly_all
WHERE hour_ts - report_ts <= INTERVAL ({MAX_PRICE_AGE_DAYS}) DAY




""")

# b) Price profile: avg price per weekday * hour -> 168 rows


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


# Output

n = con.sql(" SELECT COUNT(*) FROM gold_fr_price_hourly").fetchall()[0][0]
kpi = con.sql(" SELECT AVG(price) FROM gold_fr_price_hourly").fetchall()[0][0]


cheapest = con.sql("""
    SELECT weekday, hour, avg_price FROM gold_fr_price_by_hour
    ORDER by avg_price ASC LIMIT 1
""").fetchall()[0]

priciest = con.sql("""
     SELECT weekday, hour, avg_price FROM gold_fr_price_by_hour
    ORDER by avg_price DESC LIMIT 1
""").fetchall()[0]

spread_ct = (priciest[2] - cheapest[2]) * 100
weekdays = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]


print(f"Rows gold_fr_price_hourly: {n}")
print(f"KPI market price:  {kpi:.3f} € (simple avg before: 2.105 €)")
print(f"Cheapest hour:     {weekdays[cheapest[0]]} {cheapest[1]:02d}:00 - {cheapest[2]:.3f} €")
print(f"Most expensive hour: {weekdays[priciest[0]]} {priciest[1]:02d}:00 - {priciest[2]:.3f} €")
print(f"Spread: {spread_ct:.3f} ct/l")
print("H1: CONFIRMED   ✓ (≥ 3 ct/l)" if spread_ct >= 3.0 else "H1: REJECTED   ✗ (< 3 ct/l)")


con.sql("""
CREATE OR REPLACE TABLE gold_fr_station_rank AS
WITH


reports AS (
    SELECT station_id, COUNT(*) AS n_reports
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
    r.n_reports,
    AVG(dev_ct)      AS avg_dev_ct

    FROM deviations d
    JOIN reports r ON d.station_id = r.station_id
    WHERE r.n_reports >= 50
    GROUP BY d.station_id, d.dist_km, r.n_reports
    ORDER BY avg_dev_ct ASC

""")


n_rank = con.sql("SELECT COUNT(*) FROM gold_fr_station_rank WHERE n_reports >= 50").fetchall()[0][0]
print(f"\nRows gold_fr_station_rank: {n_rank}")

print("\nTop 5 cheapest stations:")
con.sql("""
    SELECT station_id, ROUND(dist_km,1) AS km, ROUND(avg_dev_ct,2) AS ct, n_reports
    FROM gold_fr_station_rank
    WHERE n_reports >= 50
    ORDER BY avg_dev_ct ASC LIMIT 5

""").show()


print("Top 5 most expensive stations:")
con.sql("""
    SELECT station_id, ROUND(dist_km,1) AS km, ROUND(avg_dev_ct,2) AS ct, n_reports
    FROM gold_fr_station_rank
    WHERE n_reports >= 50
    ORDER BY avg_dev_ct DESC LIMIT 5
""").show()


cheapest_id, cheapest_ct, cheapest_n = con.sql("""

SELECT station_id, avg_dev_ct, n_reports
FROM gold_fr_station_rank
WHERE n_reports >= 50
ORDER BY avg_dev_ct ASC LIMIT 1""").fetchall()[0]


median_ct = con.sql(
    "SELECT MEDIAN(avg_dev_ct) FROM gold_fr_station_rank WHERE n_reports >= 50"
).fetchall()[0][0]

gap = median_ct - cheapest_ct
print(f"Cheapest station: {cheapest_id}   {cheapest_ct:.2f} ct/l vs. market, {cheapest_n} reports")
print(f"Gap cheapest -> median: {gap:.2f} ct/l")
print("Break-even reached ✓" if gap >= 3.1 else "Break-even not reached ✗ (< 3.1 ct/l)")

con.close()
print(f"Runtime: {time.perf_counter() - start:.1f} s")
