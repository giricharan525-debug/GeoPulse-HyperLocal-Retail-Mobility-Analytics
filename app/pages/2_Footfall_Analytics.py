"""Page 2: Hourly Footfall Analytics (Day 17 filters wired; KPIs & comparison charts in Days 18-19)."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from ui_shared import (
    apply_geopulse_filters,
    configure_page,
    load_base_geospatial_bundle,
    render_active_filter_bar,
    render_card_header,
    render_kpi_cards,
    render_page_header,
    render_sidebar_filters,
    render_synthetic_banner,
)

configure_page("Footfall Analytics", page_icon="📈")

render_page_header(
    "Hourly Footfall Analytics",
    "Temporal mobility patterns across Delhi study hubs connected to Zone Type, Date, and Hour filters.",
    badge_text="Day 17 · Filtered Demand",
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

render_kpi_cards(
    [
        {
            "label": "Filtered GPS Pings",
            "value": f"{filtered['matched_pings']:,}",
            "pill_text": "Matched slice",
            "pill_tone": "blue" if filtered["matched_pings"] > 0 else "gray",
            "caption": f"{filtered['zone_count']} zones",
            "dot_color": "#2563EB",
        },
        {
            "label": "Avg Daily Pings",
            "value": f"{filtered['avg_daily_pings']:,}",
            "pill_text": filtered["date_window_label"],
            "pill_tone": "teal" if filtered["matched_pings"] > 0 else "gray",
            "caption": "",
            "dot_color": "#14B8A6",
        },
        {
            "label": "Peak Hour (Filtered)",
            "value": filtered["peak_hour_label"],
            "pill_text": f"{filtered['peak_hour_pings']:,} pings",
            "pill_tone": "amber" if filtered["matched_pings"] > 0 else "gray",
            "caption": "within selection",
            "dot_color": "#D97706",
        },
        {
            "label": "Leading Zone",
            "value": filtered["top_zone_name"],
            "pill_text": f"{filtered['top_zone_pings']:,} pings",
            "pill_tone": "green" if filtered["matched_pings"] > 0 else "gray",
            "caption": filtered.get("top_zone_type", ""),
            "dot_color": "#16A34A",
        },
    ]
)

st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

with st.container(border=True):
    render_card_header(
        "Hourly Footfall Profile (Filtered)",
        "Cumulative synthetic GPS pings by hour of day for the active zone type, date, and hour selection",
        pill_text=filter_state["hour_label"],
        pill_tone="blue",
    )
    hourly_agg_df: pd.DataFrame = filtered["hourly_agg_df"]
    if hourly_agg_df.empty:
        st.info(
            "No hourly observations match the active filters (for example, a zero-traffic zone type). "
            "Adjust sidebar filters or click Reset to All Data."
        )
    else:
        hour_labels = [f"{int(h):02d}:00" for h in hourly_agg_df["hour"]]
        fig_hourly = go.Figure(
            go.Bar(
                x=hour_labels,
                y=hourly_agg_df["total_observations"],
                marker=dict(color="#2563EB", line=dict(width=0)),
                hovertemplate="Hour <b>%{x}</b><br>Pings: <b>%{y:,}</b><extra></extra>",
            )
        )
        fig_hourly.update_layout(
            height=300,
            margin=dict(l=8, r=12, t=8, b=8),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#64748B", size=11),
            xaxis=dict(showgrid=False, linecolor="#E2E8F0", type="category"),
            yaxis=dict(showgrid=True, gridcolor="#EEF2F7", zeroline=False, rangemode="tozero"),
            showlegend=False,
        )
        st.plotly_chart(fig_hourly, use_container_width=True, config={"displayModeBar": False})

st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

with st.container(border=True):
    render_card_header(
        "Upcoming Days 18–19 Deep-Dive Visuals",
        "Weekday/weekend curves, zone-vs-zone comparisons, and hour-by-zone heatmaps arrive next.",
        pill_text="Days 18–19",
        pill_tone="gray",
    )
    col_a, col_b = st.columns(2, gap="medium")
    with col_a:
        st.markdown("**Day 18 · Weekday vs. Weekend & Zone Comparisons**")
        st.caption("Comparative time-series curves across Delhi study zones and day-of-week splits.")
    with col_b:
        st.markdown("**Day 19 · Activity Heatmaps & Benchmarks**")
        st.caption("Hour-by-zone matrix and `EPSG:32643` observation density benchmarks.")
