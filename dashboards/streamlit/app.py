from pathlib import Path
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="MedScope NCR | Healthcare Accessibility Intelligence",
    page_icon="🏥",
    layout="wide",
)

CLEAN_FILE = Path("data/processed/facilities_ncr_clean.csv")
GRID_FILE = Path("data/processed/accessibility_grid_ncr.csv")
PROPOSED_FILE = Path("data/processed/proposed_facilities_ncr.csv")

MAP_FACILITIES = Path("reports/figures/medscope_ncr_facilities_map.html")
MAP_ACCESS = Path("reports/figures/medscope_ncr_accessibility_map.html")
MAP_OPT = Path("reports/figures/medscope_ncr_optimization_map.html")


@st.cache_data
def load_csv(path: Path) -> pd.DataFrame:
    if path.exists():
        return pd.read_csv(path)
    return pd.DataFrame()


def render_html_map(html_path: Path, height: int = 560) -> None:
    if html_path.exists():
        html_content = html_path.read_text(encoding="utf-8")
        components.html(html_content, height=height, scrolling=False)
    else:
        st.warning(f"Map file not found: `{html_path}`")


def main() -> None:
    st.title("MedScope NCR")
    st.caption(
        "Healthcare Accessibility & Resource Allocation Intelligence — Core Delhi NCR "
        "(Source: HDX / OpenStreetMap, EPSG:32643 UTM 43N Euclidean Distance)"
    )

    df_fac = load_csv(CLEAN_FILE)
    df_grid = load_csv(GRID_FILE)
    df_prop = load_csv(PROPOSED_FILE)

    if df_fac.empty:
        st.error(f"Missing `{CLEAN_FILE}`. Run ingestion and cleaning scripts first.")
        return

    # --- Sidebar Filters ---
    st.sidebar.header("Filters")
    available_types = sorted(df_fac["facility_type"].dropna().unique().tolist())
    selected_types = st.sidebar.multiselect(
        "Facility Types",
        options=available_types,
        default=available_types,
    )
    filtered_fac = df_fac[df_fac["facility_type"].isin(selected_types)]

    st.sidebar.markdown("---")
    st.sidebar.markdown(
        "**Methodology Note:** Distances are straight-line Euclidean distances "
        "in UTM Zone 43N (meters). Actual road-network travel distances and "
        "traffic times will be longer."
    )

    # --- KPI Row ---
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Facilities", f"{len(filtered_fac):,}")
    c2.metric("Hospitals", f"{(filtered_fac['facility_type'] == 'hospital').sum():,}")
    c3.metric("Clinics", f"{(filtered_fac['facility_type'] == 'clinic').sum():,}")

    if not df_grid.empty:
        med_km = df_grid["nearest_hospital_km"].median()
        underserved_pct = (df_grid["nearest_hospital_km"] > 5.0).mean() * 100
        c4.metric("Median Dist. to Hospital", f"{med_km:.2f} km")
        c5.metric("Underserved Area (>5 km)", f"{underserved_pct:.1f}%")
    else:
        c4.metric("Median Dist. to Hospital", "N/A")
        c5.metric("Underserved Area (>5 km)", "N/A")

    st.markdown("---")

    # --- Main Tabs ---
    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "Facility Distribution",
            "Accessibility Gap Grid",
            "Placement Optimization (+5)",
            "Raw Data Explorer",
        ]
    )

    with tab1:
        st.subheader("Healthcare Facility Density & Clusters")
        render_html_map(MAP_FACILITIES, height=580)
        st.subheader("Breakdown by Facility Type")
        st.bar_chart(filtered_fac["facility_type"].value_counts())

    with tab2:
        st.subheader("Distance to Nearest Hospital (2 km × 2 km Grid)")
        render_html_map(MAP_ACCESS, height=580)
        if not df_grid.empty:
            st.subheader("Grid Cells by Access Tier")
            tier_counts = df_grid["access_tier"].value_counts()
            st.bar_chart(tier_counts)

    with tab3:
        st.subheader("Greedy Spatial Optimization — Top 5 Proposed Hospital Sites")
        render_html_map(MAP_OPT, height=580)
        if not df_prop.empty:
            st.subheader("Recommended Coordinates")
            st.dataframe(df_prop, use_container_width=True, hide_index=True)

    with tab4:
        st.subheader("Cleaned Facilities Dataset")
        st.dataframe(filtered_fac.head(200), use_container_width=True, hide_index=True)
        st.caption(f"Showing first 200 of {len(filtered_fac):,} filtered rows.")


if __name__ == "__main__":
    main()