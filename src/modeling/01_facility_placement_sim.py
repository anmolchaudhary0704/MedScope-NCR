from pathlib import Path
import numpy as np
import pandas as pd
import geopandas as gpd
from scipy.spatial import cKDTree
import folium

GRID_FILE = Path("data/processed/accessibility_grid_ncr.csv")
OUT_CSV = Path("data/processed/proposed_facilities_ncr.csv")
OUT_MAP = Path("reports/figures/medscope_ncr_optimization_map.html")

N_NEW_HOSPITALS = 5


def main() -> None:
    if not GRID_FILE.exists():
        raise FileNotFoundError(f"Missing {GRID_FILE}. Run 02_accessibility_grid.py first.")

    grid = pd.read_csv(GRID_FILE)
    gdf = gpd.GeoDataFrame(
        grid,
        geometry=gpd.points_from_xy(grid["longitude"], grid["latitude"]),
        crs="EPSG:4326",
    ).to_crs(epsg=32643)

    coords = np.column_stack([gdf.geometry.x, gdf.geometry.y])
    current_dist_km = gdf["nearest_hospital_km"].to_numpy().copy()

    # Baseline metrics
    base_mean = current_dist_km.mean()
    base_p90 = np.quantile(current_dist_km, 0.90)
    base_underserved = (current_dist_km > 5.0).mean() * 100

    print("=== BASELINE ACCESSIBILITY ===")
    print(f"  Mean distance to hospital : {base_mean:.2f} km")
    print(f"  90th percentile distance  : {base_p90:.2f} km")
    print(f"  Underserved cells (>5 km) : {base_underserved:.1f}%")

    # Greedy optimization: iteratively pick the grid cell that reduces total distance the most
    # Only consider currently underserved cells (>5 km) as candidates
    proposed_indices = []
    candidate_mask = current_dist_km > 5.0

    # Precompute pairwise distances in km (fast for ~2k-3k grid cells)
    for step in range(1, N_NEW_HOSPITALS + 1):
        cand_idx = np.where(candidate_mask)[0]
        if len(cand_idx) == 0:
            break

        best_idx = None
        best_total_dist = np.inf

        for idx in cand_idx:
            # Distance from every grid cell to candidate cell idx (km)
            d_cand_km = np.linalg.norm(coords - coords[idx], axis=1) / 1000.0
            new_dist = np.minimum(current_dist_km, d_cand_km)
            total_dist = new_dist.sum()
            if total_dist < best_total_dist:
                best_total_dist = total_dist
                best_idx = idx

        # Commit best placement
        proposed_indices.append(best_idx)
        d_chosen_km = np.linalg.norm(coords - coords[best_idx], axis=1) / 1000.0
        current_dist_km = np.minimum(current_dist_km, d_chosen_km)
        candidate_mask[best_idx] = False

        print(
            f"  [+{step}] Placed at ({gdf.loc[best_idx, 'latitude']:.4f}, {gdf.loc[best_idx, 'longitude']:.4f}) "
            f"-> Mean: {current_dist_km.mean():.2f} km | >5 km: {(current_dist_km > 5.0).mean()*100:.1f}%"
        )

    # Final comparison
    new_mean = current_dist_km.mean()
    new_p90 = np.quantile(current_dist_km, 0.90)
    new_underserved = (current_dist_km > 5.0).mean() * 100

    print("\n=== SIMULATION RESULTS (+5 NEW HOSPITALS) ===")
    print(f"  Mean distance : {base_mean:.2f} km -> {new_mean:.2f} km ({((new_mean - base_mean)/base_mean)*100:+.1f}%)")
    print(f"  90th % dist   : {base_p90:.2f} km -> {new_p90:.2f} km ({((new_p90 - base_p90)/base_p90)*100:+.1f}%)")
    print(f"  >5 km cells   : {base_underserved:.1f}% -> {new_underserved:.1f}% ({new_underserved - base_underserved:+.1f} pp)")

    # Save proposed locations table
    proposed = gdf.loc[proposed_indices, ["latitude", "longitude", "nearest_hospital_km"]].copy()
    proposed.insert(0, "rank", range(1, len(proposed) + 1))
    proposed = proposed.rename(columns={"nearest_hospital_km": "baseline_nearest_hosp_km"})
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    proposed.to_csv(OUT_CSV, index=False, encoding="utf-8")

    # Build interactive map showing before vs proposed pins
    m = folium.Map(
        location=[gdf["latitude"].mean(), gdf["longitude"].mean()],
        zoom_start=10,
        tiles=None,
    )
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
        attr="Tiles &copy; Esri",
        name="Esri Light Gray",
        max_zoom=16,
    ).add_to(m)

    # Highlight originally underserved (>5 km) cells
    underserved_df = gdf[gdf["nearest_hospital_km"] > 5.0]
    for _, row in underserved_df.iterrows():
        folium.CircleMarker(
            location=[row["latitude"], row["longitude"]],
            radius=4,
            color="#fc8d59",
            fill=True,
            fill_color="#fc8d59",
            fill_opacity=0.45,
            weight=0,
        ).add_to(m)

    # Plot the 5 proposed new hospital sites
    for _, row in proposed.iterrows():
        folium.Marker(
            location=[row["latitude"], row["longitude"]],
            icon=folium.Icon(color="blue", icon="plus-sign"),
            popup=folium.Popup(
                f"<b>Proposed Hospital #{int(row['rank'])}</b><br>"
                f"Current nearest: {row['baseline_nearest_hosp_km']} km<br>"
                f"Coords: ({row['latitude']:.4f}, {row['longitude']:.4f})",
                max_width=230,
            ),
        ).add_to(m)

    OUT_MAP.parent.mkdir(parents=True, exist_ok=True)
    m.save(OUT_MAP)
    print(f"\nSaved proposed locations to : {OUT_CSV}")
    print(f"Saved optimization map to   : {OUT_MAP}")


if __name__ == "__main__":
    main()