from pathlib import Path
import pandas as pd

RAW_FILE = Path("data/raw/osm_facilities_ncr.csv")
PROCESSED_DIR = Path("data/processed")
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
OUT_FILE = PROCESSED_DIR / "facilities_ncr_clean.csv"


def main() -> None:
    if not RAW_FILE.exists():
        raise FileNotFoundError(f"Missing {RAW_FILE}. Run ingestion first.")

    df = pd.read_csv(RAW_FILE)
    print(f"=== RAW DATA AUDIT ({len(df)} rows) ===")
    print("\nColumns and missing %:")
    missing_pct = (df.isna().mean() * 100).round(1)
    for col, pct in missing_pct.items():
        print(f"  {col:<20} {pct:>5.1f}% missing")

    # 1. Inspect the weird 'college' row so we know what it is
    if "amenity" in df.columns:
        weird = df[df["amenity"] == "college"]
        if not weird.empty:
            print("\nInspecting amenity=='college' row(s):")
            cols = [c for c in ["name", "amenity", "healthcare", "latitude", "longitude"] if c in df.columns]
            print(weird[cols].to_string(index=False))

    # 2. Standardize facility_type from amenity, falling back to healthcare tag
    df["facility_type"] = df["amenity"].fillna(df.get("healthcare"))
    df["facility_type"] = df["facility_type"].astype(str).str.lower().str.strip()

    type_map = {
        "hospital": "hospital",
        "clinic": "clinic",
        "centre": "clinic",
        "doctors": "doctors",
        "doctor": "doctors",
        "college": "hospital",  # medical college hospital if tagged with healthcare=hospital
    }
    df["facility_type"] = df["facility_type"].map(type_map).fillna("other")

    # 3. Clean facility names (keep missing names explicit as 'Unnamed Facility')
    if "name" in df.columns:
        df["name_clean"] = df["name"].astype("string").str.strip()
        unnamed_count = df["name_clean"].isna().sum()
        print(f"\nUnnamed facilities: {unnamed_count} ({unnamed_count/len(df)*100:.1f}%)")
    else:
        df["name_clean"] = pd.NA

    # 4. Drop invalid coordinates if any
    before_coords = len(df)
    df = df.dropna(subset=["latitude", "longitude"]).copy()
    print(f"Dropped {before_coords - len(df)} rows with missing coordinates.")

    # 5. Deduplicate: same rounded lat/lon (~11m grid) + same lowercased name
    df["_lat_round"] = df["latitude"].round(4)
    df["_lon_round"] = df["longitude"].round(4)
    df["_name_key"] = df["name_clean"].fillna("unnamed").str.lower()

    before_dedup = len(df)
    # Prefer polygon centroid or named record when duplicates exist
    df = df.sort_values(by=["name_clean"], na_position="last")
    df = df.drop_duplicates(subset=["_lat_round", "_lon_round", "_name_key"], keep="first")
    df = df.drop(columns=["_lat_round", "_lon_round", "_name_key"])
    print(f"Removed {before_dedup - len(df)} spatial/name duplicates.")

    # 6. Assign clean primary key for MySQL
    df = df.reset_index(drop=True)
    df.insert(0, "facility_id", [f"NCR-{i:05d}" for i in range(1, len(df) + 1)])

    df.to_csv(OUT_FILE, index=False, encoding="utf-8")

    print(f"\n=== CLEAN DATA SUMMARY ===")
    print(f"Saved {len(df)} unique facilities to: {OUT_FILE}")
    print("\nBreakdown by standardized facility_type:")
    print(df["facility_type"].value_counts())


if __name__ == "__main__":
    main()