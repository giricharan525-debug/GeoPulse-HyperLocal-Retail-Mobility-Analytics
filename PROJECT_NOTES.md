# GeoPulse — Project Notes & Methodological Guardrails

Keep these rules visible across all code, documentation, charts, and dashboard views:

1. **Synthetic Data Labelling:**
   - Start with synthetic GPS observations and sample polygons when licensed, privacy-safe real mobility data is unavailable.
   - Clearly label all synthetic/simulated data in the dashboard, README, charts, and screenshots. Never present generated numbers as real city statistics.

2. **Privacy & Security:**
   - Do not collect, store, or expose personally identifiable location histories.
   - Never commit `.env` files, API keys, credentials, private GPS logs, or virtual environments (`.venv/`).

3. **Analytical Caveats:**
   - **Point-in-Polygon != Store Visit:** Assigning a GPS point to a zone means the observation fell within that boundary; it does not prove a person entered a store or made a purchase.
   - **Observations != Unique Visitors:** Footfall counts represent GPS observation pings unless an explicit device-deduplication method is applied and documented.
   - **Overlap != Proven Sales Cannibalization:** Proximity or shared-zone traffic overlap with existing stores is a **risk proxy/indicator**, not verified lost sales (which would require transaction/customer data).
   - **Illustrative Weights:** Suitability weights are transparent and configurable for decision support; do not describe rankings as scientifically validated without empirical outcome testing.

4. **Geospatial & Data Engineering Standards:**
   - Use **WGS 84 (`EPSG:4326`)** for storing/displaying latitude and longitude.
   - Reproject to a local projected CRS (**`EPSG:32643`**, UTM Zone 43N for Delhi) before computing distances, buffers, or polygon areas.
   - Validate geometries, timestamps, missing values, duplicates, and out-of-range coordinates (`lat` in `[-90, 90]`, `lon` in `[-180, 180]`).
   - Keep `data/raw/`, `data/processed/`, and `data/sample/` strictly separated.

5. **Simplicity First:**
   - Build the core workflow with Python, Pandas, GeoPandas, Shapely, Streamlit, and Plotly before introducing PostGIS, FastAPI, React, PySpark, or Snowflake.

