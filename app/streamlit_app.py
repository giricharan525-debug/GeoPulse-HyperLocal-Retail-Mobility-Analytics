"""GeoPulse Streamlit application entry point (Day 15 skeleton)."""

from __future__ import annotations

import streamlit as st

from ui_shared import configure_page, get_dataset_status, render_synthetic_banner

configure_page("Overview", page_icon="📍")

st.title("GeoPulse — Hyper-Local Retail Mobility Analytics")
st.subheader("Decision-Support Prototype for Commercial Zone Detection & Store Site Selection")
render_synthetic_banner()

st.markdown(
    """
    Welcome to **GeoPulse** (Day 15 Dashboard Skeleton). Use the **sidebar navigation**
    to switch between pages as Week 3–4 modules are built:

    1. **Zone Map** — Interactive commercial, mixed-use, residential, and industrial zone polygons *(Days 16–20)*.
    2. **Footfall Analytics** — Hourly and daily mobility trends, KPIs, and zone comparisons *(Days 17–19)*.
    3. **Site Recommendations** — Transparent suitability scoring and overlap risk proxies *(Days 22–25)*.
    """
)

st.markdown("### Sample Dataset Readiness (`data/sample/`)")
status = get_dataset_status()

if not status or all(not item["available"] for item in status.values()):
    st.error(
        "No sample datasets are currently loaded. Generate them with "
        "`python -m geopulse.data.prepare_datasets` before exploring maps and analytics."
    )
else:
    cols = st.columns(len(status))
    labels = {
        "zones": "Zone Polygons",
        "mobility_points": "Mobility GPS Pings",
        "stores": "Existing Stores",
        "candidate_sites": "Candidate Sites",
    }
    for col, (key, info) in zip(cols, status.items()):
        with col:
            if info["available"]:
                st.metric(labels.get(key, key), f"{info['rows']:,}")
                st.caption("Ready")
            else:
                st.metric(labels.get(key, key), "0")
                st.caption(f"Unavailable: {info['message']}")

st.divider()
st.caption("GeoPulse MVP v0.1.0 — Day 15 Dashboard Skeleton")
