from pathlib import Path
import pandas as pd
import folium
from folium.plugins import MarkerCluster, HeatMap

CLEAN_FILE = Path("data/processed/facilities_ncr_clean.csv")
OUT_DIR = Path("reports/figures")
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_MAP = OUT_DIR / "medscope_ncr_facilities_map.html"

TYPE_COLORS = {
    "hospital": "red",
    "clinic": "blue",
    "doctors": "green",
    "other": "gray",
}


def main() -> None:
    if not CLEAN_FILE.exists():
        raise FileNotFoundError(f"Missing {CLEAN_FILE}. Run cleaning script first.")

    df = pd.read_csv(CLEAN_FILE)
    print(f"Loaded {len(df)} facilities for mapping.")

    center_lat = df["latitude"].mean()
    center_lon = df["longitude"].mean()

    # Initialize without default OSM tiles, then add free Esri World Light Gray basemap
    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=10,
        tiles=None,
    )

    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
        attr="Tiles &copy; Esri &mdash; Esri, DeLorme, NAVTEQ",
        name="Esri Light Gray (Clean)",
        max_zoom=16,
    ).add_to(m)

    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
        attr="Tiles &copy; Esri",
        name="Esri Street Map",
        max_zoom=19,
    ).add_to(m)

    # 1. Clustered marker layers split by facility_type
    for ftype in ["hospital", "clinic", "doctors"]:
        subset = df[df["facility_type"] == ftype]
        if subset.empty:
            continue

        label_name = (
            f"Doctors ({len(subset)})"
            if ftype == "doctors"
            else f"{ftype.title()}s ({len(subset)})"
        )
        layer = folium.FeatureGroup(
            name=label_name,
            show=(ftype == "hospital"),
        )
        cluster = MarkerCluster().add_to(layer)
        color = TYPE_COLORS.get(ftype, "gray")

        for _, row in subset.iterrows():
            name = (
                row["name_clean"]
                if pd.notna(row.get("name_clean"))
                else "Unnamed Facility"
            )
            popup_html = (
                f"<b>{name}</b><br>"
                f"ID: {row['facility_id']}<br>"
                f"Type: {ftype.title()}"
            )
            folium.CircleMarker(
                location=[row["latitude"], row["longitude"]],
                radius=5,
                color=color,
                fill=True,
                fill_color=color,
                fill_opacity=0.75,
                popup=folium.Popup(popup_html, max_width=240),
            ).add_to(cluster)

        layer.add_to(m)

    # 2. Facility density heatmap layer
    heat_data = df[["latitude", "longitude"]].values.tolist()
    heat_layer = folium.FeatureGroup(name="Facility Density Heatmap", show=True)
    HeatMap(heat_data, radius=14, blur=18, min_opacity=0.35).add_to(heat_layer)
    heat_layer.add_to(m)

    # Add layer toggle control
    folium.LayerControl(collapsed=False).add_to(m)

    m.save(OUT_MAP)
    print(f"\nInteractive map saved to: {OUT_MAP}")
    print("Open it in your browser to inspect Core Delhi NCR healthcare hotspots and gaps.")


if __name__ == "__main__":
    main()