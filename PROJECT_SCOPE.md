# GeoPulse — Project Scope & MVP Definition

## 1. Problem Statement
Retailers frequently choose new store locations using static population or census metrics. Those metrics do not show how pedestrian activity varies across commercial areas by time of day, nor do they highlight whether a proposed site overlaps with the catchment area of existing stores.

## 2. Target Users
- **Retail expansion managers** and **site-selection analysts** evaluating candidate store locations.
- **Business analysts** comparing commercial zones and store catchment proximity.
- **Project reviewers** assessing a transparent, reproducible data-to-decision geospatial workflow.

## 3. Study Geography & Dataset Baseline (Delhi Synthetic Demo)
GeoPulse v1.0 uses a **synthetic Delhi retail mobility and store dataset** derived from `notebooks/GeoPulse_Store_Dataset.ipynb`:
- **Selected Areas:** Connaught Place `(28.6315, 77.2167)`, Karol Bagh `(28.6519, 77.1909)`, Lajpat Nagar `(28.5677, 77.2433)`.
- **Time Window:** `2025-01-01` to `2025-01-30` (30 days, hours `09:00–20:59`).
- **Volume:** 100 synthetic devices, 60,000 GPS observations, 150 synthetic stores (50 per area), plus zone polygons and candidate sites to be added in Days 4–6.
- **Coordinate Reference Systems (CRS):**
  - Storage / Input Lat-Lon: `EPSG:4326` (WGS 84)
  - Distance / Area Calculations: `EPSG:32643` (WGS 84 / UTM Zone 43N)

> **Data Notice:** All current mobility, store, zone, and candidate records are **synthetic** and must be clearly labelled as simulated data, not measured pedestrian counts or actual revenue/sales figures.

## 4. End-to-End Workflow
1. **Ingest & Validate:** Load zone polygons, existing stores, candidate sites, and mobility GPS points; validate schema, coordinates, timestamps, duplicates, and polygon validity.
2. **Spatial Processing:** Perform point-in-polygon assignment to map GPS observations to zones and track unmatched points for QA.
3. **Footfall Analytics:** Aggregate observations by `zone_id`, `date`, and `hour`; compute peak hour, daily totals, and zone-type summaries.
4. **Suitability Scoring & Overlap Proxy:** Normalize transparent factors (0–100), calculate weighted candidate scores, and compute a proximity/shared-zone overlap risk indicator against existing stores.
5. **Interactive Dashboard:** Display zone maps, filters (zone type, date, hour), KPIs, hourly charts, zone comparisons, and ranked candidate explanations in Streamlit.

## 5. Frozen MVP Scope (v1.0)
### In Scope
- Multi-category zone polygons (commercial, residential, industrial, mixed-use — at least 3 types)
- Point-in-polygon spatial join with unmatched-point accounting
- Hourly footfall aggregation and zone-level analytics summaries
- Existing stores and candidate site map layers
- Transparent, configurable weighted suitability scoring with factor breakdown
- Estimated proximity/shared-traffic overlap indicator (explicitly labelled as a proxy)
- Automated `pytest` suite for validation, spatial join, aggregation, and scoring
- Local & Streamlit Cloud reproducible setup and documentation

### Out of Scope for v1.0
- Real-time processing of millions of live GPS streams (Apache Sedona / PySpark / Snowflake)
- PostgreSQL/PostGIS, FastAPI backend, or React frontend (optional future scale-up)
- Machine-learning revenue forecasting or verified sales cannibalization modeling
- Enterprise user authentication or private personal-location ingestion

## 6. Success Criteria
GeoPulse v1.0 is complete when a reviewer can clone the repository, install `requirements.txt`, launch the Streamlit dashboard with documented commands, load the safe Delhi sample datasets, filter zones by type and time, inspect hourly footfall, compare candidate sites with transparent score breakdowns, and see all core `pytest` checks pass.

## 7. MVP Checklist (Day 1 Sign-Off)
- [x] Problem statement, target users, and workflow documented
- [x] Demo geography (`Delhi`) and CRS (`EPSG:4326` / `EPSG:32643`) locked
- [x] Core v1.0 scope frozen (zones + footfall + candidate scoring + overlap proxy + dashboard)
- [x] Safe sample datasets finalized and validated (Week 1, Days 4–7)
- [x] Spatial join, hourly aggregation, and unit tests passing (Week 2, Days 8–14)
- [x] Interactive Streamlit map, filters, KPIs, comparison, and overlays working (Week 3, Days 15–21)
- [x] Suitability scoring, overlap indicator, documentation, E2E tests, and `v1.0.0` release complete (Week 4, Days 22–30)

