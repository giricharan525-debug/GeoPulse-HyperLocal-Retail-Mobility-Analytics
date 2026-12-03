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
| `geometry` | `Polygon` | Zone boundary polygon in WGS 84 | Valid, non-empty, non-overlapping |

---

### 1.2 `mobility_points.csv` — Synthetic GPS Mobility Pings
Format: CSV | Rows: `60,000` (`100` devices × `30` days × `20` pings/day)

| Field | Type | Description | Constraints / Values |
| :--- | :--- | :--- | :--- |
| `point_id` | `string` | Unique GPS observation ID | Required, unique (`P00001`–`P60000`) |
| `device_id` | `string` | Anonymized synthetic device ID | `D001`–`D100` |
| `timestamp` | `datetime` | Observation timestamp (`YYYY-MM-DD HH:MM:SS`) | Parseable datetime (`2025-01-01` to `2025-01-30`) |
| `date` | `string` | Calendar date (`YYYY-MM-DD`) | `2025-01-01` to `2025-01-30` |
| `hour` | `integer` | Hour of day (24-hour clock) | `0–23` (synthetic data spans `9–20`) |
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

## 3. Downstream Processed Tables (Weeks 2 & 4)
- **`zone_footfall_hourly`:** `zone_id`, `date`, `hour`, `observation_count` (and optional `unique_device_count`)
- **`site_scores`:** `candidate_id`, normalized factor scores (`0–100`), `total_score`, and `overlap_risk_indicator` (labelled as an estimated proximity proxy)
