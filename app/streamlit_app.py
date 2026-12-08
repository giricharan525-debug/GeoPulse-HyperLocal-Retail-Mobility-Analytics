"""GeoPulse Streamlit application entry point (Overview dashboard)."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from geopulse.spatial.zone_detection import get_zone_color
from ui_shared import (
    configure_page,
    load_overview_analytics,
    render_card_header,
    render_insight_list,
    render_kpi_cards,
    render_page_header,
    render_synthetic_banner,
)

configure_page("Overview", page_icon="📍")

render_page_header(
    "Overview",
    "Hyper-local retail mobility workspace across Delhi study hubs — synthetic ping coverage, zone demand, and spatial pipeline readiness.",
    badge_text="Delhi Pilot · Simulated Data",
)
render_synthetic_banner()

overview = load_overview_analytics()

if not overview["ok"]:
    st.error(
        f"Sample datasets could not be loaded ({overview['message']}). "
        "Generate them with `python -m geopulse.data.prepare_datasets` before exploring maps and analytics."
    )
    st.stop()

match_pct = (
    (overview["matched_pings"] / overview["total_pings"] * 100.0)
    if overview["total_pings"]
    else 0.0
)

render_kpi_cards(
    [
        {
            "label": "Total GPS Pings",
            "value": f"{overview['total_pings']:,}",
            "pill_text": f"{match_pct:.0f}% matched" if overview["has_mobility"] else "No pings",
            "pill_tone": "blue" if overview["has_mobility"] else "gray",
            "caption": "spatial join",
            "dot_color": "#2563EB",
        },
        {
            "label": "Existing Stores",
            "value": f"{overview['store_count']:,}",
            "pill_text": "3 hubs",
            "pill_tone": "teal",
            "caption": "Delhi sample",
            "dot_color": "#14B8A6",
        },
        {
            "label": "Candidate Sites",
            "value": f"{overview['candidate_count']:,}",
            "pill_text": "Days 22–25",
            "pill_tone": "gray",
            "caption": "scoring queued",
            "dot_color": "#7C3AED",
        },
        {
            "label": "Active Zones",
            "value": f"{overview['active_zone_count']} / {overview['zone_count']}",
            "pill_text": f"{overview['zone_count'] - overview['active_zone_count']} zero-traffic",
            "pill_tone": "green",
            "caption": "all preserved",
            "dot_color": "#16A34A",
        },
        {
            "label": "Avg Daily Pings",
            "value": f"{overview['avg_daily_pings']:,}",
            "pill_text": f"Peak {overview['peak_hour_label']}",
            "pill_tone": "amber",
            "caption": overview["date_window_label"],
            "dot_color": "#D97706",
        },
    ]
)

st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

trend_col, zone_col = st.columns([1.45, 1.0], gap="large")

with trend_col:
    with st.container(border=True):
        render_card_header(
            "Overall Mobility Trend",
            f"Daily matched GPS observations across {overview['date_window_label']}",
            pill_text="Daily Pings",
            pill_tone="blue",
        )
        daily_df: pd.DataFrame = overview["daily_df"]
        if daily_df.empty:
            st.info("No mobility observations available yet to plot the daily trend.")
        else:
            fig_trend = go.Figure()
            fig_trend.add_trace(
                go.Scatter(
                    x=pd.to_datetime(daily_df["date"]),
                    y=daily_df["daily_observations"],
                    mode="lines+markers",
                    name="Daily GPS Pings",
                    line=dict(color="#2563EB", width=2.5),
                    marker=dict(size=6, color="#2563EB", line=dict(width=1.5, color="#FFFFFF")),
                    fill="tozeroy",
                    fillcolor="rgba(37, 99, 235, 0.09)",
                    hovertemplate="%{x|%b %d, %Y}<br><b>%{y:,}</b> synthetic pings<extra></extra>",
                )
            )
            fig_trend.update_layout(
                height=300,
                margin=dict(l=8, r=12, t=8, b=8),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#64748B", size=11),
                xaxis=dict(showgrid=False, linecolor="#E2E8F0", tickformat="%b %d"),
                yaxis=dict(showgrid=True, gridcolor="#EEF2F7", zeroline=False),
                hovermode="x unified",
                showlegend=False,
            )
            st.plotly_chart(fig_trend, use_container_width=True, config={"displayModeBar": False})

with zone_col:
    with st.container(border=True):
        render_card_header(
            "Zone Demand Breakdown",
            "Matched synthetic observations across all 8 zones",
            pill_text="By Zone Type",
            pill_tone="teal",
        )
        zone_df: pd.DataFrame = overview["zone_summary_df"]
        if zone_df.empty:
            st.info("Zone summary is unavailable.")
        else:
            plot_zones = zone_df.sort_values(
                ["total_observations", "zone_id"], ascending=[True, False]
            ).copy()
            bar_colors = [get_zone_color(zt) for zt in plot_zones["zone_type"]]
            fig_zones = go.Figure(
                go.Bar(
                    x=plot_zones["total_observations"],
                    y=plot_zones["zone_name"],
                    orientation="h",
                    marker=dict(color=bar_colors, line=dict(width=0)),
                    customdata=plot_zones[["zone_type", "area_km2"]],
                    hovertemplate=(
                        "<b>%{y}</b> (%{customdata[0]})<br>"
                        "Pings: <b>%{x:,}</b><br>"
                        "Area: %{customdata[1]:.2f} km²<extra></extra>"
                    ),
                )
            )
            fig_zones.update_layout(
                height=300,
                margin=dict(l=8, r=16, t=8, b=8),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#64748B", size=11),
                xaxis=dict(showgrid=True, gridcolor="#EEF2F7", zeroline=False),
                yaxis=dict(showgrid=False, automargin=True),
                showlegend=False,
            )
            st.plotly_chart(fig_zones, use_container_width=True, config={"displayModeBar": False})

signals_col, nav_col = st.columns([1.3, 1.0], gap="large")

with signals_col:
    st.markdown(
        '<div style="font-size:15px;font-weight:700;color:#1E293B;margin:6px 0 8px;">Key Pipeline Signals</div>',
        unsafe_allow_html=True,
    )
    if overview["insights"]:
        render_insight_list(overview["insights"])
    else:
        st.info("Load mobility points alongside zones.geojson to compute spatial insights.")

with nav_col:
    st.markdown(
        '<div style="font-size:15px;font-weight:700;color:#1E293B;margin:6px 0 8px;">Workspace Modules</div>',
        unsafe_allow_html=True,
    )
    with st.container(border=True):
        render_card_header(
            "Explore GeoPulse Pages",
            "Jump to live maps or inspect upcoming Week 3–4 modules",
            pill_text="Day 16 Active",
            pill_tone="green",
        )
        st.page_link("pages/1_Zone_Map.py", label="Zone Map — Interactive Polygon Explorer (Live)", icon="🗺️")
        st.page_link("pages/2_Footfall_Analytics.py", label="Footfall Analytics — Filters & Hourly Curves (Days 17–19)", icon="📈")
        st.page_link("pages/3_Site_Recommendations.py", label="Site Recommendations — Suitability & Overlap (Days 22–25)", icon="🏬")
        st.caption(
            "All geometry, CRS reprojection (`EPSG:4326` ↔ `EPSG:32643`), spatial joins, "
            "and zone summaries are computed in `src/geopulse/`."
        )
