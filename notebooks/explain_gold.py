import duckdb

from diesel_radar.config import WAREHOUSE

con = duckdb.connect(str(WAREHOUSE))


plan = con.sql(""" 
     EXPLAIN ANALYZE
     SELECT 
        DAYOFWEEK(hour_ts) AS weekday,
        HOUR(hour_ts) AS hour,
        AVG(price) AS avg_price
        FROM gold_fr_price_hourly
        GROUP BY weekday, hour 

""").fetchall()[0][1]

print(plan)

print(
    con.sql("""
    SELECT
        r.station_id,
        ROUND(r.avg_dev_ct, 2) AS ct,
        r.n_hours,
        COUNT(s.ts)            AS n_meldungen
    FROM gold_fr_station_rank r
    JOIN silver_fr_prices s ON r.station_id = s.station_id
    GROUP BY r.station_id, r.avg_dev_ct, r.n_hours
    ORDER BY r.avg_dev_ct
""")
)
