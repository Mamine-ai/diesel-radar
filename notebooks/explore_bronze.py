import duckdb

from diesel_radar.config import BRONZE

con = duckdb.connect()
path = BRONZE / "fr_prices_67.parquet"


con.sql(f"""

       SELECT fuel, COUNT(*) AS n_rows, COUNT(DISTINCT station_id) AS n_stations,
            MIN(price) AS min_price, MAX(price) AS max_price



       FROM '{path}'
       GROUP BY fuel
       ORDER BY n_rows DESC

        """).show()
