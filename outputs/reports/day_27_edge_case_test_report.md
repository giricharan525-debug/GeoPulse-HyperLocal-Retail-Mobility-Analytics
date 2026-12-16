# GeoPulse — Day 27 Edge-Case Testing Report

> **Roadmap Step:** Day 27 — Edge-case testing (`Test invalid coordinates, missing timestamps, empty zones, duplicates and no candidate sites.`)  
> **Suite Status:** **48 / 48 pytest tests passing**, **0 warnings**, `compileall` exited `0`.

---

## 1. Edge-Case Coverage Matrix (`tests/test_edge_cases.py`)

| Category | Scenarios Tested | Verified Behavior |
| :--- | :--- | :--- |
| **Invalid coordinates** | Latitudes outside `[-90, 90]`, longitudes outside `[-180, 180]`, non-numeric strings, `NaN`, and datasets where every coordinate is invalid | Validation reports exact invalid counts (`passed=False`); loaders drop invalid rows safely; end-to-end pipeline returns `0` observations and empty recommendations without crashing. |
| **Missing / bad timestamps & hours** | Missing `timestamp` column, `NaN` / unparseable timestamps (`"not-a-timestamp"`), mixed ISO + invalid values, empty `date`, and non-numeric / out-of-range `hour` (`"bad_hour"`, `25`) | `load_mobility_points()` raises an explicit `ValueError` when the `timestamp` column is missing, drops unparseable rows cleanly (`format="mixed"`), and `aggregate_hourly_footfall()` drops invalid `date`/`hour` rows cleanly. |
| **Empty zones** | Empty GeoJSON (`FeatureCollection` with 0 features) and empty `GeoDataFrame` across loaders, validation, spatial join, analytics, pipeline, and UI | Spatial join retains all GPS pings as `unmatched_points`; `load_base_geospatial_bundle()` returns `ok=False` cleanly; `load_cached_recommendations()` still scores candidates with `zone_suitability` marked missing. |
| **Duplicate records & IDs** | Duplicate `point_id`s, exact duplicate mobility rows, and duplicate `candidate_id`s across scoring + overlap ranking | Validation flags duplicate IDs and warns on exact duplicate rows; KPIs keep distinct rows while deduplicating `device_id`; `rank_and_explain_candidates()` preserves 1-to-1 rows (`2 -> 2`, avoiding Cartesian merge expansion). |
| **No candidate sites** | Missing `candidate_sites.csv`, header-only empty `candidate_sites.csv`, and all-invalid candidate geometries | Schema validation reports empty error; scoring, overlap, and ranking preserve expected output columns cleanly; UI returns helpful unavailability message without exceptions. |

---

## 2. Bugs Found & Fixed During Day 27

1. **Duplicate `candidate_id` Cartesian Merge Expansion (`src/geopulse/recommendation/ranking.py`):**
   - *Issue:* When duplicate `candidate_id` values existed in input candidate sites, `scored_df.merge(overlap_df, on="candidate_id", how="left")` produced a many-to-many join (`2` inputs expanded to `4` rows).
   - *Fix:* Mapped duplicate input rows to temporary surrogate keys before calling `score_candidate_sites()` and `compute_store_overlap_proxy()`, then restored original `candidate_id` values after merging.
2. **Pre-Aggregated `hour` Casting Crash (`src/geopulse/analytics/footfall.py`):**
   - *Issue:* The `date` + `hour` aggregation branch in `aggregate_hourly_footfall()` called `.astype(int)` directly on `pd.to_numeric(..., errors="coerce")`, raising `IntCastingNaNError` on non-numeric or missing `hour` values.
   - *Fix:* Validated finite `date` strings and numeric `hour` within `0..23`, dropping invalid rows with a warning and returning an empty schema-preserving table if none remain.
3. **Missing `timestamp` Column `KeyError` & Format Warning (`src/geopulse/data/load_data.py`, `src/geopulse/data/validate_data.py`):**
   - *Issue:* Missing `timestamp` columns raised a raw `KeyError`, and mixed malformed timestamps triggered pandas fallback `UserWarning`s.
   - *Fix:* Raised a clear `ValueError("Missing required column 'timestamp' in mobility points dataset.")` and passed `format="mixed"` to `pd.to_datetime()`.
