# GeoPulse — Limitations, Caveats & Methodological Guardrails

> **Summary:** GeoPulse is an explainable geospatial decision-support prototype built on synthetic Delhi demo data. Every metric, map layer, and candidate score must be interpreted alongside the assumptions below.

---

## 1. Synthetic Demo Data Characteristics (`data/sample/`)

All files currently in `data/sample/` (`zones.geojson`, `mobility_points.csv`, `stores.csv`, `candidate_sites.csv`) are **simulated**, not empirical measurements:

- **Uniform Temporal Sampling:** Synthetic GPS observations (`60,000` pings from `100` anonymized devices over `2025-01-01` to `2025-01-30`) are sampled uniformly across hours `09:00–20:00` (`~2,000` pings/day, `~55` pings/hour/active zone). Because real urban footfall exhibits sharp morning/lunch/evening peaks and weekday–weekend differences, KPIs highlight when active hours are `"Nearly uniform"` (`+2.8%` peak lift in sample data) rather than claiming real rush-hour spikes.
- **Zero-Traffic Polygons Preserved Intentionally:** Only `Z001` (`Connaught Place Commercial Core`), `Z002` (`Karol Bagh Retail Market`), and `Z003` (`Lajpat Nagar Central Market`) receive synthetic GPS pings. Zones `Z004`–`Z008` (`Janpath Mixed Corridor`, `Rajendra Nagar Residential`, `Defence Colony Residential`, `Okhla Industrial Phase I`, `Naraina Industrial Area`) contain `0` pings and remain anchored across maps, tables, comparisons, and scoring (`footfall_level_score = 0.0`).
- **Zero Unmatched Points in Sample Baseline:** Every point in the synthetic baseline falls inside `Z001`–`Z003` (`0` unmatched points). When real messy GPS feeds are supplied, out-of-polygon pings are explicitly isolated in `unmatched_points.csv` rather than silently dropped.

---

## 2. Mobility Metric Interpretation Limits

- **GPS Observation != Verified Store Visit or Sale:** Point-in-polygon assignment (`assign_points_to_zones`) confirms only that a coordinate fell inside a zone boundary at a timestamp. It does **not** verify indoor dwell time, store entry, conversion, or revenue.
- **Raw Pings != Unique Visitors:** Observation counts (`60,000`) scale with sampling frequency (`20` pings/device/day). GeoPulse explicitly separates raw ping counts from deduplicated `unique_device_count` / `unique_devices` (`100` in sample data), and device IDs themselves are synthetic device tokens rather than confirmed individual shoppers.

---

## 3. Overlap Risk Proxy vs. Sales Cannibalization

- **Proximity Is an Estimated Proxy Only:** Metrics in [`src/geopulse/recommendation/overlap.py`](../src/geopulse/recommendation/overlap.py) (`nearest_own_store_m`, `500 m` catchment `own_buffer_overlap_pct`, `same_zone_own_stores`, and `High` / `Medium` / `Low` `overlap_risk_proxy`) measure geometric proximity and shared zoning in `EPSG:32643`.
- **Not Proven Lost Sales:** Measuring actual **sales cannibalization** requires post-opening store POS transactions, customer loyalty histories, or controlled before/after store experiments. GeoPulse never reports overlap indicators as proven revenue loss.
- **Format & Barrier Sensitivity:** Fixed illustrative thresholds (`< 300 m` High overlap, `300–600 m` Medium, `>= 600 m` Low) do not model retail format differences (e.g., high-frequency kiosks vs. destination stores) or urban street barriers (highways, rail lines, walk-time detours across Delhi neighborhoods). Straight-line Euclidean distance in `EPSG:32643` is used as a transparent first-pass proxy before street-network routing.

---

## 4. Suitability Scoring & Weighting Limits

- **Illustrative Default Weights:** Weights (`30%` zone suitability, `30%` footfall level, `20%` own-store distance, `10%` competitor context, `10%` rent cost) and threshold labels (`>= 65` strong, `50–65` watchlist, `< 50` deprioritize) are configurable starting points documented in [`SCORING_METHODOLOGY.md`](../SCORING_METHODOLOGY.md).
- **Not Empirically Calibrated:** Scores must not be presented as statistically validated forecasts of store profitability without backtesting against historical store openings and real financial outcomes.
- **Missing-Factor Handling:** In `"renormalize"` mode, missing inputs are excluded and remaining weights are rescaled while reporting `available_weight_pct` and `score_status` (`"Complete"`, `"Partial (Renormalized)"`, `"Low Coverage"`). If strict apples-to-apples completeness is required, switch to `"strict"` mode so incomplete candidates receive `"Incomplete / Needs Data"`.

---

## 5. Offline Tiles & Headless Capture Notes

- **Map Tile Network Requirement:** `1_Zone_Map.py` renders polygons, store circles, and candidate diamonds using OpenStreetMap raster tiles and Leaflet CDN assets over HTTPS (no API key required). In strictly air-gapped or proxy-blocked environments, tabular analytics, Plotly charts, and details tables continue to work while the Folium map tile background requires external HTTP access.
- **Live Server vs. Headless Testing:** Automated `pytest` coverage (`tests/test_dashboard_smoke.py`) exercises Streamlit UI state, filters, tables, and edge cases via `AppTest`, while full-page visual renders in [`docs/screenshots/`](screenshots/) were captured against a live local server using headless Chrome.
