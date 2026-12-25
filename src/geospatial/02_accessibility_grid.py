from pathlib import Path
import numpy as np
import pandas as pd
import geopandas as gpd
from scipy.spatial import cKDTree
import folium

CLEAN_FILE = Path("data/processed/facilities_ncr_clean.csv")
OUT_CSV = Path("data/processed/accessibility_grid_ncr.csv")
OUT_MAP = Path("reports/figures/medscope_ncr_accessibility_map.html")

# Grid spacing in meters (2 km x 2 km cells keeps analysis fast & readable)
CELL_SIZE_M = 2000


def make_grid(bounds_utm: tuple, cell_size: int) -> np.ndarray:
    minx, miny, maxx, maxy = bounds_utm
    xs = np.arange(minx, maxx, cell_size) + cell_size / 2
    ys = np.arange(miny, maxy, cell_size) + cell_size / 2
    xx, yy = np.meshgrid(xs, ys)
    return np.column_stack([xx.ravel(), yy.ravel()])


def color_for_distance(km: float) -> str:
    if km <= 2.0:
        return "#1a9850"   # Green: <= 2 km (high access)
    elif km <= 5.0:
        return "#fee08b"   # Yellow: 2-5 km (moderate access)
    elif km <= 10.0:
        return "#fc8d59"   # Orange: 5-10 km (underserved)
    return "#d73027"       # Red: > 10 km (critical gap)


def main() -> None:
    if not CLEAN_FILE.exists():
        raise FileNotFoundError(f"Missing {CLEAN_FILE}. Run cleaning script first.")

    df = pd.read_csv(CLEAN_FILE)
    gdf_all = gpd.GeoDataFrame(
        df,
        geometry=gpd.points_from_xy(df["longitude"], df["latitude"]),
        crs="EPSG:4326",
    ).to_crs(epsg=32643)

    gdf_hosp = gdf_all[gdf_all["facility_type"] == "hospital"].copy()
    print(f"Loaded {len(gdf_all)} total facilities ({len(gdf_hosp)} hospitals).")

    # Build 2 km x 2 km grid over Core Delhi NCR study bounds
    grid_xy = make_grid(gdf_all.total_bounds, CELL_SIZE_M)
    print(f"Created {len(grid_xy)} grid cells ({CELL_SIZE_M/1000:.0f} km x {CELL_SIZE_M/1000:.0f} km).")

    # Nearest facility & nearest hospital distances (meters -> km) using cKDTree
    all_coords = np.column_stack([gdf_all.geometry.x, gdf_all.geometry.y])
    hosp_coords = np.column_stack([gdf_hosp.geometry.x, gdf_hosp.geometry.y])

    dist_any_m, _ = cKDTree(all_coords).query(grid_xy, k=1)
    dist_hosp_m, _ = cKDTree(hosp_coords).query(grid_xy, k=1)

    grid_gdf = gpd.GeoDataFrame(
        {
            "nearest_any_km": np.round(dist_any_m / 1000.0, 2),
            "nearest_hospital_km": np.round(dist_hosp_m / 1000.0, 2),
        },
        geometry=gpd.points_from_xy(grid_xy[:, 0], grid_xy[:, 1]),
        crs="EPSG:32643",
    ).to_crs(epsg=4326)

    grid_gdf["latitude"] = grid_gdf.geometry.y.round(5)
    grid_gdf["longitude"] = grid_gdf.geometry.x.round(5)

    # Categorize accessibility tier based on distance to nearest hospital
    grid_gdf["access_tier"] = pd.cut(
        grid_gdf["nearest_hospital_km"],
        bins=[-0.01, 2.0, 5.0, 10.0, np.inf],
        labels=["High (<=2 km)", "Moderate (2-5 km)", "Underserved (5-10 km)", "Critical (>10 km)"],
    )

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    grid_gdf.drop(columns=["geometry"]).to_csv(OUT_CSV, index=False, encoding="utf-8")

    # Summary statistics
    print("\n=== DISTANCE TO NEAREST HOSPITAL (km, Euclidean) ===")
    print(f"  Median : {grid_gdf['nearest_hospital_km'].median():.2f} km")
    print(f"  Mean   : {grid_gdf['nearest_hospital_km'].mean():.2f} km")
    print(f"  90th % : {grid_gdf['nearest_hospital_km'].quantile(0.90):.2f} km")
    print(f"  Max    : {grid_gdf['nearest_hospital_km'].max():.2f} km")

    print("\n=== GRID CELL COVERAGE BY ACCESS TIER ===")
    tier_summary = grid_gdf["access_tier"].value_counts().sort_index()
    for tier, count in tier_summary.items():
        print(f"  {str(tier):<22} {count:>5} cells ({count/len(grid_gdf)*100:>5.1f}%)")

    # Interactive Accessibility Gap Map
    m = folium.Map(
        location=[grid_gdf["latitude"].mean(), grid_gdf["longitude"].mean()],
        zoom_start=10,
        tiles=None,
    )
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
        attr="Tiles &copy; Esri",
        name="Esri Light Gray",
        max_zoom=16,
    ).add_to(m)

    for _, row in grid_gdf.iterrows():
        c = color_for_distance(row["nearest_hospital_km"])
        folium.CircleMarker(
            location=[row["latitude"], row["longitude"]],
            radius=5,
            color=c,
            fill=True,
            fill_color=c,
            fill_opacity=0.65,
            weight=0,
            popup=folium.Popup(
                f"<b>Nearest Hospital:</b> {row['nearest_hospital_km']} km<br>"
                f"<b>Nearest Facility:</b> {row['nearest_any_km']} km<br>"
                f"<b>Tier:</b> {row['access_tier']}",
                max_width=220,
            ),
        ).add_to(m)

    OUT_MAP.parent.mkdir(parents=True, exist_ok=True)
    m.save(OUT_MAP)
    print(f"\nSaved grid data to : {OUT_CSV}")
    print(f"Saved gap map to   : {OUT_MAP}")


if __name__ == "__main__":
    main()