# GeoPulse — Hyper-Local Retail Mobility Analytics

**GeoPulse** is an open-source geospatial decision-support prototype built with Python, GeoPandas, Shapely, Plotly, Folium, and Streamlit. It connects spatial zone polygons, GPS mobility observations, existing retail outlets, and candidate store locations into an explainable site-selection workflow.

> **Synthetic Data & Methodological Notice:**
> - All datasets in `data/sample/` (covering **Delhi**: Connaught Place, Karol Bagh, and Lajpat Nagar) are **synthetic/simulated** for prototyping—never present generated counts as measured city pedestrian volume or real store sales.
> - **Point-in-Polygon ≠ Store Visit:** GPS pings inside a zone reflect spatial observation density, not confirmed store entry or purchases.
> - **Overlap ≠ Sales Cannibalization:** Proximity and `500 m` buffer intersections with existing stores are explicitly labelled as **estimated overlap risk proxies**, not proven lost revenue.

---

## Problem & Solution

Retail expansion teams often rely on static census or neighborhood aggregates that miss how foot traffic shifts across hours of the day, and overlook whether a proposed outlet crowds the trade area of an existing brand store.

GeoPulse solves this with a transparent end-to-end geospatial workflow:
1. **Zone Mapping (`EPSG:4326`) & Area Calculation (`EPSG:32643`):** Validates `commercial`, `mixed-use`, `residential`, and `industrial` polygons, repairs invalid geometries, and computes accurate metric areas (`km²`).
2. **Point-in-Polygon Spatial Join:** Assigns `59,765` synthetic mobility GPS pings to zones 1-to-1 without boundary double-counting while retaining any unmatched observations for QA.
3. **Footfall Analytics & Multi-Zone Comparison:** Aggregates hourly/daily observation density and deduplicated device counts across bimodal lunch (`12:00–13:59`) and evening (`17:00–19:59`) peaks and weekday/weekend shifts, anchors all `8` zones (including low-traffic `Z008`), detects flat/uniform hourly slices, and compares 2+ zones side by side.
4. **Interactive Zone & Site Overlays:** Renders zone polygons alongside distinct layers for `150` existing stores (`30` own, `120` competitor) and `8` candidate sites (`C001`–`C008`), synchronized with Zone Type, Date, and Hour filters.
5. **Explainable Suitability Scoring & Overlap Proxies:** Scores candidate sites (`0–100`) across 5 configurable factors (`zone_suitability`, `footfall_level`, `own_store_distance`, `competitor_context`, `rent_cost`), tracks missing factors explicitly, calculates `EPSG:32643` brand overlap risk proxies, and ranks sites with plain-English rationales.

---

## Dashboard Screenshots (`docs/screenshots/`)

| Overview Dashboard (KPIs, Hourly & Daily Trends) | Interactive Zone Map + Store & Candidate Layers |
| :---: | :---: |
| ![Overview Dashboard](docs/screenshots/day21_overview_dashboard.png) | ![Interactive Zone Map](docs/screenshots/day21_zone_map_overlays.png) |

| Footfall Analytics & Multi-Zone Comparison | Candidate Site Recommendations & Breakdown |
| :---: | :---: |
| ![Footfall & Zone Comparison](docs/screenshots/day21_footfall_zone_comparison.png) | ![Site Recommendations](docs/screenshots/day28_site_recommendations.png) |

---

## Key Findings (Synthetic Delhi Demo Output)

> **Synthetic Data Label:** Findings below come from `python -m geopulse.pipeline` on the **simulated Delhi dataset** (`data/sample/`, `RANDOM_SEED = 42`) and illustrative default weights—not verified store visits, real revenue, or proven sales cannibalization.

- **Top-Ranked Site:** **`C004` — Karol Bagh Metro Plaza** (`Z002`, `commercial`) ranks **`#1` (`67.27 / 100`, `Review with Overlap Caution`)**, ahead of `#2 C002` (*CP Outer Ring Radial*, `66.38`) and `#3 C007` (*Janpath Corner Arcade*, `64.94`).
- **Why `C004` Ranks First:** Strong commercial zoning (`95.0/100`), high synthetic footfall (`89.88/100` from `13,803` pings in `Z002`), and competitive monthly rent (`79.59/100` at `₹225,000/mo` vs. `₹310,000–₹420,000/mo` in `Z001`) outscore `#2 C002` and `#3 C007` despite `40` nearby competitors within `500 m` (`0.0/100`) and `192.2 m` own-store distance (`19.22/100`).
- **What to Check Next:**
  1. `C004` carries a **`High` overlap risk proxy** (`192.2 m` to nearest own store and `81.4%` `500 m` buffer overlap), so verify store-format fit, street-network barriers/walk times, and POS/loyalty history before approving a second Karol Bagh location.
  2. Compare against **`C007` (`#3`, `64.94/100`, `Low` overlap proxy)** in mixed-use Janpath (`625.2 m` from nearest own store, `28.7%` buffer overlap, `0` competitors within `500 m`), which offers a much less saturated expansion option.
  3. **Weight Sensitivity (`±10 pp` renormalized):** Top-3 sites **do not** remain identical across all `±10 pp` factor weight shifts (`1/10` preserves exact top-3 order; `2/10` preserves the `{C004, C002, C007}` set, with `C004` staying top-3 in `9/10` perturbations), because boosting `own_store_distance` or `competitor_context` elevates `C007` and `C008` over crowded hubs ([sensitivity table](SCORING_METHODOLOGY.md#8-weight-sensitivity-check-10-percentage-points-renormalized)).

---

## Repository Architecture

```text
geopulse/
├── README.md
├── LICENSE
├── .gitignore
├── .env.example
├── .github/
│   └── workflows/ci.yml              # GitHub Actions pytest + validation CI
├── .streamlit/config.toml            # Light SaaS theme & Streamlit config
├── pyproject.toml                    # Package metadata (`src/` layout) & pytest settings
├── requirements.txt                  # Core geospatial, dashboard, and test dependencies
├── PROJECT_SCOPE.md                  # MVP problem statement, scope, and milestone checklist
├── PROJECT_NOTES.md                  # Synthetic data, privacy, CRS, and proxy guardrails
├── SCORING_METHODOLOGY.md            # 0–100 normalization, missing-factor rules & thresholds
├── docs/
│   ├── GeoPulse_30_Day_Project_Roadmap.docx
│   ├── architecture.md               # End-to-end data flow, CRS discipline & UI caching
│   ├── data_dictionary.md            # Input/sample schemas & processed pipeline outputs
│   ├── methodology.md                # Spatial join, aggregation, KPI & comparison methods
│   ├── limitations.md                # Synthetic sampling, proxy & barrier caveats
│   └── screenshots/                  # Captured dashboard screenshots
├── data/
│   ├── raw/                          # Untracked raw/generated CSVs
│   ├── processed/                    # Untracked pipeline CSV exports
│   └── sample/                       # Committed synthetic Delhi demo datasets
│       ├── zones.geojson
│       ├── mobility_points.csv
│       ├── stores.csv
│       └── candidate_sites.csv
├── notebooks/
│   ├── GeoPulse_Store_Dataset.ipynb  # Original synthetic Delhi generator notebook
│   ├── 01_data_exploration.ipynb
│   ├── 02_zone_validation.ipynb
│   └── 03_footfall_analysis.ipynb
├── src/geopulse/
│   ├── __init__.py                   # Package metadata & lazy `run_geopulse_pipeline` export
│   ├── config.py                     # Paths, CRS (`EPSG:4326` / `EPSG:32643`), weights
│   ├── pipeline.py                   # Full end-to-end CLI & Python orchestrator
│   ├── data/                         # `prepare_datasets.py`, `validate_data.py`, `load_data.py`
│   ├── spatial/                      # `zone_detection.py`, `spatial_join.py`
│   ├── analytics/                    # `footfall.py`, `zone_summary.py`, `pipeline.py`
│   ├── recommendation/               # `scoring.py`, `overlap.py`, `ranking.py`
│   └── utils/                        # `logging_config.py`
├── app/
│   ├── streamlit_app.py              # Overview page (KPIs, hourly/daily charts, signals)
│   ├── ui_shared.py                  # SaaS CSS theme, cached data bundle, shared charts
│   └── pages/
│       ├── 1_Zone_Map.py             # Folium EPSG:4326 map + store & candidate overlays
│       ├── 2_Footfall_Analytics.py   # Filtered hourly demand + multi-zone comparison
│       └── 3_Site_Recommendations.py # Configurable weights, ranked shortlist & breakdown
├── tests/
│   ├── test_data_validation.py
│   ├── test_spatial_join.py
│   ├── test_footfall.py
│   ├── test_scoring.py
│   ├── test_overlap.py
│   ├── test_end_to_end.py
│   ├── test_edge_cases.py
│   └── test_dashboard_smoke.py
└── outputs/
    ├── figures/
    └── reports/                      # Development & edge-case test reports
```

---

## Quickstart (Fresh Local Environment)

1. **Create and activate a virtual environment (Python 3.11+):**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
   *(On macOS/Linux: `python3 -m venv .venv && source .venv/bin/activate`)*

2. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```
   *(You can launch the Streamlit dashboard immediately after this step. To also run `python -m geopulse...` CLI modules from outside `pytest`, install the editable package: `pip install --no-deps -e .`)*

3. **Run data validation & the end-to-end pipeline:**
   ```powershell
   python -m geopulse.data.validate_data
   python -m geopulse.pipeline
   ```
   Outputs (`points_with_zones.csv`, `zone_footfall_hourly.csv`, `daily_footfall.csv`, `zone_summary.csv`, `zone_type_summary.csv`, `candidate_recommendations.csv`) are saved to `data/processed/`.

4. **Run automated checks & test suite:**
   ```powershell
   python -m compileall -q app src/geopulse
   pytest -v
   ```

5. **Launch the Streamlit dashboard locally:**
   ```powershell
   streamlit run app/streamlit_app.py
   ```
   Open **http://localhost:8501** in your browser and switch across **Overview**, **Zone Map**, **Footfall Analytics**, and **Site Recommendations**.

---

## Deployment (Streamlit Community Cloud & Headless Hosts)

GeoPulse is packaged for zero-secret cloud or clean virtual-environment deployment using `requirements.txt`, `.streamlit/config.toml`, and committed `data/sample/` demo files:

- **Streamlit Community Cloud:** Point **Main file path** to `app/streamlit_app.py` with Python `3.11`–`3.13`; no external API keys or OS `packages.txt` libraries are required.
- **Headless Server Startup:**
  ```bash
  pip install -r requirements.txt
  streamlit run app/streamlit_app.py --server.headless true --server.port 8501 --server.address 0.0.0.0
  ```
- See [docs/deployment.md](docs/deployment.md) for the complete deployment checklist, secret/data hygiene rules, and health-check steps.

---

## Documentation Index

- [PROJECT_SCOPE.md](PROJECT_SCOPE.md) — Problem statement, target users, MVP scope, and milestone checklist
- [PROJECT_NOTES.md](PROJECT_NOTES.md) — Privacy, synthetic-data, CRS, and proxy guardrails
- [SCORING_METHODOLOGY.md](SCORING_METHODOLOGY.md) — Suitability factors, `0–100` normalization, missing-factor handling, and recommendation thresholds
- [docs/architecture.md](docs/architecture.md) — Data pipeline, CRS separation, module layout, and Streamlit caching design
- [docs/data_dictionary.md](docs/data_dictionary.md) — Sample input schemas and processed CSV output columns
- [docs/methodology.md](docs/methodology.md) — Spatial validation, 1-to-1 spatial join, hourly aggregation, and baseline findings
- [docs/limitations.md](docs/limitations.md) — Synthetic sampling nuances, proxy caveats, and technical limits
- [docs/deployment.md](docs/deployment.md) — Streamlit Cloud & clean-venv deployment checklist
- [outputs/reports/day_27_edge_case_test_report.md](outputs/reports/day_27_edge_case_test_report.md) — Edge-case test matrix and bug fixes
- [outputs/reports/v1_0_0_release_audit.md](outputs/reports/v1_0_0_release_audit.md) — Release deliverable checklist and `v1.0.0` audit

## Project Status
**GeoPulse `v1.0.0` Released** — Data ingestion and validation, `EPSG:4326` / `EPSG:32643` spatial processing, hourly/daily footfall analytics, 4-page interactive Streamlit dashboard (Overview, Zone Map + overlays, Footfall & Zone Comparison, Site Recommendations), `0–100` suitability scoring, overlap risk proxy indicators, `53` passing `pytest` checks, GitHub Actions CI, and complete documentation/deployment prep.
