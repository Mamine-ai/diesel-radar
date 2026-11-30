import time

import pandas as pd
from lxml import etree

from diesel_radar.config import BRONZE, RAW  # Namen aus config.py übernehmen

start = time.perf_counter()

XML_FILE = RAW / "fr" / "PrixCarburants_annuel_2026.xml"

count = 0
zeilen = 0
rows = []


for _event, elem in etree.iterparse(str(XML_FILE), events=("end",), tag="pdv"):
    cp = elem.get("cp", "")
    if cp.startswith("67"):
        ville = elem.findtext("ville")
        lat_text = elem.get("latitude", "")
        lon_text = elem.get("longitude", "")

        lat = float(lat_text) / 100000 if lat_text else None
        lon = float(lon_text) / 100000 if lon_text else None
        for prix in elem.findall("prix"):
            if prix.get("nom") is None:
                continue
            preis = float(prix.get("valeur"))
            rows.append(
                {
                    "station_id": int(elem.get("id")),
                    "cp": cp,
                    "ville": ville,
                    "lat": lat,
                    "lon": lon,
                    "fuel": prix.get("nom"),
                    "ts": prix.get("maj"),
                    "price": preis,
                }
            )
            zeilen += 1
        count += 1

    elem.clear()  # gibt den Speicher der Station wieder frei


df = pd.DataFrame(rows)
df["ts"] = pd.to_datetime(df["ts"])
BRONZE.mkdir(parents=True, exist_ok=True)
out = BRONZE / "fr_prices_67.parquet"
df.to_parquet(out, index=False)

print("Stationen:", count, "Zeilen:", zeilen)
print("Gespeichert:", out)
print(f"Laufzeit: {time.perf_counter() - start:.1f}s")
