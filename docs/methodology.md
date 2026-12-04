# GeoPulse — Spatial Processing & Footfall Methodology (Week 2)

> **Data Notice:** All current outputs use synthetic Delhi data (`data/sample/`). Metrics measure simulated GPS observation pings, not real pedestrian counts or actual store visits.

---

## 1. Coordinate Reference Systems (CRS)
- **Storage & Mapping (`EPSG:4326` — WGS 84):** All GeoJSON boundaries and CSV latitude/longitude coordinates are validated and joined in `EPSG:4326`.
- **Metric Calculations (`EPSG:32643` — WGS 84 / UTM Zone 43N):** Because degrees in `EPSG:4326` vary in ground length with latitude, all polygon areas (`km²`) and distance buffers (in Weeks 3–4) are computed after reprojecting geometries to `EPSG:32643` via `src/geopulse/spatial/zone_detection.py`.

---

## 2. Geometry Validation & Zone Detection
Implemented in `src/geopulse/spatial/zone_detection.py`:
1. `ensure_crs` enforces `EPSG:4326` across layers.
2. `inspect_and_fix_geometries` checks for null, empty, and topologically invalid geometries (`is_valid`), repairing invalid polygons with `shapely.make_valid` when needed and logging a QA summary.
3. `filter_zones_by_type` supports case-insensitive filtering across `commercial`, `mixed-use`, `residential`, and `industrial` categories.

---

## 3. Point-in-Polygon Spatial Join
Implemented in `src/geopulse/spatial/spatial_join.py`:
- Uses `geopandas.sjoin(..., how="left", predicate="intersects")` by default so points lying exactly on a zone boundary are captured rather than silently dropped.
- **No Double-Counting Rule:** If a point sits on a shared boundary between two touching zones, `assign_points_to_zones` deduplicates per original input point row (retaining the lowest sorted `zone_id`) so every observation row is preserved 1-to-1 and never double-counted, recording tie counts in `boundary_ties_deduplicated`.
- **Unmatched-Point QA:** Points falling outside all zone polygons are preserved in `unmatched_points` (and written to `data/processed/unmatched_points.csv`) instead of being discarded silently.
- Strict interior matching (`predicate="within"`) is also supported for sensitivity checks.

---

## 4. Hourly Footfall & Summary Definitions
Implemented in `src/geopulse/analytics/footfall.py` and `src/geopulse/analytics/zone_summary.py`:
- **Counting Unit (`observation_count`):** Count of matched GPS observation pings per `(zone_id, date, hour)`.
- **Deduplicated Devices (`unique_device_count`):** Distinct `device_id` count per `(zone_id, date, hour)`. Note: A point inside a zone indicates presence inside the zone polygon, **not** store entry or purchase.
- **Zone Summaries:** Anchored on the full `zones` catalog so zero-traffic zones remain visible with `0` observations/averages and `NA` peak hour (`daily_observations`, `avg_daily_observations`, `avg_hourly_observations`, `peak_hour`, `peak_hour_observations`, and `observations_per_km2`).
- **Delhi Sample Pipeline Baseline (`1,080` hourly rows):**
  - `60,000 / 60,000` (`100.0%`) GPS points match cleanly across `Z001`, `Z002`, and `Z003`, leaving **`0` unmatched points**.
  - Because the synthetic generator samples uniformly across hours `9–20` and the 3 active hubs, `Z001`–`Z003` show roughly uniform hourly counts (~`55` observations/hour/zone), while `Z004`–`Z008` (`residential`, `industrial`, and `Janpath Mixed Corridor`) have `0` observations.
  - `commercial` zones represent `66.47%` (`39,880` observations) and `mixed-use` represents `33.53%` (`20,120` observations).
  - **Week 3 Dashboard Note:** UI charts, KPI cards, and QA banners should explicitly handle `0` unmatched points and `0`-traffic zones cleanly without errors or hidden rows.
