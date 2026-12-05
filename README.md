# GeoPulse-HyperLocal-Retail-Mobility-Analytics
**GeoPulse – Hyper-Local Retail Mobility Analytics | Infotact Solutions Internship Project**

GeoPulse is a geospatial decision-support prototype that helps retailers explore commercial zones, hourly footfall patterns, and candidate store locations.

## Core Capabilities
- Commercial, residential, industrial, and mixed-use zone visualization
- Point-in-polygon assignment of mobility observations
- Hourly footfall aggregation and zone comparisons
- Existing-store and candidate-site mapping
- Explainable store suitability scoring with configurable weights
- Estimated proximity/shared-traffic risk indicators

## Data Notice
The repository demo data (covering **Delhi**: Connaught Place, Karol Bagh, and Lajpat Nagar) is **synthetic** unless a dataset is explicitly identified otherwise. Synthetic observations must not be interpreted as measured pedestrian traffic, unique visitors, or actual customer purchases.

## Project Structure
```text
geopulse/
├── README.md
├── LICENSE
├── .gitignore
├── pyproject.toml
├── requirements.txt
├── .env.example
├── PROJECT_SCOPE.md
├── PROJECT_NOTES.md
├── docs/
│   ├── GeoPulse_30_Day_Project_Roadmap.docx
│   ├── data_dictionary.md
│   ├── methodology.md
│   └── screenshots/
├── data/
│   ├── raw/
│   ├── processed/
│   └── sample/
├── notebooks/
│   ├── GeoPulse_Store_Dataset.ipynb
│   ├── 01_data_exploration.ipynb
│   ├── 02_zone_validation.ipynb
│   └── 03_footfall_analysis.ipynb
├── src/geopulse/
│   ├── __init__.py
│   ├── config.py
│   ├── data/
│   │   ├── prepare_datasets.py
│   │   ├── validate_data.py
│   │   └── load_data.py
│   ├── spatial/
│   │   ├── zone_detection.py
│   │   └── spatial_join.py
│   ├── analytics/
│   │   ├── footfall.py
│   │   ├── zone_summary.py
│   │   └── pipeline.py
│   ├── recommendation/
│   └── utils/
│       └── logging_config.py
├── app/
│   ├── streamlit_app.py
│   ├── ui_shared.py
│   └── pages/
│       ├── 1_Zone_Map.py
│       ├── 2_Footfall_Analytics.py
│       └── 3_Site_Recommendations.py
├── tests/
│   ├── test_data_validation.py
│   ├── test_spatial_join.py
│   ├── test_footfall.py
│   └── test_dashboard_smoke.py
└── outputs/
    ├── figures/
    └── reports/
        └── daily_completion_report.md
```

## Setup (Local Python Environment)
1. Create and activate a virtual environment (Python 3.11+):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
2. Install dependencies and the local `geopulse` package:
   ```powershell
   pip install -r requirements.txt
   pip install --no-deps -e .
   ```
3. Verify core imports:
   ```powershell
   python -c "import pandas, numpy, geopandas, shapely, streamlit, plotly, pydeck, folium, pytest, geopulse; print('Imports OK')"
   ```
4. Run data validation, the Week 2 pipeline, and the test suite:
   ```powershell
   python -m geopulse.data.validate_data
   python -m geopulse.analytics.pipeline
   pytest -v
   ```
5. Launch the Streamlit dashboard locally:
   ```powershell
   streamlit run app/streamlit_app.py
   ```

## Project Status
30-day development plan — **Days 1–16 completed** (Weeks 1 & 2 complete + Day 15 Streamlit skeleton + Day 16 Interactive Zone Map). See [PROJECT_SCOPE.md](PROJECT_SCOPE.md), [PROJECT_NOTES.md](PROJECT_NOTES.md), and [outputs/reports/daily_completion_report.md](outputs/reports/daily_completion_report.md) for details.
