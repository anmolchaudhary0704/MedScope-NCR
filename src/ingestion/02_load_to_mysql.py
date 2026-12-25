from urllib.parse import quote_plus
from pathlib import Path
import os
import pandas as pd
from sqlalchemy import create_engine, text

CLEAN_FILE = Path("data/processed/facilities_ncr_clean.csv")

# Update with your local MySQL credentials (or set MYSQL_PASSWORD in your environment)
DB_USER = os.getenv("MYSQL_USER", "root")
DB_PASSWORD = os.getenv("MYSQL_PASSWORD", "Anmol@2005")
DB_HOST = os.getenv("MYSQL_HOST", "localhost")
DB_PORT = os.getenv("MYSQL_PORT", "3306")
DB_NAME = os.getenv("MYSQL_DB", "medscope_ncr")


def main() -> None:
    if not CLEAN_FILE.exists():
        raise FileNotFoundError(f"Missing {CLEAN_FILE}. Run cleaning script first.")

    df = pd.read_csv(CLEAN_FILE)
    print(f"Loaded {len(df)} cleaned rows from {CLEAN_FILE}")

    # Align columns with sql/schema/01_create_tables.sql (fact_facilities)
    target_cols = [
        "facility_id",
        "name_clean",
        "facility_type",
        "amenity",
        "healthcare",
        "operator_type",
        "emergency",
        "beds",
        "region_name",
        "latitude",
        "longitude",
        "geom_source",
    ]
    for col in target_cols:
        if col not in df.columns:
            df[col] = None

    df_load = df[target_cols].copy()

    # Keep numeric beds clean; unverified stays NULL
    df_load["beds"] = pd.to_numeric(df_load["beds"], errors="coerce")

    encoded_password = quote_plus(DB_PASSWORD)
    engine = create_engine(
        f"mysql+pymysql://{DB_USER}:{encoded_password}@{DB_HOST}:{DB_PORT}/{DB_NAME}",
        future=True,
    )

    with engine.begin() as conn:
        # Clear existing rows so re-running the script is idempotent
        conn.execute(text("TRUNCATE TABLE fact_facilities;"))
        df_load.to_sql(
            name="fact_facilities",
            con=conn,
            if_exists="append",
            index=False,
            chunksize=500,
        )
        count = conn.execute(text("SELECT COUNT(*) FROM fact_facilities;")).scalar()

    print(f"\nSuccess! Loaded {count} rows into `{DB_NAME}.fact_facilities`.")


if __name__ == "__main__":
    main()