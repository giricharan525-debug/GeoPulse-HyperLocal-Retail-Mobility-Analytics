"""GeoPulse Streamlit application entry point (Overview dashboard + Day 17 filters)."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from geopulse.spatial.zone_detection import get_zone_color
from ui_shared import (
    apply_geopulse_filters,
    configure_page,
    load_base_geospatial_bundle,
    render_active_filter_bar,
    render_card_header,
    render_insight_list,
    render_kpi_cards,
    render_page_header,
    render_sidebar_filters,
    render_synthetic_banner,
)

configure_page("Overview", page_icon="📍")

render_page_header(
    "Overview",
    "Hyper-local retail mobility workspace across Delhi study hubs — synthetic ping coverage, zone demand, and spatial pipeline readiness.",
    badge_text="Delhi Pilot · Day 17 Filters",
)
render_synthetic_banner()

bundle = load_base_geospatial_bundle()
if not bundle.get("ok"):
    st.error(
        f"Sample datasets could not be loaded ({bundle.get('message', 'Unknown error')}). "
        "Generate them with `python -m geopulse.data.prepare_datasets` before exploring maps and analytics."
    )
    st.stop()

filter_state = render_sidebar_filters(bundle, page_key="overview")
overview = apply_geopulse_filters(
    bundle,
    zone_types=filter_state["zone_types"],
    dates=filter_state["dates"],
    date_range=filter_state["date_range"],
    hours=filter_state["hours"],
    hour_range=filter_state["hour_range"],
)

render_active_filter_bar(filter_state, overview)

total_matched_all = int(bundle["join_summary"]["matched_points"])
share_pct = (overview["matched_pings"] / total_matched_all * 100.0) if total_matched_all else 0.0

render_kpi_cards(
    [
        {
            "label": "Matched GPS Pings",
            "value": f"{overview['matched_pings']:,}",
            "pill_text": f"{share_pct:.0f}% of total" if overview["has_mobility"] else "No pings",
            "pill_tone": "blue" if overview["matched_pings"] > 0 else "gray",
            "caption": "filtered slice",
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
            "label": "Active / Selected Zones",
            "value": f"{overview['active_zone_count']} / {overview['zone_count']}",
            "pill_text": f"{max(overview['zone_count'] - overview['active_zone_count'], 0)} zero-traffic",
            "pill_tone": "green" if overview["zone_count"] > 0 else "gray",
            "caption": "preserved",
            "dot_color": "#16A34A",
        },
        {
            "label": "Avg Daily Pings",
            "value": f"{overview['avg_daily_pings']:,}",
            "pill_text": f"Peak {overview['peak_hour_label']}",
            "pill_tone": "amber" if overview["matched_pings"] > 0 else "gray",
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
            pill_text="Filtered Daily Pings",
            pill_tone="blue",
        )
        daily_df: pd.DataFrame = overview["daily_df"]
        if daily_df.empty:
            st.info(
                "No mobility observations match the current zone type, date, and hour filters. "
                "Adjust sidebar filters or click Reset to All Data."
            )
        else:
            fig_trend = go.Figure()
            fig_trend.add_trace(
                go.Scatter(
                    x=daily_df["date"].astype(str),
                    y=daily_df["daily_observations"],
                    mode="lines+markers",
                    name="Daily GPS Pings",
                    line=dict(color="#2563EB", width=2.5),
                    marker=dict(size=7, color="#2563EB", line=dict(width=1.5, color="#FFFFFF")),
                    fill="tozeroy",
                    fillcolor="rgba(37, 99, 235, 0.09)",
                    hovertemplate="%{x}<br><b>%{y:,}</b> synthetic pings<extra></extra>",
                )
            )
            fig_trend.update_layout(
                height=300,
                margin=dict(l=8, r=12, t=8, b=8),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#64748B", size=11),
                xaxis=dict(showgrid=False, linecolor="#E2E8F0", type="category"),
                yaxis=dict(showgrid=True, gridcolor="#EEF2F7", zeroline=False),
                hovermode="x unified",
                showlegend=False,
            )
            st.plotly_chart(fig_trend, use_container_width=True, config={"displayModeBar": False})

with zone_col:
    with st.container(border=True):
        render_card_header(
            "Zone Demand Breakdown",
            f"Matched synthetic observations across {overview['zone_count']} selected zones",
            pill_text="By Zone Type",
            pill_tone="teal",
        )
        zone_df: pd.DataFrame = overview["zone_summary_df"]
        if zone_df.empty:
            st.info("No zone polygons match the selected Zone Type filter.")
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
            "Active sidebar filters stay synced across Overview, Zone Map, and Footfall Analytics",
            pill_text="Day 17 Active",
            pill_tone="green",
        )
        st.page_link("pages/1_Zone_Map.py", label="Zone Map — Interactive Polygon Explorer (Live)", icon="🗺️")
        st.page_link("pages/2_Footfall_Analytics.py", label="Footfall Analytics — Filtered Demand Profile", icon="📈")
        st.page_link("pages/3_Site_Recommendations.py", label="Site Recommendations — Suitability & Overlap (Days 22–25)", icon="🏬")
        st.caption(
            "All geometry, CRS reprojection (`EPSG:4326` ↔ `EPSG:32643`), spatial joins, "
            "filtering, and zone summaries are computed in `src/geopulse/`."
        )
