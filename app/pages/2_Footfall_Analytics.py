"""Page 2: Hourly Footfall Analytics (UI/UX shell; interactive filters & KPIs in Days 17-19)."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from ui_shared import (
    configure_page,
    load_overview_analytics,
    render_card_header,
    render_kpi_cards,
    render_page_header,
    render_synthetic_banner,
)

configure_page("Footfall Analytics", page_icon="📈")

render_page_header(
    "Hourly Footfall Analytics",
    "Temporal mobility patterns, zone-type comparisons, and peak-hour distributions across Delhi study hubs.",
    badge_text="Scheduled · Days 17–19",
)
render_synthetic_banner()

overview = load_overview_analytics()

if not overview["ok"] or not overview.get("has_mobility", False):
    msg = overview.get("message", "Mobility dataset is unavailable.")
    st.warning(f"Mobility dataset is unavailable ({msg}).")
    st.stop()

render_kpi_cards(
    [
        {
            "label": "Total Mobility Pings",
            "value": f"{overview['total_pings']:,}",
            "pill_text": "Ready",
            "pill_tone": "blue",
            "caption": "Delhi GPS dataset",
            "dot_color": "#2563EB",
        },
        {
            "label": "Avg Daily Pings",
            "value": f"{overview['avg_daily_pings']:,}",
            "pill_text": overview["date_window_label"],
            "pill_tone": "teal",
            "caption": "",
            "dot_color": "#14B8A6",
        },
        {
            "label": "Aggregate Peak Hour",
            "value": overview["peak_hour_label"],
            "pill_text": f"{overview['peak_hour_pings']:,} pings",
            "pill_tone": "amber",
            "caption": "across sample",
            "dot_color": "#D97706",
        },
        {
            "label": "Leading Zone",
            "value": overview["top_zone_name"],
            "pill_text": f"{overview['top_zone_pings']:,} pings",
            "pill_tone": "green",
            "caption": overview.get("top_zone_type", ""),
            "dot_color": "#16A34A",
        },
    ]
)

st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

with st.container(border=True):
    render_card_header(
        "Upcoming Days 17–19 Controls & Visuals",
        "Core aggregation functions are already live in geopulse.analytics; interactive controls arrive next.",
        pill_text="Next Up",
        pill_tone="blue",
    )
    col_a, col_b, col_c = st.columns(3, gap="medium")
    with col_a:
        st.markdown("**Day 17 · Filters & KPIs**")
        st.caption("Zone selector, date window picker, hour-of-day range slider, and dynamic KPI cards.")
    with col_b:
        st.markdown("**Day 18 · Hourly & Daily Charts**")
        st.caption("Interactive hourly footfall curve, weekday vs. weekend split, and zone comparison bar charts.")
    with col_c:
        st.markdown("**Day 19 · Heatmaps & Benchmarks**")
        st.caption("Hour-by-zone activity matrix and zone-type density comparisons (`EPSG:32643`).")
