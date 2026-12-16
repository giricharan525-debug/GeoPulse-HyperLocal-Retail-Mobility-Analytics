"""GeoPulse Streamlit application entry point (Overview dashboard + Day 18 KPIs & hourly chart)."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ui_shared import (
    apply_geopulse_filters,
    build_hourly_traffic_figure,
    configure_page,
    load_base_geospatial_bundle,
    render_active_filter_bar,
    render_card_header,
    render_day18_kpi_row,
    render_insight_list,
    render_page_header,
    render_sidebar_filters,
    render_synthetic_banner,
)

configure_page("Overview", page_icon="📍")

render_page_header(
    "Overview",
    "Hyper-local retail mobility workspace across Delhi study hubs — KPI overview, hourly demand patterns, and spatial pipeline readiness.",
    badge_text="Delhi Pilot · End-to-End MVP",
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

kpis = overview["kpis"]
render_day18_kpi_row(kpis)

st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

hourly_col, daily_col = st.columns([1.45, 1.0], gap="large")

with hourly_col:
    with st.container(border=True):
        if kpis["total_observations"] == 0:
            hourly_pill, hourly_tone = "No traffic", "gray"
        elif kpis["hourly_is_flat"]:
            hourly_pill, hourly_tone = "Flat / Tied", "blue"
        elif kpis["hourly_is_near_uniform"]:
            hourly_pill, hourly_tone = "Nearly uniform", "amber"
        else:
            hourly_pill, hourly_tone = f"Peak {kpis['peak_hour_label']}", "green"

        render_card_header(
            "Hourly Traffic Distribution",
            f"Raw GPS observations by hour ({filter_state['hour_label']}) — peak hours highlighted in amber, quiet hours in gray",
            pill_text=hourly_pill,
            pill_tone=hourly_tone,
        )
        hourly_series_df: pd.DataFrame = overview["hourly_series_df"]
        if kpis["total_observations"] == 0 or hourly_series_df.empty:
            st.info(
                "No hourly observations match the active zone type, date, and hour filters. "
                "Zero-traffic zones remain preserved; adjust filters or reset to inspect traffic."
            )
        else:
            fig_hourly = build_hourly_traffic_figure(hourly_series_df, kpis)
            st.plotly_chart(fig_hourly, width="stretch", config={"displayModeBar": False})
            if kpis["hourly_is_flat"]:
                st.caption("All observed hours in this slice have identical ping counts (flat distribution).")
            elif kpis["hourly_is_near_uniform"]:
                st.caption(
                    f"Active hours are nearly uniform (CV {kpis['hourly_cv_pct']:.1f}%, peak "
                    f"+{kpis['hourly_peak_lift_pct']:.1f}% above active-hour mean); quiet hours show 0 pings."
                )

with daily_col:
    with st.container(border=True):
        render_card_header(
            "Daily Mobility Trend",
            f"Daily matched GPS observations across {overview['date_window_label']}",
            pill_text=f"Avg {overview['avg_daily_pings']:,}/day",
            pill_tone="blue" if overview["matched_pings"] > 0 else "gray",
        )
        daily_df: pd.DataFrame = overview["daily_df"]
        if daily_df.empty:
            st.info(
                "No daily mobility observations match the current zone type, date, and hour filters."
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
            max_daily = float(daily_df["daily_observations"].max())
            min_daily = float(daily_df["daily_observations"].min())
            fig_trend.update_layout(
                height=310,
                margin=dict(l=8, r=12, t=12, b=8),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#64748B", size=11),
                xaxis=dict(showgrid=False, linecolor="#E2E8F0", type="category"),
                yaxis=dict(
                    showgrid=True,
                    gridcolor="#EEF2F7",
                    zeroline=False,
                    range=[0, max(max_daily * 1.18, 10)],
                ),
                hovermode="x unified",
                showlegend=False,
            )
            st.plotly_chart(fig_trend, width="stretch", config={"displayModeBar": False})
            if len(daily_df) > 1 and min_daily == max_daily:
                st.caption(
                    f"Uniform synthetic daily sampling ({int(max_daily):,} pings/day across {len(daily_df)} days)."
                )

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
            f"Catalog: {overview['store_count']:,} existing stores · {overview['candidate_count']:,} candidate sites",
            pill_text="All Pages Live",
            pill_tone="green",
        )
        st.page_link("pages/1_Zone_Map.py", label="Zone Map — Polygons, Stores & Candidates", icon="🗺️")
        st.page_link("pages/2_Footfall_Analytics.py", label="Footfall Analytics — Hourly & Zone Comparison", icon="📈")
        st.page_link("pages/3_Site_Recommendations.py", label="Site Recommendations — Ranked Shortlist & Overlap", icon="🏬")
        st.caption(
            "KPI metrics distinguish raw observation pings from distinct anonymized devices and "
            "are computed in `src/geopulse/` (`EPSG:4326` ↔ `EPSG:32643`)."
        )
