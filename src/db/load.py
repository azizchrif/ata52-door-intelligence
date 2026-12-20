"""Load cleaned ATA 52 door reports into PostgreSQL."""
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

from src.ingest.sdr import door_reports, load_all
from src.transform.clean_sdr import clean_aircraft

DB_URL = "postgresql+psycopg2://ata52:ata52@localhost:5432/ata52"
SCHEMA_FILE = Path("src/db/schema.sql")

# 1. Load and clean
df = load_all()
doors = clean_aircraft(door_reports(df))

# 2. Keep and rename the columns we need
table = pd.DataFrame({
    "control_number": doors["OperatorControlNumber"].astype(str),
    "difficulty_date": pd.to_datetime(doors["DifficultyDate"], errors="coerce").dt.date,
    "year": doors["year"],
    "jasc_code": doors["JASCCode"],
    "operator": doors["OperatorDesignator"],
    "aircraft_make": doors["AircraftMake"],
    "aircraft_model": doors["AircraftModel"],
    "make_clean": doors["make_clean"],
    "model_family": doors["model_family"],
    "discrepancy": doors["Discrepancy"],
})
print(f"Rows to load: {len(table):,}")
print(f"Rows with unreadable date: {table['difficulty_date'].isna().sum():,}")

# 3. Create the table, then insert
engine = create_engine(DB_URL)
with engine.begin() as conn:
    conn.execute(text(SCHEMA_FILE.read_text()))
    table.to_sql("door_reports", conn, if_exists="append", index=False, chunksize=5000)

# 4. Check
with engine.connect() as conn:
    n = conn.execute(text("SELECT COUNT(*) FROM door_reports")).scalar()
print(f"Rows in database: {n:,}")