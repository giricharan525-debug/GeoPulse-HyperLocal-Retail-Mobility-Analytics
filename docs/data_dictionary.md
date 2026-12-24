# GeoPulse — Data Dictionary

> **Data Notice:** All datasets in `data/raw/` and `data/sample/` are **synthetic** demo data covering Delhi (`Connaught Place`, `Karol Bagh`, `Lajpat Nagar`, and nearby comparison areas). They must not be interpreted as measured pedestrian counts or real store performance.

---

## 1. Input & Sample Datasets (`data/sample/`)

### 1.1 `zones.geojson` — Zoning Boundaries
Format: GeoJSON (`EPSG:4326`, WGS 84 polygons) | Rows: `8`

| Field | Type | Description | Constraints / Values |
| :--- | :--- | :--- | :--- |
| `zone_id` | `string` | Unique zone identifier | Required, unique (`Z001`–`Z008`) |
| `zone_name` | `string` | Human-readable zone name | Required |
| `zone_type` | `string` | Land-use category | `commercial`, `mixed-use`, `residential`, `industrial` |
| `area_name` | `string` | Neighbourhood/hub label | e.g., `Connaught Place`, `Karol Bagh`, `Lajpat Nagar` |
| `source_type` | `string` | Data provenance indicator | `"synthetic"` |
| `geometry` | `Polygon` | Zone boundary polygon in WGS 84 | Valid, non-empty, no interior polygon overlaps (touching borders allowed) |

---

### 1.2 `mobility_points.csv` — Synthetic GPS Mobility Pings
Format: CSV | Rows: `59,765` (`100` devices × `30` days × `15–19` weekday / `25–31` weekend pings/day, `RANDOM_SEED = 42`)

| Field | Type | Description | Constraints / Values |
| :--- | :--- | :--- | :--- |
| `point_id` | `string` | Unique GPS observation ID | Required, unique (`P00001`–`P60000`) |
| `device_id` | `string` | Anonymized synthetic device ID | `D001`–`D100` |
| `timestamp` | `datetime` | Observation timestamp (`YYYY-MM-DD HH:MM:SS`) | Parseable datetime (`2025-01-01` to `2025-01-30`) |
| `date` | `string` | Calendar date (`YYYY-MM-DD`) | `2025-01-01` to `2025-01-30` |
| `hour` | `integer` | Hour of day (24-hour clock) | `0–23` (synthetic sample spans `9–20`) |
| `latitude` | `float` | Latitude in decimal degrees (`EPSG:4326`) | `-90.0` to `90.0` |
| `longitude` | `float` | Longitude in decimal degrees (`EPSG:4326`) | `-180.0` to `180.0` |
| `source_type` | `string` | Data provenance indicator | `"synthetic"` |

> **Caveat:** One row equals one GPS observation ping, not a confirmed store visit or unique visitor count.

---

### 1.3 `stores.csv` — Existing Retail Outlets
Format: CSV | Rows: `150` (`50` per study hub)

| Field | Type | Description | Constraints / Values |
| :--- | :--- | :--- | :--- |
| `store_id` | `string` | Unique store identifier | Required, unique (`S001`–`S150`) |
| `store_name` | `string` | Store label | Required |
| `latitude` | `float` | Store latitude (`EPSG:4326`) | `-90.0` to `90.0` |
| `longitude` | `float` | Store longitude (`EPSG:4326`) | `-180.0` to `180.0` |
| `store_area` | `string` | Hub name around which store was generated | `Connaught Place`, `Karol Bagh`, `Lajpat Nagar` |
| `store_type` | `string` | Ownership classification for overlap analysis | `"own"` (`30` rows) or `"competitor"` (`120` rows) |
| `source_type` | `string` | Data provenance indicator | `"synthetic"` |

---

### 1.4 `candidate_sites.csv` — Proposed Store Locations
Format: CSV | Rows: `8`

| Field | Type | Description | Constraints / Values |
| :--- | :--- | :--- | :--- |
| `candidate_id` | `string` | Unique candidate site ID | Required, unique (`C001`–`C008`) |
| `candidate_name` | `string` | Descriptive site name | Required |
| `latitude` | `float` | Site latitude (`EPSG:4326`) | `-90.0` to `90.0` |
| `longitude` | `float` | Site longitude (`EPSG:4326`) | `-180.0` to `180.0` |
| `area_name` | `string` | Neighbourhood/hub label | Delhi hub/area name |
| `estimated_monthly_rent_inr` | `integer` | Synthetic monthly rent estimate (INR) | Positive integer (`> 0`) |
| `source_type` | `string` | Data provenance indicator | `"synthetic"` |

---

## 2. Raw Notebook Files (`data/raw/`, Untracked)
Generated directly in the original notebook column format from `notebooks/GeoPulse_Store_Dataset.ipynb`:
- `delhi_gps_data.csv`: `DeviceID`, `Latitude`, `Longitude`, `Timestamp`, `Date`, `Hour`
- `delhi_store_data.csv`: `Store_ID`, `Store_Name`, `Store_Latitude`, `Store_Longitude`, `Store_Area`

---

## 3. Pipeline Processed Outputs (`data/processed/`, Untracked)
Generated when running `python -m geopulse.pipeline` (`src/geopulse/pipeline.py`):

| Output File | Granularity | Key Fields |
| :--- | :--- | :--- |
| `points_with_zones.csv` | 1 row per GPS ping | Raw mobility columns + assigned `zone_id`, `zone_name`, `zone_type` (1-to-1 row deduplicated) |
| `unmatched_points.csv` | 1 row per outside ping | Same columns for points falling outside all polygons (`0` rows on sample baseline) |
| `zone_footfall_hourly.csv` | `(zone_id, date, hour)` | `zone_id`, `zone_name`, `zone_type`, `date`, `hour`, `observation_count`, `unique_device_count` |
| `daily_footfall.csv` | `(zone_id, date)` | `zone_id`, `zone_name`, `zone_type`, `date`, `daily_observations`, `active_hours`, `avg_hourly_observations` |
| `zone_summary.csv` | 1 row per zone (`8` rows) | `zone_id`, `zone_name`, `zone_type`, `area_km2`, `total_observations`, `active_days`, `avg_daily_observations`, `avg_hourly_observations`, `peak_hour`, `peak_hour_observations`, `observations_per_km2` |
| `zone_type_summary.csv` | 1 row per `zone_type` (`4` rows) | `zone_type`, `zones_in_catalog`, `zones_with_traffic`, `total_observations`, `share_of_observations_pct`, `avg_hourly_observations`, `peak_hour` |
| `candidate_recommendations.csv` | 1 row per candidate (`8` rows) | `rank`, `candidate_id`, `zone_id`, `*_score`, `*_contribution`, `total_score`, `available_weight_pct`, `missing_factors`, `score_status`, `nearest_own_store_m`, `competitors_within_500m`, `own_buffer_overlap_pct`, `same_zone_own_stores`, `overlap_risk_proxy`, `recommendation_label`, `recommendation_rationale`, `overlap_explanation` |
