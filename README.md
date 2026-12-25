# 🏥 MedScope NCR

**Geospatial analysis of healthcare accessibility and hospital placement in core Delhi NCR.**

MedScope NCR cleans OpenStreetMap health facility data, measures how far each part of the region is from its nearest hospital, and simulates where five new hospitals would reduce that distance.

![MedScope NCR dashboard](https://raw.githubusercontent.com/anmolchaudhary0704/MedScope-NCR/main/reports/figures/01_streamlit_overview.png)

## Key results

| | |
|---|---|
| Facilities mapped | **2,109** (1,044 hospitals, 922 clinics, 143 doctors) |
| Grid cells analysed (2 km spacing) | **1,440** |
| Median distance to nearest hospital | **2.93 km** |
| Cells more than 5 km from a hospital | **27.4%** |

### Simulated effect of 5 new hospitals

| Metric | Before | After | Change |
|---|---|---|---|
| Mean distance to hospital | 3.74 km | 3.18 km | −15.0% |
| 90th percentile distance | 8.31 km | 6.32 km | −23.9% |
| Cells more than 5 km away | 27.4% | 20.6% | −6.8 points |

## Screenshots

### Facility distribution
Clustered markers and a density heatmap of hospitals, clinics and doctors.

![Facility distribution map](https://raw.githubusercontent.com/anmolchaudhary0704/MedScope-NCR/main/reports/figures/02_facility_map.png)

Zoomed view of central Delhi NCR:

![Zoomed facility map](https://raw.githubusercontent.com/anmolchaudhary0704/MedScope-NCR/main/reports/figures/Delhi%20ncr%20map%20with%20records.png)

### Accessibility gap grid
Distance from each grid point to its nearest hospital: 🟢 up to 2 km, 🟡 2–5 km, 🟠 5–10 km, 🔴 over 10 km.

![Accessibility gap grid](https://raw.githubusercontent.com/anmolchaudhary0704/MedScope-NCR/main/reports/figures/03_accessibility_grid.png)

### Proposed hospital sites
Blue pins mark the five proposed sites. Orange dots are the cells that were originally more than 5 km from a hospital.

![Proposed hospital locations](https://raw.githubusercontent.com/anmolchaudhary0704/MedScope-NCR/main/reports/figures/04_optimization_map.png)

## How it works

1. **Ingestion:** reads health facility shapefiles, clips them to the bounding box 76.84–77.65° E, 28.25–28.88° N, and converts polygons to centroids.
2. **Cleaning:** standardises facility types, removes duplicates by name and location, and assigns IDs.
3. **Storage:** loads the cleaned records into MySQL.
4. **Accessibility:** builds a 2 km grid in UTM 43N (EPSG:32643) and finds the nearest hospital with SciPy's `cKDTree`.
5. **Optimization:** a greedy algorithm places one hospital at a time, choosing the underserved cell that most reduces total distance.
6. **Dashboard:** Streamlit and Folium present the maps, metrics and data.

## Tech stack

Python · pandas · NumPy · GeoPandas · SciPy · Folium · Streamlit · MySQL · SQLAlchemy

## Getting started

Requires Python 3.10 or later. MySQL is only needed for the database step.

```bash
git clone https://github.com/anmolchaudhary0704/MedScope-NCR.git
cd MedScope-NCR

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

streamlit run dashboards/streamlit/app.py
```

The processed data and maps are included, so the dashboard runs without rebuilding anything. Run all commands from the repository root.

### Rebuild the pipeline (optional)

The raw data is not included. Download the India health facilities shapefiles (OpenStreetMap export) from the [Humanitarian Data Exchange](https://data.humdata.org/) and extract them into `data/raw/india_health_facilities/`.

```bash
python src/ingestion/01_fetch_osm_facilities.py
python src/cleaning/01_audit_and_clean_facilities.py
python src/geospatial/01_spatial_map.py
python src/geospatial/02_accessibility_grid.py
python src/modeling/01_facility_placement_sim.py
```

### Load into MySQL (optional)

```bash
mysql -u root -p < SQL/Schema/01_create_tables.sql

export MYSQL_PASSWORD="your_password"     # PowerShell: $env:MYSQL_PASSWORD="your_password"
python src/ingestion/02_load_to_mysql.py
```

Audit queries are in `SQL/queries/01_facility_audit.sql`.

## Project structure

```
MedScope-NCR/
├── dashboards/streamlit/app.py   # Dashboard
├── data/processed/               # Cleaned data, grid, proposed sites
├── reports/figures/              # Screenshots and interactive maps
├── SQL/                          # Schema and audit queries
├── src/
│   ├── ingestion/                # Extract and load
│   ├── cleaning/                 # Audit and clean
│   ├── geospatial/               # Facility map and access grid
│   └── modeling/                 # Placement simulation
└── requirements.txt
```

## Limitations

- Distances are straight-line, so real road travel will be longer.
- The model ignores population density, so a sparsely populated cell counts as much as a crowded one.
- Hospital capacity, bed count and type of care are not considered.
- The grid covers a rectangle around the facilities, not exact administrative boundaries.
- OpenStreetMap data may be incomplete or mis-tagged.
- The greedy method gives a good solution, but not necessarily the best possible one.

## Future improvements

- Use road-network travel times.
- Weight grid cells by population.
- Include hospital capacity and public or private ownership.

## Author

**Anmol Kumar** · [GitHub](https://github.com/anmolchaudhary0704) · [LinkedIn](https://www.linkedin.com/in/anmol-kumar-bb03bb288/)
