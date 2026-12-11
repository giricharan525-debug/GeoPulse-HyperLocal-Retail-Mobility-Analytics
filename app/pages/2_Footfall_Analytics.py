"""Page 2: Hourly Footfall Analytics & Multi-Zone Comparison (Days 17–19)."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from geopulse.analytics.zone_summary import compare_zones
from ui_shared import (
    apply_geopulse_filters,
    build_hourly_traffic_figure,
    build_zone_comparison_daily_figure,
    build_zone_comparison_hourly_figure,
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
    "Footfall Analytics & Zone Comparison",
    "Hourly demand distribution and side-by-side zone comparison across Delhi study hubs connected to Zone Type, Date, and Hour filters.",
    badge_text="Day 19 · Zone Comparison",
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
        "Aggregate Hourly Footfall Profile (Filtered)",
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

st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)

with st.container(border=True):
    render_card_header(
        "Zone Comparison (Day 19)",
        "Select at least two zones to compare hourly traffic profiles, daily totals, unique devices, and peak times side by side",
        pill_text="Compare 2+ Zones",
        pill_tone="teal",
    )

    zone_summary_df: pd.DataFrame = filtered["zone_summary_df"]
    if zone_summary_df.empty:
        st.info(
            "No zones are available under the current Zone Type filter. "
            "Select one or more zone types in the sidebar to compare zones."
        )
    else:
        ordered_catalog = zone_summary_df.sort_values(
            ["total_observations", "zone_id"], ascending=[False, True]
        )
        zone_options = ordered_catalog["zone_id"].astype(str).tolist()
        zone_label_map = {
            str(row["zone_id"]): f"{row['zone_id']} · {row['zone_name']} ({row['zone_type']})"
            for _, row in ordered_catalog.iterrows()
        }

        active_ids = ordered_catalog.loc[
            ordered_catalog["total_observations"] > 0, "zone_id"
        ].astype(str).tolist()
        if len(active_ids) >= 2:
            sensible_default = active_ids[: min(3, len(active_ids))]
        else:
            sensible_default = zone_options[: min(2, len(zone_options))]

        if "gp_compare_zone_ids" not in st.session_state:
            st.session_state["gp_compare_zone_ids"] = list(sensible_default)

        saved_selection = [
            zid for zid in st.session_state["gp_compare_zone_ids"] if zid in zone_options
        ]
        # Only fall back to sensible defaults if a filter cleared all previous choices,
        # while allowing the user to explicitly narrow down to 0 or 1 zone on the same page.
        if "gp_w_compare_zones" in st.session_state:
            default_selection = [
                zid for zid in st.session_state["gp_w_compare_zones"] if zid in zone_options
            ]
        else:
            default_selection = saved_selection if saved_selection else sensible_default

        selected_zone_ids = st.multiselect(
            "Zones to Compare (minimum 2)",
            options=zone_options,
            default=default_selection,
            format_func=lambda zid: zone_label_map.get(zid, zid),
            key="gp_w_compare_zones",
            help="Includes active and zero-traffic zones matching your active sidebar filters.",
        )
        st.session_state["gp_compare_zone_ids"] = list(selected_zone_ids)

        if len(selected_zone_ids) < 2:
            st.info(
                "Select at least **2 zones** above to compare hourly traffic, daily totals, "
                "and peak times side by side."
            )
        else:
            comp = compare_zones(
                filtered["filtered_hourly_df"],
                zones_gdf=filtered["filtered_zones_gdf"],
                zone_ids=selected_zone_ids,
                matched_points_df=filtered["filtered_points_meta"],
                hours=filter_state["hours"],
                hour_range=filter_state["hour_range"],
            )

            comp_table = comp["comparison_table"].rename(
                columns={
                    "zone_id": "Zone ID",
                    "zone_name": "Zone Name",
                    "zone_type": "Zone Type",
                    "area_km2": "Area (km²)",
                    "total_observations": "Total Observations",
                    "unique_devices": "Unique Devices",
                    "active_days": "Active Days",
                    "avg_daily_observations": "Avg Daily Obs",
                    "avg_hourly_observations": "Avg Hourly Obs",
                    "observations_per_km2": "Obs / km²",
                    "peak_hour_label": "Peak Time",
                    "peak_hour_observations": "Peak Hour Obs",
                    "peak_pattern": "Peak Pattern",
                }
            )
            st.dataframe(comp_table, use_container_width=True, hide_index=True)

            st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
            comp_hr_col, comp_day_col = st.columns([1.15, 1.0], gap="large")

            with comp_hr_col:
                st.markdown("**Hourly Traffic Comparison**")
                hourly_comp_df = comp["hourly_comparison"]
                if hourly_comp_df.empty:
                    st.info("No hours in scope for the selected zones.")
                else:
                    fig_comp_hr = build_zone_comparison_hourly_figure(hourly_comp_df)
                    st.plotly_chart(fig_comp_hr, use_container_width=True, config={"displayModeBar": False})

            with comp_day_col:
                st.markdown("**Daily Totals Comparison**")
                daily_comp_df = comp["daily_comparison"]
                if daily_comp_df.empty:
                    st.info(
                        "None of the selected zones recorded observations in the active date/hour slice "
                        "(zero-traffic zones remain listed in the comparison table above)."
                    )
                else:
                    fig_comp_day = build_zone_comparison_daily_figure(daily_comp_df)
                    st.plotly_chart(fig_comp_day, use_container_width=True, config={"displayModeBar": False})
