# GeoPulse — Geospatial & Analytics Methodology

> **Data Notice:** All current outputs use synthetic Delhi data (`data/sample/`). Metrics measure simulated GPS observation pings, not real pedestrian counts or actual store visits.

---

## 1. Coordinate Reference Systems (CRS)
- **Storage & Mapping (`EPSG:4326` — WGS 84):** All GeoJSON boundaries and CSV latitude/longitude coordinates are validated and joined in `EPSG:4326`.
- **Metric Calculations (`EPSG:32643` — WGS 84 / UTM Zone 43N):** Because degrees in `EPSG:4326` vary in ground length with latitude, all polygon areas (`km²`), nearest-store distances (`m`), and `500 m` catchment buffer overlaps are computed after reprojecting geometries to `EPSG:32643` via [`src/geopulse/spatial/zone_detection.py`](../src/geopulse/spatial/zone_detection.py).

---

## 2. Geometry Validation & Zone Detection
Implemented in [`src/geopulse/spatial/zone_detection.py`](../src/geopulse/spatial/zone_detection.py) and [`src/geopulse/data/validate_data.py`](../src/geopulse/data/validate_data.py):
1. `ensure_crs` enforces `EPSG:4326` across geospatial inputs.
2. `inspect_and_fix_geometries` checks for null, empty, and topologically invalid geometries (`is_valid`), repairing invalid polygons with `shapely.make_valid` when needed.
3. `validate_zones` allows adjacent polygons to share borders (`touches()`) while flagging true interior polygon overlaps (`intersection().area > 0`).
4. `filter_zones_by_type` supports case-insensitive filtering across `commercial`, `mixed-use`, `residential`, and `industrial` categories.

---

## 3. Point-in-Polygon Spatial Join
Implemented in [`src/geopulse/spatial/spatial_join.py`](../src/geopulse/spatial/spatial_join.py):
- Uses `geopandas.sjoin(..., how="left", predicate="intersects")` by default so points lying exactly on a zone boundary are captured rather than silently dropped.
- **No Double-Counting Rule:** If a point sits on a shared boundary between two touching zones, `assign_points_to_zones` deduplicates by internal original-row index (retaining the lowest sorted `zone_id`) so distinct input rows are always preserved 1-to-1 even if `point_id` contains duplicates, recording boundary tie counts in `boundary_ties_deduplicated`.
- **Unmatched-Point QA:** Points falling outside all zone polygons are preserved in `unmatched_points` (and written to `data/processed/unmatched_points.csv`) instead of being discarded silently.
- Strict interior matching (`predicate="within"`) is also supported for sensitivity checks.

---

## 4. Hourly Footfall, KPIs & Multi-Zone Comparison
Implemented in [`src/geopulse/analytics/footfall.py`](../src/geopulse/analytics/footfall.py) and [`src/geopulse/analytics/zone_summary.py`](../src/geopulse/analytics/zone_summary.py):
- **Counting Unit (`observation_count`):** Count of matched GPS observation pings per `(zone_id, date, hour)`.
- **Deduplicated Devices (`unique_device_count`):** Distinct anonymized `device_id` count per `(zone_id, date, hour)`, plus scope-wide deduplication in `compute_dashboard_kpis()`. A point inside a zone indicates presence inside the zone polygon, **not** store entry or purchase.
- **Zero-Traffic & Flat-Hour Handling:** `summarize_zones` anchors on the full `zones` catalog so low-traffic and zero-traffic zones (`0` pings in filtered slices or sparse datasets) remain visible with accurate averages and `NA` peak hour when empty. `compute_dashboard_kpis` and `compare_zones` detect exact ties, strictly flat active hours (`"Flat (tied)"`), and nearly uniform sampling (`"Nearly uniform"`).
- **Delhi Sample Pipeline Baseline (`59,765` simulated pings across `2,598` hourly rows):**
  - `59,765 / 59,765` (`100.0%`) synthetic GPS points match cleanly across all `8` zones (`0` unmatched points), with `7` active zones (`Z001`–`Z007`, `3,304–15,339` pings) and `Z008` (`Naraina Industrial Area`, `167` pings) preserved as one low-traffic zone.
  - Temporal sampling produces bimodal lunch (`12:00–13:59`, peaking at `13:00` with `8,445` pings) and evening (`17:00–19:59`, peaking at `18:00` with `8,087` pings) demand peaks alongside clear weekday–weekend differences (`~1,699` pings/weekday vs. `~2,798` pings/weekend day, with industrial `Z007` dropping sharply on weekends).

---

## 5. Suitability Scoring, Overlap Proxies & Recommendations
Full formulas, normalization equations, threshold tables, and cannibalization caveats live in [`SCORING_METHODOLOGY.md`](../SCORING_METHODOLOGY.md), implemented across:
- [`src/geopulse/recommendation/scoring.py`](../src/geopulse/recommendation/scoring.py) — `0–100` factor normalization, configurable weights, and explicit missing-factor modes (`renormalize` vs. `strict`).
- [`src/geopulse/recommendation/overlap.py`](../src/geopulse/recommendation/overlap.py) — `EPSG:32643` store proximity, `500 m` buffer overlap percentage, shared-zone counts, and explicit overlap risk proxy labels (never reported as proven sales cannibalization).
- [`src/geopulse/recommendation/ranking.py`](../src/geopulse/recommendation/ranking.py) — Composite ranking, recommendation label classification, and plain-English rationales.
- [`src/geopulse/pipeline.py`](../src/geopulse/pipeline.py) — Unified `run_geopulse_pipeline()` connecting validation through ranked recommendations (`python -m geopulse.pipeline`).
