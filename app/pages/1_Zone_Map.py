"""Page 1: Interactive Commercial Zone Map (Day 16)."""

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
from ui_shared import configure_page, load_zone_map_geodata, render_synthetic_banner

configure_page("Zone Map", page_icon="🗺️")

st.title("Interactive Zone Map & Commercial Zone Detection")
st.caption("Explore Delhi commercial, mixed-use, residential, and industrial zones (`EPSG:4326`).")
render_synthetic_banner()

zones_map_gdf, load_meta = load_zone_map_geodata()
if not load_meta["ok"] or zones_map_gdf.empty:
    st.warning(str(load_meta.get("message", "Zone dataset is unavailable.")))
    st.stop()

if load_meta.get("message"):
    st.info(str(load_meta["message"]))


def _build_zone_folium_map(gdf) -> folium.Map:
    """Create a CartoDB Positron Folium map with color-coded zone polygons and tooltips."""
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
            "fillOpacity": 0.45,
        },
        highlight_function=lambda feat: {
            "weight": 3,
            "color": "#0f172a",
            "fillOpacity": 0.72,
        },
        tooltip=tooltip,
        popup=popup,
    ).add_to(fmap)

    if maxx > minx and maxy > miny:
        fmap.fit_bounds([[miny, minx], [maxy, maxx]], padding=(20, 20))
    return fmap


map_col, legend_col = st.columns([3, 1], gap="large")

with map_col:
    st.subheader("Delhi Zone Polygons")
    zone_map = _build_zone_folium_map(zones_map_gdf)
    st_folium(zone_map, use_container_width=True, height=520, returned_objects=[])

with legend_col:
    st.subheader("Zone Type Legend")
    counts_by_type = zones_map_gdf["zone_type"].value_counts().to_dict()
    ordered_types = list(ZONE_TYPE_COLORS.keys()) + sorted(
        zt for zt in counts_by_type if zt not in ZONE_TYPE_COLORS
    )
    for zt in ordered_types:
        count = counts_by_type.get(zt, 0)
        if zt not in ZONE_TYPE_COLORS and count == 0:
            continue
        color = get_zone_color(zt)
        label = html.escape(zt.title())
        st.markdown(
            f"<div style='display:flex;align-items:center;gap:10px;margin-bottom:8px;'>"
            f"<span style='display:inline-block;width:16px;height:16px;border-radius:3px;"
            f"background:{color};border:1px solid #1e293b;'></span>"
            f"<span><strong>{label}</strong> ({count} zones)</span></div>",
            unsafe_allow_html=True,
        )

    st.divider()
    st.markdown("**Map Tips**")
    st.caption(
        "Hover over any polygon for a quick summary, or click a polygon to view full "
        "area and synthetic observation metrics. Zone filters and store overlays arrive in Days 17–20."
    )

st.subheader("Zone Details Table")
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
