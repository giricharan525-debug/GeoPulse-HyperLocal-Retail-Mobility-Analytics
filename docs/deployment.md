# GeoPulse — Deployment & Packaging Guide (Day 29)

> **Data Guardrail:** Any deployed instance using `data/sample/` serves **synthetic Delhi demo data**. Ensure synthetic-data notices stay enabled in the UI (`app/ui_shared.py`), and never commit `.env`, `.venv/`, `.streamlit/secrets.toml`, or private raw GPS files (`data/raw/*`).

---

## 1. Pre-Deployment Packaging & Config Checklist

- **`requirements.txt`:** Declares bounded PyPI dependencies (`pandas`, `numpy`, `geopandas`, `shapely`, `pyproj`, `streamlit`, `plotly`, `folium`, `streamlit-folium`, `python-dotenv`, `pytest`) compatible with Python `3.11–3.13`. Because `geopandas>=1.0.0` ships self-contained `pyogrio` wheels, no OS-level `packages.txt` / `libgdal-dev` installation is needed on standard Linux hosts.
- **`.streamlit/config.toml`:** Sets light SaaS styling (`#2563EB` primary accent, `#F8FAFC` background), disables telemetry (`gatherUsageStats = false`), and enables XSRF protection (`enableXsrfProtection = true`).
- **`src/` Import Safety Without Editable Install:** Every entry point (`app/streamlit_app.py` and `app/pages/1_Zone_Map.py`..`3_Site_Recommendations.py`) imports `ui_shared` first, injecting `src/` onto `sys.path` automatically even in cloud runners that run `pip install -r requirements.txt` without `pip install -e .`.
- **`.gitignore` Secret & Data Protection:** Ignores `.venv/`, `venv/`, `.env`, `.env.*` (keeping `.env.example`), `.streamlit/secrets.toml`, `*.pem`, `*.key`, `data/raw/*`, and `data/processed/*` while preserving `data/sample/*`.

---

## 2. Option A — Streamlit Community Cloud Deployment

1. Push the branch you want to deploy (e.g., `main` or `giricharan525-debug`) to GitHub.
2. Sign in to [share.streamlit.io](https://share.streamlit.io/) and click **Create app** → **Deploy a public app from GitHub**.
3. Configure deployment settings:
   - **Repository:** `giricharan525-debug/GeoPulse-HyperLocal-Retail-Mobility-Analytics`
   - **Branch:** target branch
   - **Main file path:** `app/streamlit_app.py`
   - **Python version (Advanced settings):** `3.11` or `3.12` (recommended for Streamlit Cloud)
4. Click **Deploy!** — Streamlit Cloud installs `requirements.txt`, loads `data/sample/`, and renders all 4 pages with zero API keys required.

---

## 3. Option B — Clean Linux / Local Headless Deployment

```bash
git clone https://github.com/giricharan525-debug/GeoPulse-HyperLocal-Retail-Mobility-Analytics.git
cd GeoPulse-HyperLocal-Retail-Mobility-Analytics

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# Optional for CLI usage (`python -m geopulse.pipeline`):
pip install --no-deps -e .

# Verify headless startup
streamlit run app/streamlit_app.py --server.headless true --server.port 8501 --server.address 0.0.0.0
```

Probe health endpoint: `curl -f http://127.0.0.1:8501/_stcore/health` (expected response: `ok`).

---

## 4. Environment Overrides (Optional)

Copy `.env.example` to `.env` locally (never commit `.env`) or configure secrets/env vars in your hosting platform to override CRS or data directory paths (`GEOPULSE_DATA_DIR`, `GEOPULSE_CRS_GEO`, `GEOPULSE_CRS_PROJECTED`).
