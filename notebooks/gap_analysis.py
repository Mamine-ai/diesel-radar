# %% setup

import duckdb

from diesel_radar.config import WAREHOUSE

wh = duckdb.connect(str(WAREHOUSE), read_only=True)

# %% Gap distribution between two reports (in days)


wh.sql("""


WITH gaps AS ( 

    SELECT
       station_id,
       date_diff('second', LAG(ts) OVER (PARTITION BY station_id ORDER BY ts),
                  ts) / 86400.0 AS gap_days 

        FROM silver_fr_prices
)


SELECT
   COUNT(gap_days)        AS n_gaps,
   PERCENTILE_DISC(0.5) WITHIN GROUP (ORDER BY gap_days)  AS p50,
   PERCENTILE_DISC(0.9) WITHIN GROUP (ORDER BY gap_days) AS p90, 
   PERCENTILE_DISC(0.99) WITHIN GROUP (ORDER BY gap_days)  AS p99,
   ROUND(MAX(gap_days), 2)           AS max_gap,
   COUNT(*) FILTER (WHERE gap_days > 7)  AS n_over_7,
   COUNT(*) FILTER (WHERE gap_days > 10) AS n_over_10

FROM gaps 

""").show()


# %% cost of candidate X: affected gaps, station and removed hours
wh.sql(""" 


WITH gaps AS ( 

    SELECT
       station_id,
       date_diff('second', LAG(ts) OVER (PARTITION BY station_id ORDER BY ts),
                  ts) / 86400.0 AS gap_days 

        FROM silver_fr_prices
), 

candidates AS ( 
SELECT UNNEST([3, 7, 10, 14])  AS x_days

)


SELECT 

   c.x_days,
   COUNT(*) FILTER (WHERE g.gap_days > c.x_days)  AS n_gaps_cut,
   COUNT(DISTINCT g.station_id) FILTER (WHERE g.gap_days > c.x_days) AS n_stations,
   ROUND(SUM(GREATEST(g.gap_days - c.x_days, 0 )) * 24)   AS hours_removed


FROM candidates c 
CROSS JOIN gaps g 
GROUP BY c.x_days
ORDER BY c.x_days

""").show()


# %% close
wh.close()
