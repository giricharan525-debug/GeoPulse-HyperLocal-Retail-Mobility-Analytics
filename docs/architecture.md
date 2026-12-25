# GeoPulse — System Architecture

> **Scope Note:** GeoPulse v1.0 prioritizes simplicity and reproducibility using Python, Pandas, GeoPandas, Shapely, PyProj, Plotly, Folium, and Streamlit without requiring PostGIS, FastAPI, Spark, or external paid tile/routing APIs.

---

## 1. End-to-End Pipeline & Data Flow

```text
data/sample/ (zones.geojson, mobility_points.csv, stores.csv, candidate_sites.csv)
   │
   ▼
[1. Ingestion & QA Validation]  ── src/geopulse/data/{load_data.py, validate_data.py}
   │  • Enforces WGS 84 (EPSG:4326) point/polygon loading & coordinate range checks
   │  • Drops unparseable timestamps (`format="mixed"`) and invalid geometries safely
   ▼
[2. Spatial Join & Zone Layer]  ── src/geopulse/spatial/{zone_detection.py, spatial_join.py}
   │  • Repairs invalid polygons (`shapely.make_valid`) & computes area in EPSG:32643 (km²)
   │  • Point-in-polygon assignment (`predicate="intersects"`) deduplicated 1-to-1 per row
   │  • Retains unmatched GPS pings explicitly in `unmatched_points`
   ▼
[3. Temporal & Zone Analytics]  ── src/geopulse/analytics/{footfall.py, zone_summary.py}
   │  • Aggregates matched pings by `(zone_id, date, hour)` + unique anonymized `device_id`
   │  • Anchors summaries on full `zones.geojson` catalog so zero-traffic zones remain at 0
   │  • Computes overview KPIs (raw pings vs. unique devices, flat/near-uniform hour detection)
   │  • Runs side-by-side multi-zone hourly/daily/peak comparisons (`compare_zones()`)
   ▼
[4. Recommendation Engine]       ── src/geopulse/recommendation/{scoring.py, overlap.py, ranking.py}
   │  • Normalizes 5 factors to 0–100 (EPSG:32643 metric distances to own/competitor stores)
   │  • Explicitly handles missing factors via weight renormalization or strict Incomplete mode
   │  • Computes proximity & 500 m buffer overlap risk proxies (not proven lost sales)
   │  • Applies transparent threshold rules and generates plain-English rationales
   ▼
[5. Delivery Surfaces]
   ├── CLI / Batch Orchestrator  ── `python -m geopulse.pipeline` -> `data/processed/*.csv`
   └── Streamlit SaaS Dashboard    ── `app/streamlit_app.py` + `app/pages/*` + `@st.cache_data`
```

---

## 2. CRS Separation Standard

Every spatial module follows a strict two-CRS discipline:

1. **Geographic Storage & Map Display (`EPSG:4326` — WGS 84):** Used for CSV coordinates, GeoJSON boundaries, point-in-polygon joins (`assign_points_to_zones`), and OpenStreetMap/Folium rendering.
2. **Projected Metric Calculations (`EPSG:32643` — WGS 84 / UTM Zone 43N):** Used before any area (`km²`), Euclidean store-distance (`m`), or `500 m` catchment buffer intersection calculation. Raw latitude/longitude degree differences are never used for distances or areas.

---

## 3. Repository Layer Responsibilities

| Layer | Location | Key Responsibilities |
| :--- | :--- | :--- |
| **Configuration** | [`src/geopulse/config.py`](../src/geopulse/config.py) | Environment path resolution, CRS constants, Delhi study-hub coordinates, default scoring weights |
| **Orchestration** | [`src/geopulse/pipeline.py`](../src/geopulse/pipeline.py) | Single `run_geopulse_pipeline()` runner wiring validation, join, analytics, scoring, overlap, and CSV exports |
| **Data Layer** | `src/geopulse/data/` | Synthetic generator (`prepare_datasets.py`), schema/geometry validators (`validate_data.py`), safe loaders (`load_data.py`) |
| **Spatial Layer** | `src/geopulse/spatial/` | CRS checks, geometry repair, area calculation, color mapping, point-in-polygon joins, and store/candidate overlays |
| **Analytics Layer** | `src/geopulse/analytics/` | Hourly aggregation (`footfall.py`), filtering (`filter_hourly_footfall`), KPIs, summaries, and multi-zone comparison (`zone_summary.py`) |
| **Recommendation Layer** | `src/geopulse/recommendation/` | `0–100` scoring (`scoring.py`), store overlap proxy (`overlap.py`), threshold ranking & rationales (`ranking.py`) |
| **Dashboard UI Layer** | `app/` | Shared CSS design system & `@st.cache_data` bundle (`ui_shared.py`), **Overview** (`streamlit_app.py`), **Zone Map** (`1_Zone_Map.py`), **Footfall Analytics** (`2_Footfall_Analytics.py`), **Site Recommendations** (`3_Site_Recommendations.py`) |
| **Automated Tests** | `tests/` | Unit, integration, edge-case, and `AppTest` dashboard smoke tests across 8 test modules |

---

## 4. Caching & State Architecture in Streamlit (`app/`)

- **Zero Duplicated Domain Logic in UI:** All spatial joins, zone metrics, scoring, and overlap indicators live in `src/geopulse/`; Streamlit pages only handle presentation, controls, and Plotly/Folium chart rendering.
- **Shared Cached Bundle:** `load_base_geospatial_bundle()` (`@st.cache_data`) loads and validates Delhi zones, runs the `60,000`-point spatial join, aggregates hourly footfall, and prepares store/candidate overlay layers once per session. Overview, Zone Map, Footfall Analytics, and Site Recommendations all reuse that cached bundle.
- **Synced Filters:** `st.session_state["gp_filters"]` keeps **Zone Type**, **Date**, and **Hour** selections synchronized across **Overview**, **Zone Map**, and **Footfall Analytics**.
