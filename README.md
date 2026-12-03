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
├── requirements.txt
├── .env.example
├── PROJECT_SCOPE.md
├── PROJECT_NOTES.md
├── GeoPulse_30_Day_Project_Roadmap.docx
├── docs/
│   ├── data_dictionary.md
│   └── screenshots/
├── data/
│   ├── raw/
│   ├── processed/
│   └── sample/
├── notebooks/
│   ├── GeoPulse_Store_Dataset.ipynb
│   ├── 01_data_exploration.ipynb
│   └── 02_zone_validation.ipynb
├── src/geopulse/
│   ├── __init__.py
│   ├── config.py
│   ├── data/
│   │   ├── prepare_datasets.py
│   │   ├── validate_data.py
│   │   └── load_data.py
│   ├── spatial/
│   ├── analytics/
│   ├── recommendation/
│   └── utils/
│       └── logging_config.py
├── app/
│   └── pages/
├── tests/
│   └── test_data_validation.py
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
2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
3. Verify core imports:
   ```powershell
   python -c "import pandas, numpy, geopandas, shapely, streamlit, plotly, pydeck, folium, pytest; print('Imports OK')"
   ```

## Project Status
30-day development plan — **Days 1–8 completed** (Week 1 data foundation & QA complete; Week 2 geospatial loading ready). See [PROJECT_SCOPE.md](PROJECT_SCOPE.md), [PROJECT_NOTES.md](PROJECT_NOTES.md), and [outputs/reports/daily_completion_report.md](outputs/reports/daily_completion_report.md) for details.
