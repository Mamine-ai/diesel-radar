import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RAW = DATA / "raw"
BRONZE = DATA / "bronze"
WAREHOUSE = ROOT / "warehouse.duckdb"


# Geographical parameters
KEHL_LAT = 48.57
KEHL_LON = 7.81
RADIUS_KM = 30

# Simulation parameters
DETOUR_COST_CT = 3.1
EUR_PER_CT_PER_YEAR = 15_840
SUCCESS_THRESHOLD_CT = 3.0


# Date range
START_DATE = "2025-01-01"

load_dotenv()


def get_secret(name: str) -> str:
    val = os.getenv(name)
    if not val:
        raise ValueError(f"Missing secret: {name}")
    return val
