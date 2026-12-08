"""Page 1: Interactive Commercial Zone Map (Days 16–17 with live filters)."""

from __future__ import annotations

import html
import sys
from pathlib import Path

import folium
import streamlit as st
from streamlit_folium import st_folium

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from geopulse.spatial.zone_detection import ZONE_TYPE_COLORS, get_zone_color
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

configure_page("Zone Map", page_icon="🗺️")

render_page_header(
    "Interactive Zone Map",
    "Explore Delhi commercial, mixed-use, residential, and industrial zone polygons in EPSG:4326 with geodesic area and filtered synthetic footfall summaries.",
    badge_text="Day 17 · Filtered Map",
)
render_synthetic_banner()

bundle = load_base_geospatial_bundle()
if not bundle.get("ok"):
    st.warning(str(bundle.get("message", "Zone dataset is unavailable.")))
    st.stop()

if bundle.get("message"):
    st.info(str(bundle["message"]))

filter_state = render_sidebar_filters(bundle, page_key="zone_map")
filtered = apply_geopulse_filters(
    bundle,
    zone_types=filter_state["zone_types"],
    dates=filter_state["dates"],
    date_range=filter_state["date_range"],
    hours=filter_state["hours"],
    hour_range=filter_state["hour_range"],
)

render_active_filter_bar(filter_state, filtered)

zones_map_gdf = filtered["zone_map_gdf"]
total_zones = int(len(zones_map_gdf))
active_zones = int((zones_map_gdf["total_observations"] > 0).sum()) if total_zones > 0 else 0
total_obs = int(zones_map_gdf["total_observations"].sum()) if total_zones > 0 else 0
total_area_km2 = float(zones_map_gdf["area_km2"].sum()) if total_zones > 0 else 0.0

if total_obs > 0 and total_zones > 0:
    top_row = zones_map_gdf.sort_values(["total_observations", "zone_id"], ascending=[False, True]).iloc[0]
    top_zone_label = str(top_row["zone_name"])
    top_zone_pill = f"{int(top_row['total_observations']):,} pings"
else:
    top_zone_label = "No traffic"
    top_zone_pill = "0 pings"

render_kpi_cards(
    [
        {
            "label": "Matching Zones",
            "value": f"{total_zones}",
            "pill_text": f"{active_zones} active",
            "pill_tone": "blue" if total_zones > 0 else "gray",
            "caption": f"{max(total_zones - active_zones, 0)} zero-traffic",
            "dot_color": "#2563EB",
        },
        {
            "label": "Selected Coverage",
            "value": f"{total_area_km2:.1f} km²",
            "pill_text": "EPSG:32643",
            "pill_tone": "teal",
            "caption": "UTM zone 43N",
            "dot_color": "#14B8A6",
        },
        {
            "label": "Filtered Zone Pings",
            "value": f"{total_obs:,}",
            "pill_text": "Simulated",
            "pill_tone": "amber" if total_obs > 0 else "gray",
            "caption": filter_state["hour_label"],
            "dot_color": "#D97706",
        },
        {
            "label": "Top Demand Zone",
            "value": top_zone_label,
            "pill_text": top_zone_pill,
            "pill_tone": "green" if total_obs > 0 else "gray",
            "caption": "",
            "dot_color": "#16A34A",
        },
    ]
)

st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)


def _build_zone_folium_map(gdf) -> folium.Map:
    """Create an OpenStreetMap Folium map with color-coded zone polygons and tooltips."""
    minx, miny, maxx, maxy = gdf.total_bounds
    center_lat = (miny + maxy) / 2.0
    center_lon = (minx + maxx) / 2.0

    fmap = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=12,
        tiles="OpenStreetMap",
        control_scale=True,
    )

    geojson_cols = [
        col
        for col in (
            "zone_id",
            "zone_name",
            "zone_type",
            "area_km2",
            "zone_color",
            "total_observations",
            "avg_daily_observations",
            "peak_hour_label",
            "observations_per_km2",
            "geometry",
        )
        if col in gdf.columns
    ]
    map_layer_gdf = gdf[geojson_cols].copy()

    tooltip = folium.GeoJsonTooltip(
        fields=[
            "zone_id",
            "zone_name",
            "zone_type",
            "area_km2",
            "total_observations",
            "peak_hour_label",
        ],
        aliases=[
            "Zone ID:",
            "Zone Name:",
            "Zone Type:",
            "Area (km²):",
            "Synthetic GPS Pings:",
            "Peak Hour:",
        ],
        localize=True,
        sticky=False,
    )
    popup = folium.GeoJsonPopup(
        fields=[
            "zone_id",
            "zone_name",
            "zone_type",
            "area_km2",
            "total_observations",
            "avg_daily_observations",
            "peak_hour_label",
            "observations_per_km2",
        ],
        aliases=[
            "Zone ID",
            "Zone Name",
            "Zone Type",
            "Area (km²)",
            "Total Observations",
            "Avg Daily Observations",
            "Peak Hour",
            "Observations / km²",
        ],
        localize=True,
    )

    folium.GeoJson(
        data=map_layer_gdf.to_json(),
        name="Zoning Polygons",
        style_function=lambda feat: {
            "fillColor": feat["properties"].get("zone_color", get_zone_color(None)),
            "color": "#1e293b",
            "weight": 2,
            "fillOpacity": 0.48,
        },
        highlight_function=lambda feat: {
            "weight": 3,
            "color": "#0f172a",
            "fillOpacity": 0.74,
        },
        tooltip=tooltip,
        popup=popup,
    ).add_to(fmap)

    if maxx > minx and maxy > miny:
        fmap.fit_bounds([[miny, minx], [maxy, maxx]], padding=(20, 20))
    return fmap


if zones_map_gdf.empty:
    st.info(
        "No zones match the current Zone Type filter. Select one or more zone types in the sidebar "
        "or click Reset to All Data."
    )
else:
    map_col, legend_col = st.columns([2.35, 1.0], gap="large")

    with map_col:
        with st.container(border=True):
            render_card_header(
                "Delhi Zone Polygons",
                "Hover any polygon for summary stats or click to inspect filtered zone metrics",
                pill_text="EPSG:4326",
                pill_tone="blue",
            )
            zone_map = _build_zone_folium_map(zones_map_gdf)
            st_folium(
                zone_map,
                use_container_width=True,
                height=520,
                returned_objects=[],
                key=f"zone_map_{hash(filtered['filter_signature'])}",
            )

    with legend_col:
        with st.container(border=True):
            render_card_header(
                "Zone Type Legend",
                "Selected classes and filtered GPS ping counts",
                pill_text=f"{len(zones_map_gdf['zone_type'].unique())} Shown",
                pill_tone="teal",
            )
            counts_by_type = zones_map_gdf["zone_type"].value_counts().to_dict()
            obs_by_type = zones_map_gdf.groupby("zone_type")["total_observations"].sum().to_dict()
            ordered_types = list(ZONE_TYPE_COLORS.keys()) + sorted(
                zt for zt in counts_by_type if zt not in ZONE_TYPE_COLORS
            )

            legend_rows: list[str] = []
            for zt in ordered_types:
                count = int(counts_by_type.get(zt, 0))
                if count == 0 and zt not in ZONE_TYPE_COLORS:
                    continue
                if count == 0 and filter_state["zone_types"] is not None:
                    continue
                pings = int(obs_by_type.get(zt, 0))
                color = html.escape(get_zone_color(zt))
                label = html.escape(zt.title())
                legend_rows.append(
                    f"""
                    <div style="display:flex;align-items:center;justify-content:space-between;
                                padding:9px 10px;border:1px solid #E2E8F0;border-radius:10px;
                                margin-bottom:8px;background:#F8FAFC;">
                      <div style="display:flex;align-items:center;gap:10px;">
                        <span style="width:14px;height:14px;border-radius:4px;background:{color};
                                     border:1px solid #1E293B;display:inline-block;flex-shrink:0;"></span>
                        <div>
                          <div style="font-size:13px;font-weight:700;color:#1E293B;">{label}</div>
                          <div style="font-size:11px;color:#64748B;">{count} zone{"s" if count != 1 else ""}</div>
                        </div>
                      </div>
                      <span class="gp-pill gp-pill-{"blue" if pings > 0 else "gray"}">{pings:,} pings</span>
                    </div>
                    """
                )
            st.markdown("".join(legend_rows), unsafe_allow_html=True)

        with st.container(border=True):
            render_card_header("Map Interaction Guide", "Connected to sidebar Zone Type, Date, and Hour filters")
            st.caption(
                "• Hover or click any polygon to inspect metrics recalculated for your active filters.\n\n"
                "• Zero-traffic polygons (such as residential/industrial zones or hours without pings) stay visible with 0 observations.\n\n"
                "• Store and candidate overlays arrive in Day 20."
            )

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

    with st.container(border=True):
        render_card_header(
            "Zone Details Table",
            "Matching zone polygons sorted by filtered observation volume (zero-traffic zones preserved)",
            pill_text=f"{total_zones} Zones",
            pill_tone="gray",
        )
        display_cols = [
            "zone_id",
            "zone_name",
            "zone_type",
            "area_km2",
            "total_observations",
            "avg_daily_observations",
            "peak_hour_label",
            "observations_per_km2",
        ]
        available_display_cols = [c for c in display_cols if c in zones_map_gdf.columns]
        details_df = (
            zones_map_gdf[available_display_cols]
            .sort_values(["total_observations", "zone_id"], ascending=[False, True])
            .rename(
                columns={
                    "zone_id": "Zone ID",
                    "zone_name": "Zone Name",
                    "zone_type": "Zone Type",
                    "area_km2": "Area (km²)",
                    "total_observations": "Total Observations",
                    "avg_daily_observations": "Avg Daily Observations",
                    "peak_hour_label": "Peak Hour",
                    "observations_per_km2": "Observations / km²",
                }
            )
        )
        st.dataframe(details_df, use_container_width=True, hide_index=True)
