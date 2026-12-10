"""Page 2: Hourly Footfall Analytics (Day 17–18 KPIs & hourly traffic chart; comparison views in Day 19)."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from ui_shared import (
    apply_geopulse_filters,
    build_hourly_traffic_figure,
    configure_page,
    load_base_geospatial_bundle,
    render_active_filter_bar,
    render_card_header,
    render_day18_kpi_row,
    render_page_header,
    render_sidebar_filters,
    render_synthetic_banner,
)

configure_page("Footfall Analytics", page_icon="📈")

render_page_header(
    "Hourly Footfall Analytics",
    "Temporal mobility patterns across Delhi study hubs connected to Zone Type, Date, and Hour filters.",
    badge_text="Day 18 · KPIs & Hourly Chart",
)
render_synthetic_banner()

bundle = load_base_geospatial_bundle()
if not bundle.get("ok") or not bundle.get("has_mobility"):
    msg = bundle.get("message", "Mobility dataset is unavailable.")
    st.warning(f"Mobility dataset is unavailable ({msg}).")
    st.stop()

filter_state = render_sidebar_filters(bundle, page_key="footfall")
filtered = apply_geopulse_filters(
    bundle,
    zone_types=filter_state["zone_types"],
    dates=filter_state["dates"],
    date_range=filter_state["date_range"],
    hours=filter_state["hours"],
    hour_range=filter_state["hour_range"],
)

render_active_filter_bar(filter_state, filtered)

kpis = filtered["kpis"]
render_day18_kpi_row(kpis)

st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

with st.container(border=True):
    render_card_header(
        "Hourly Footfall Profile (Filtered)",
        "Cumulative synthetic GPS pings by hour of day for the active zone type, date, and hour selection",
        pill_text=filter_state["hour_label"],
        pill_tone="blue",
    )
    hourly_series_df: pd.DataFrame = filtered["hourly_series_df"]
    if kpis["total_observations"] == 0 or hourly_series_df.empty:
        st.info(
            "No hourly observations match the active filters (for example, a zero-traffic zone type). "
            "Adjust sidebar filters or click Reset to All Data."
        )
    else:
        fig_hourly = build_hourly_traffic_figure(hourly_series_df, kpis)
        st.plotly_chart(fig_hourly, use_container_width=True, config={"displayModeBar": False})

st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

with st.container(border=True):
    render_card_header(
        "Upcoming Day 19 Zone Comparison Visuals",
        "Zone-vs-zone comparison charts, zone-type rankings, and activity heatmaps arrive next.",
        pill_text="Day 19",
        pill_tone="gray",
    )
    st.caption(
        "Day 18 focuses on dashboard KPIs (raw observations vs. distinct devices, zones covered, busiest zone, "
        "and peak hour) plus the hourly traffic chart; multi-zone comparison views arrive in Day 19."
    )
