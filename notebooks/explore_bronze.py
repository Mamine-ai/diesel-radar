import duckdb

from diesel_radar.config import BRONZE

con = duckdb.connect()
pfad = BRONZE / "fr_prices_67.parquet"


con.sql(f"""

       SELECT fuel, COUNT(*) AS zeilen, COUNT(DISTINCT station_id) AS stationen,
            MIN(price) AS min_preis, MAX(price) AS max_preis
  


       FROM '{pfad}' 
       GROUP BY fuel
       ORDER BY zeilen DESC 

        """).show()
