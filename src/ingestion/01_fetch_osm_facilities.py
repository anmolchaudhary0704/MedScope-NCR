from pathlib import Path
import geopandas as gpd
import pandas as pd

RAW_DIR = Path("data/raw/india_health_facilities")
OUT_FILE = Path("data/raw/osm_facilities_ncr.csv")

# Core Delhi NCR bounding box (west, south, east, north)
WEST, SOUTH, EAST, NORTH = 76.84, 28.25, 77.65, 28.88


def main() -> None:
    shp_files = sorted(RAW_DIR.rglob("*.shp"))
    print("Found shapefiles:")
    for f in shp_files:
        print(f"  - {f.name}")

    # Load points and polygons shapefiles (skip lines)
    frames = []
    for shp_path in shp_files:
        if "line" in shp_path.name.lower():
            continue

        print(f"\nReading: {shp_path.name}...")
        gdf = gpd.read_file(shp_path, bbox=(WEST, SOUTH, EAST, NORTH))
        print(f"  -> {len(gdf)} rows inside Delhi NCR bbox")

        if gdf.empty:
            continue

        # Convert polygons/multipolygons to centroid points; keep points as-is
        gdf_utm = gdf.to_crs(epsg=32643)
        centroids = gdf_utm.geometry.centroid.to_crs(epsg=4326)
        gdf = gdf.copy()
        gdf["longitude"] = centroids.x
        gdf["latitude"] = centroids.y
        gdf["geom_source"] = shp_path.stem

        frames.append(pd.DataFrame(gdf.drop(columns=["geometry"])))

    if not frames:
        raise RuntimeError("No point/polygon rows found in Delhi NCR bounding box.")

    df = pd.concat(frames, ignore_index=True)

    # Keep hospitals, clinics, and doctors (exclude pharmacies & dentists)
    if "amenity" in df.columns:
        mask = df["amenity"].isin(["hospital", "clinic", "doctors"])
        if "healthcare" in df.columns:
            mask = mask | df["healthcare"].isin(["hospital", "clinic", "centre"])
        df = df[mask].copy()

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_FILE, index=False, encoding="utf-8")

    print(f"\n--- Ingestion Summary ---")
    print(f"Saved {len(df)} Delhi NCR facilities to: {OUT_FILE}")
    print("\nBreakdown by amenity:")
    print(df["amenity"].value_counts(dropna=False))


if __name__ == "__main__":
    main()  