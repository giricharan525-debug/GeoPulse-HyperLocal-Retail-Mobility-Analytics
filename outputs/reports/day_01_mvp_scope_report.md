# Day 1 Completion Report — Define the MVP & Project Scope

**Goal for Day 1:** Write the retail site-selection problem statement, target users, workflow, success criteria, and freeze the v1.0 scope.

---

## 1. What Was Done
- Created `PROJECT_SCOPE.md` defining:
  - **Problem:** Retailers need hourly pedestrian mobility and store-catchment overlap insight instead of relying only on static population/census numbers.
  - **Target Users:** Retail expansion managers, site-selection analysts, business analysts, and project reviewers.
  - **Frozen v1.0 Scope:** Zone visualization (`commercial`, `mixed-use`, `residential`, `industrial`), point-in-polygon assignment, hourly footfall analytics, transparent weighted suitability scoring, an estimated overlap risk indicator, `pytest` tests, and a Streamlit dashboard.
  - **Out of Scope for v1.0:** Real-time 10M+ GPS streaming, PySpark/Apache Sedona/Snowflake, PostGIS/React, and revenue-prediction ML models.
  - **Study Geography & CRS:** Locked Delhi (`Connaught Place`, `Karol Bagh`, `Lajpat Nagar`) using `EPSG:4326` for lat/lon and `EPSG:32643` for metric distance/area calculations.
- Created `PROJECT_NOTES.md` capturing synthetic-data labelling rules, privacy rules, and analytical caveats (point-in-polygon != store visit, observations != unique visitors, overlap != proven sales cannibalization).

---

## 2. Deliverables
- `PROJECT_SCOPE.md`
- `PROJECT_NOTES.md`
