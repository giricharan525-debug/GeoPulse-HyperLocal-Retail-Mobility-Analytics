# Day 5 Completion Report — Mobility GPS Data (`mobility_points.csv`)

**Goal for Day 5:** Prepare privacy-safe sample GPS observations with point ID, timestamp, latitude, and longitude, clearly labelled as synthetic.

---

## 1. What Was Done
- Reproduced the exact GPS mobility generator from `notebooks/GeoPulse_Store_Dataset.ipynb` (`seed = 42`) inside `src/geopulse/data/prepare_datasets.py`.
- Saved **both** layers cleanly:
  1. **Raw notebook format (`data/raw/delhi_gps_data.csv`):** `60,000` rows with original columns (`DeviceID`, `Latitude`, `Longitude`, `Timestamp`, `Date`, `Hour`) — kept untracked in Git per project rules.
  2. **Roadmap-aligned sample (`data/sample/mobility_points.csv`):** `60,000` rows formatted for the GeoPulse pipeline.

---

## 2. Dataset Overview (Easy Reference)

| Metric | Value | Meaning |
| :--- | :--- | :--- |
| **Total GPS observations** | `60,000` | Individual location pings across the 30-day period |
| **Unique simulated devices** | `100` (`D001`–`D100`) | Synthetic device IDs (`20` pings per device per day) |
| **Date range** | `2025-01-01` to `2025-01-30` | 30 continuous days |
| **Active hours** | `09:00` to `20:59` (hours `9–20`) | Daytime and evening shopping hours |
| **Missing values** | `0` | Clean dataset with no nulls |
| **Source label** | `source_type = "synthetic"` | Explicitly marked as simulated data |

### Columns in `data/sample/mobility_points.csv`
- `point_id` (`P00001`–`P60000`): Unique ID for every GPS observation.
- `device_id` (`D001`–`D100`): Anonymized synthetic device ID.
- `timestamp`, `date`, `hour`: When the observation occurred.
- `latitude`, `longitude`: WGS 84 (`EPSG:4326`) coordinates around the 3 Delhi markets.
- `source_type`: Always `"synthetic"`.

---

## 3. Spatial Coverage Check (Preview)
When tested against `data/sample/zones.geojson`:
- **Matched inside zones:** `60,000 / 60,000` (`100%`)
  - `Z003` (Lajpat Nagar Central Market): `20,120` points
  - `Z002` (Karol Bagh Retail Market): `20,000` points
  - `Z001` (Connaught Place Commercial Core): `19,880` points
- **Unmatched points:** `0`

> **Analytical Caveat:** Each row is a simulated GPS observation ping, **not** a verified store visit or purchase.
