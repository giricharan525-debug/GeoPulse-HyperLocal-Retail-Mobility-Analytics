"""Page 3: Candidate Site Recommendations (UI/UX shell; scoring & overlap in Days 22-25)."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from ui_shared import (
    configure_page,
    get_dataset_status,
    render_card_header,
    render_kpi_cards,
    render_page_header,
    render_synthetic_banner,
)

configure_page("Site Recommendations", page_icon="🏬")

render_page_header(
    "Candidate Site Recommendations",
    "Transparent multi-factor site suitability ranking and store catchment overlap screening for Delhi retail hubs.",
    badge_text="Scheduled · Days 22–25",
)
render_synthetic_banner()

status = get_dataset_status()
if not status["candidate_sites"]["available"] or not status["stores"]["available"]:
    st.warning("Candidate site or existing store data is unavailable.")
    st.stop()

render_kpi_cards(
    [
        {
            "label": "Candidate Sites",
            "value": f"{status['candidate_sites']['rows']:,}",
            "pill_text": "Ready",
            "pill_tone": "blue",
            "caption": "candidate_sites.csv",
            "dot_color": "#2563EB",
        },
        {
            "label": "Existing Stores",
            "value": f"{status['stores']['rows']:,}",
            "pill_text": "Baseline",
            "pill_tone": "teal",
            "caption": "stores.csv",
            "dot_color": "#14B8A6",
        },
        {
            "label": "Zone Polygons",
            "value": f"{status['zones']['rows']:,}",
            "pill_text": "Validated",
            "pill_tone": "green",
            "caption": "zones.geojson",
            "dot_color": "#16A34A",
        },
        {
            "label": "Scoring Pipeline",
            "value": "Queued",
            "pill_text": "Days 22–25",
            "pill_tone": "gray",
            "caption": "UTM EPSG:32643",
            "dot_color": "#7C3AED",
        },
    ]
)

st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

with st.container(border=True):
    render_card_header(
        "Upcoming Days 22–25 Decision Modules",
        "Data schemas and UTM metric helpers are ready; scoring weights and overlap buffers arrive in Week 4.",
        pill_text="Week 4",
        pill_tone="amber",
    )
    col_a, col_b, col_c = st.columns(3, gap="medium")
    with col_a:
        st.markdown("**Day 22 · Trade-Area Buffers**")
        st.caption("500 m metric buffers in `EPSG:32643` around existing stores and candidate sites.")
    with col_b:
        st.markdown("**Day 23 · Suitability Scoring**")
        st.caption("Transparent weighted scoring combining zone demand, competitor distance, and coverage gaps.")
    with col_c:
        st.markdown("**Days 24–25 · Overlap & Shortlist**")
        st.caption("Cannibalization risk tiers (`Low` / `Medium` / `High`) and ranked site recommendations.")
