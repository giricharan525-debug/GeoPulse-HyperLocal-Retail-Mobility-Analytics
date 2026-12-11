"""Page 1: Interactive Zone Map with Store & Candidate Overlays (Days 16–20)."""

from __future__ import annotations

import html
import sys
from pathlib import Path

import folium
import geopandas as gpd
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from geopulse.spatial.zone_detection import (
    CANDIDATE_SITE_COLOR,
    ZONE_TYPE_COLORS,
    get_store_color,
    get_zone_color,
)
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
    "Interactive Zone Map & Site Overlays",
    "Explore Delhi zone polygons in EPSG:4326 alongside distinct layers for existing stores (own vs. competitor) and proposed candidate locations.",
    badge_text="Day 20 · Site Overlays",
)
render_synthetic_banner()

bundle = load_base_geospatial_bundle()
if not bundle.get("ok"):
    st.warning(str(bundle.get("message", "Zone dataset is unavailable.")))
    st.stop()

if bundle.get("message"):
    st.info(str(bundle["message"]))

for note in bundle.get("overlay_notes", []):
    st.info(str(note))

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
all_stores_gdf: gpd.GeoDataFrame = bundle["stores_overlay_gdf"]
all_candidates_gdf: gpd.GeoDataFrame = bundle["candidates_overlay_gdf"]

total_zones = int(len(zones_map_gdf))
active_zones = int((zones_map_gdf["total_observations"] > 0).sum()) if total_zones > 0 else 0
total_obs = int(zones_map_gdf["total_observations"].sum()) if total_zones > 0 else 0

own_count = (
    int((all_stores_gdf["store_type"] == "own").sum())
    if not all_stores_gdf.empty and "store_type" in all_stores_gdf.columns
    else 0
)
comp_count = (
    int((all_stores_gdf["store_type"] == "competitor").sum())
    if not all_stores_gdf.empty and "store_type" in all_stores_gdf.columns
    else 0
)
total_stores_count = int(len(all_stores_gdf))
total_candidates_count = int(len(all_candidates_gdf))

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
            "label": "Existing Stores",
            "value": f"{total_stores_count:,}",
            "pill_text": f"{own_count} own · {comp_count} comp" if total_stores_count else "Unavailable",
            "pill_tone": "teal" if total_stores_count > 0 else "gray",
            "caption": "stores.csv",
            "dot_color": "#0F766E",
        },
        {
            "label": "Candidate Sites",
            "value": f"{total_candidates_count:,}",
            "pill_text": "Day 20 Layer" if total_candidates_count else "Unavailable",
            "pill_tone": "amber" if total_candidates_count > 0 else "gray",
            "caption": "scoring in Week 4",
            "dot_color": CANDIDATE_SITE_COLOR,
        },
        {
            "label": "Filtered Zone Pings",
            "value": f"{total_obs:,}",
            "pill_text": "Simulated",
            "pill_tone": "green" if total_obs > 0 else "gray",
            "caption": filter_state["hour_label"],
            "dot_color": "#16A34A",
        },
    ]
)

st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)


def _filter_overlay_by_zone_types(
    overlay_gdf: gpd.GeoDataFrame,
    selected_zone_types: list[str] | None,
    clip_to_zones: bool,
) -> gpd.GeoDataFrame:
    """Optionally restrict store/candidate markers to selected zone_types."""
    if overlay_gdf.empty or not clip_to_zones or selected_zone_types is None:
        return overlay_gdf.copy()
    if len(selected_zone_types) == 0:
        return overlay_gdf.iloc[0:0].copy()
    normalized = {str(zt).strip().lower() for zt in selected_zone_types}
    mask = overlay_gdf["zone_type"].astype(str).str.strip().str.lower().isin(normalized)
    return overlay_gdf.loc[mask].copy()


def _format_inr(val: object) -> str:
    if val is None or pd.isna(val):
        return "N/A"
    return f"₹{int(round(float(val))):,}/mo"


def _build_zone_folium_map(
    zones_gdf: gpd.GeoDataFrame,
    stores_gdf: gpd.GeoDataFrame,
    candidates_gdf: gpd.GeoDataFrame,
    show_zones: bool = True,
    show_stores: bool = True,
    show_candidates: bool = True,
) -> folium.Map:
    """Create an OpenStreetMap Folium map with distinct zone, store, and candidate layers."""
    bounds_frames = [
        gdf
        for gdf, enabled in (
            (zones_gdf, show_zones),
            (stores_gdf, show_stores),
            (candidates_gdf, show_candidates),
        )
        if enabled and not gdf.empty
    ]
    if not bounds_frames:
        bounds_frames = [gdf for gdf in (zones_gdf, stores_gdf, candidates_gdf) if not gdf.empty]

    if bounds_frames:
        all_bounds = [gdf.total_bounds for gdf in bounds_frames]
        minx = min(float(b[0]) for b in all_bounds)
        miny = min(float(b[1]) for b in all_bounds)
        maxx = max(float(b[2]) for b in all_bounds)
        maxy = max(float(b[3]) for b in all_bounds)
        center_lat = (miny + maxy) / 2.0
        center_lon = (minx + maxx) / 2.0
    else:
        minx = miny = maxx = maxy = 0.0
        center_lat, center_lon = 28.6139, 77.2090

    fmap = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=12,
        tiles="OpenStreetMap",
        control_scale=True,
    )

    # Layer 1: Zone polygons
    if show_zones and not zones_gdf.empty:
        zone_group = folium.FeatureGroup(name="Zone Polygons", show=True)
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
            if col in zones_gdf.columns
        ]
        map_layer_gdf = zones_gdf[geojson_cols].copy()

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
                "fillOpacity": 0.36,
            },
            highlight_function=lambda feat: {
                "weight": 3,
                "color": "#0f172a",
                "fillOpacity": 0.62,
            },
            tooltip=tooltip,
            popup=popup,
        ).add_to(zone_group)
        zone_group.add_to(fmap)

    # Layer 2: Existing stores (distinct circles colored by own vs competitor)
    if show_stores and not stores_gdf.empty:
        store_group = folium.FeatureGroup(name="Existing Stores (Own & Competitor)", show=True)
        for _, row in stores_gdf.iterrows():
            lat = float(row["latitude"])
            lon = float(row["longitude"])
            s_id = html.escape(str(row["store_id"]))
            s_name = html.escape(str(row["store_name"]))
            s_type = str(row["store_type"])
            s_type_label = html.escape(s_type.title())
            s_area = html.escape(str(row.get("store_area", "")))
            z_id = html.escape(str(row["zone_id"])) if pd.notna(row.get("zone_id")) else "Unassigned"
            z_name = html.escape(str(row.get("zone_name", "Outside defined zones")))
            s_color = str(row.get("store_color", get_store_color(s_type)))
            radius = 6 if s_type == "own" else 4.8

            popup_html = (
                f"<div style='font-family:Inter,sans-serif;font-size:12px;min-width:190px;'>"
                f"<strong>{s_id} · {s_name}</strong><br/>"
                f"<span style='color:{s_color};font-weight:700;'>{s_type_label} Store</span><br/>"
                f"<b>Area:</b> {s_area}<br/>"
                f"<b>Zone:</b> {z_id} ({z_name})<br/>"
                f"<b>Coords:</b> {lat:.4f}, {lon:.4f}"
                f"</div>"
            )
            folium.CircleMarker(
                location=[lat, lon],
                radius=radius,
                color="#ffffff",
                weight=1.4,
                fill=True,
                fill_color=s_color,
                fill_opacity=0.92,
                tooltip=f"{s_id} · {s_name} ({s_type_label})",
                popup=folium.Popup(popup_html, max_width=260),
            ).add_to(store_group)
        store_group.add_to(fmap)

    # Layer 3: Proposed candidate locations (high-contrast amber/navy diamond pins)
    if show_candidates and not candidates_gdf.empty:
        cand_group = folium.FeatureGroup(name="Proposed Candidate Sites", show=True)
        for _, row in candidates_gdf.iterrows():
            lat = float(row["latitude"])
            lon = float(row["longitude"])
            c_id = html.escape(str(row["candidate_id"]))
            c_name = html.escape(str(row["candidate_name"]))
            c_area = html.escape(str(row.get("area_name", "")))
            z_id = html.escape(str(row["zone_id"])) if pd.notna(row.get("zone_id")) else "Unassigned"
            z_name = html.escape(str(row.get("zone_name", "Outside defined zones")))
            z_type = html.escape(str(row.get("zone_type", "outside")))
            rent_str = html.escape(_format_inr(row.get("estimated_monthly_rent_inr")))

            icon_html = (
                f"<div style='position:relative;display:flex;align-items:center;'>"
                f"<div style='width:18px;height:18px;transform:rotate(45deg);"
                f"background:{CANDIDATE_SITE_COLOR};border:2.5px solid #101828;"
                f"border-radius:4px;box-shadow:0 2px 6px rgba(16,24,40,0.45);'></div>"
                f"<span style='margin-left:6px;background:#101828;color:#FFFFFF;"
                f"font-size:10px;font-weight:700;padding:1px 6px;border-radius:5px;"
                f"white-space:nowrap;border:1px solid {CANDIDATE_SITE_COLOR};'>{c_id}</span>"
                f"</div>"
            )
            popup_html = (
                f"<div style='font-family:Inter,sans-serif;font-size:12px;min-width:210px;'>"
                f"<strong>{c_id} · {c_name}</strong><br/>"
                f"<span style='color:#B45309;font-weight:700;'>Proposed Candidate Site</span><br/>"
                f"<b>Area:</b> {c_area}<br/>"
                f"<b>Zone:</b> {z_id} · {z_name} ({z_type})<br/>"
                f"<b>Est. Monthly Rent:</b> {rent_str}<br/>"
                f"<b>Coords:</b> {lat:.4f}, {lon:.4f}"
                f"</div>"
            )
            folium.Marker(
                location=[lat, lon],
                icon=folium.DivIcon(
                    html=icon_html,
                    icon_size=(70, 22),
                    icon_anchor=(9, 11),
                ),
                tooltip=f"Candidate {c_id} · {c_name} ({c_area})",
                popup=folium.Popup(popup_html, max_width=280),
            ).add_to(cand_group)
        cand_group.add_to(fmap)

    folium.LayerControl(collapsed=True).add_to(fmap)

    if maxx > minx and maxy > miny:
        fmap.fit_bounds([[miny, minx], [maxy, maxx]], padding=(22, 22))
    return fmap


map_col, legend_col = st.columns([2.25, 1.0], gap="large")

with legend_col:
    with st.container(border=True):
        render_card_header(
            "Map Layers",
            "Toggle distinct polygon, store, and candidate layers",
            pill_text="EPSG:4326",
            pill_tone="blue",
        )
        show_zones = st.checkbox("Zone Polygons", value=True, key="gp_layer_zones")
        show_stores = st.checkbox("Existing Stores", value=True, key="gp_layer_stores")

        store_type_filter = "All Stores"
        if show_stores and not all_stores_gdf.empty:
            store_type_filter = st.selectbox(
                "Store Layer Filter",
                options=["All Stores", "Own Only", "Competitor Only"],
                index=0,
                key="gp_layer_store_type",
            )

        show_candidates = st.checkbox("Proposed Candidate Sites", value=True, key="gp_layer_candidates")
        clip_overlays = st.checkbox(
            "Clip stores & candidates to selected Zone Types",
            value=False,
            key="gp_layer_clip_zones",
            help="Leave unchecked so physical store and candidate sites stay visible across zone filters.",
        )

    visible_stores = _filter_overlay_by_zone_types(
        all_stores_gdf, filter_state["zone_types"], clip_to_zones=clip_overlays
    )
    if store_type_filter == "Own Only" and not visible_stores.empty:
        visible_stores = visible_stores.loc[visible_stores["store_type"] == "own"].copy()
    elif store_type_filter == "Competitor Only" and not visible_stores.empty:
        visible_stores = visible_stores.loc[visible_stores["store_type"] == "competitor"].copy()

    visible_candidates = _filter_overlay_by_zone_types(
        all_candidates_gdf, filter_state["zone_types"], clip_to_zones=clip_overlays
    )

    v_own = (
        int((visible_stores["store_type"] == "own").sum())
        if show_stores and not visible_stores.empty
        else 0
    )
    v_comp = (
        int((visible_stores["store_type"] == "competitor").sum())
        if show_stores and not visible_stores.empty
        else 0
    )
    v_cand = int(len(visible_candidates)) if show_candidates and not visible_candidates.empty else 0

    with st.container(border=True):
        render_card_header(
            "Layer & Zone Legend",
            "Distinct symbols for stores, candidates, and zoning classes",
            pill_text="3 Layers",
            pill_tone="teal",
        )
        overlay_legend_html = f"""
        <div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.06em;color:#64748B;margin-bottom:6px;">
          Point Overlays
        </div>
        <div style="display:flex;align-items:center;justify-content:space-between;padding:7px 10px;border:1px solid #E2E8F0;border-radius:9px;margin-bottom:6px;background:#F8FAFC;">
          <div style="display:flex;align-items:center;gap:9px;">
            <span style="width:12px;height:12px;border-radius:50%;background:#0F766E;border:2px solid #FFFFFF;box-shadow:0 0 0 1px #0F766E;display:inline-block;"></span>
            <span style="font-size:12.5px;font-weight:700;color:#1E293B;">Own Store</span>
          </div>
          <span class="gp-pill gp-pill-teal">{v_own}</span>
        </div>
        <div style="display:flex;align-items:center;justify-content:space-between;padding:7px 10px;border:1px solid #E2E8F0;border-radius:9px;margin-bottom:6px;background:#F8FAFC;">
          <div style="display:flex;align-items:center;gap:9px;">
            <span style="width:12px;height:12px;border-radius:50%;background:#E11D48;border:2px solid #FFFFFF;box-shadow:0 0 0 1px #E11D48;display:inline-block;"></span>
            <span style="font-size:12.5px;font-weight:700;color:#1E293B;">Competitor Store</span>
          </div>
          <span class="gp-pill gp-pill-red">{v_comp}</span>
        </div>
        <div style="display:flex;align-items:center;justify-content:space-between;padding:7px 10px;border:1px solid #E2E8F0;border-radius:9px;margin-bottom:10px;background:#F8FAFC;">
          <div style="display:flex;align-items:center;gap:9px;">
            <span style="width:12px;height:12px;transform:rotate(45deg);background:{CANDIDATE_SITE_COLOR};border:2px solid #101828;border-radius:3px;display:inline-block;"></span>
            <span style="font-size:12.5px;font-weight:700;color:#1E293B;">Candidate Site</span>
          </div>
          <span class="gp-pill gp-pill-amber">{v_cand}</span>
        </div>
        <div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.06em;color:#64748B;margin-bottom:6px;">
          Zone Polygons
        </div>
        """

        counts_by_type = (
            zones_map_gdf["zone_type"].value_counts().to_dict() if not zones_map_gdf.empty else {}
        )
        obs_by_type = (
            zones_map_gdf.groupby("zone_type")["total_observations"].sum().to_dict()
            if not zones_map_gdf.empty
            else {}
        )
        ordered_types = list(ZONE_TYPE_COLORS.keys()) + sorted(
            zt for zt in counts_by_type if zt not in ZONE_TYPE_COLORS
        )

        legend_rows: list[str] = [overlay_legend_html]
        for zt in ordered_types:
            count = int(counts_by_type.get(zt, 0))
            if count == 0 and (zt not in ZONE_TYPE_COLORS or filter_state["zone_types"] is not None):
                continue
            pings = int(obs_by_type.get(zt, 0))
            color = html.escape(get_zone_color(zt))
            label = html.escape(zt.title())
            legend_rows.append(
                f"""
                <div style="display:flex;align-items:center;justify-content:space-between;
                            padding:7px 10px;border:1px solid #E2E8F0;border-radius:9px;
                            margin-bottom:6px;background:#F8FAFC;">
                  <div style="display:flex;align-items:center;gap:9px;">
                    <span style="width:13px;height:13px;border-radius:4px;background:{color};
                                 border:1px solid #1E293B;display:inline-block;flex-shrink:0;"></span>
                    <div>
                      <div style="font-size:12.5px;font-weight:700;color:#1E293B;">{label}</div>
                      <div style="font-size:10.5px;color:#64748B;">{count} zone{"s" if count != 1 else ""}</div>
                    </div>
                  </div>
                  <span class="gp-pill gp-pill-{"blue" if pings > 0 else "gray"}">{pings:,} pings</span>
                </div>
                """
            )
        st.markdown("".join(legend_rows), unsafe_allow_html=True)

with map_col:
    with st.container(border=True):
        render_card_header(
            "Delhi Zones, Existing Stores & Candidate Sites",
            "Hover or click any zone polygon, store circle, or candidate diamond to inspect location context",
            pill_text="OpenStreetMap",
            pill_tone="gray",
        )
        has_any_layer = (
            (show_zones and not zones_map_gdf.empty)
            or (show_stores and not visible_stores.empty)
            or (show_candidates and not visible_candidates.empty)
        )
        if not has_any_layer:
            st.info(
                "No map layers have visible features under the current toggles and Zone Type filter. "
                "Enable a layer or reset filters in the sidebar."
            )
        else:
            zone_map = _build_zone_folium_map(
                zones_map_gdf,
                visible_stores,
                visible_candidates,
                show_zones=show_zones,
                show_stores=show_stores,
                show_candidates=show_candidates,
            )
            map_sig = (
                f"{filtered['filter_signature']}|{show_zones}|{show_stores}|"
                f"{store_type_filter}|{show_candidates}|{clip_overlays}"
            )
            st_folium(
                zone_map,
                use_container_width=True,
                height=560,
                returned_objects=[],
                key=f"zone_map_{hash(map_sig)}",
            )

st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

if zones_map_gdf.empty:
    st.info(
        "No zones match the current Zone Type filter. Select one or more zone types in the sidebar "
        "or click Reset to All Data to inspect zone and site details."
    )
else:
    with st.container(border=True):
        render_card_header(
            "Layer Details Inspector",
            "Switch between validated zone polygons, proposed candidate sites, and existing stores",
            pill_text="Day 20",
            pill_tone="gray",
        )
        table_view = st.radio(
            "Details Table",
            options=["Zone Details", "Candidate Sites", "Existing Stores"],
            index=0,
            horizontal=True,
            key="gp_zone_map_table_view",
            label_visibility="collapsed",
        )

        if table_view == "Zone Details":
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

        elif table_view == "Candidate Sites":
            if visible_candidates.empty:
                st.info("No candidate site locations are available for the current overlay filter.")
            else:
                cand_cols = [
                    "candidate_id",
                    "candidate_name",
                    "area_name",
                    "zone_id",
                    "zone_name",
                    "zone_type",
                    "estimated_monthly_rent_inr",
                    "latitude",
                    "longitude",
                ]
                cand_df = (
                    visible_candidates[[c for c in cand_cols if c in visible_candidates.columns]]
                    .sort_values("candidate_id")
                    .rename(
                        columns={
                            "candidate_id": "Candidate ID",
                            "candidate_name": "Candidate Name",
                            "area_name": "Area",
                            "zone_id": "Zone ID",
                            "zone_name": "Zone Name",
                            "zone_type": "Zone Type",
                            "estimated_monthly_rent_inr": "Est. Rent (INR/mo)",
                            "latitude": "Latitude",
                            "longitude": "Longitude",
                        }
                    )
                )
                st.dataframe(cand_df, use_container_width=True, hide_index=True)

        else:
            if visible_stores.empty:
                st.info("No existing store locations are available for the current overlay filter.")
            else:
                store_cols = [
                    "store_id",
                    "store_name",
                    "store_type",
                    "store_area",
                    "zone_id",
                    "zone_name",
                    "zone_type",
                    "latitude",
                    "longitude",
                ]
                stores_df = (
                    visible_stores[[c for c in store_cols if c in visible_stores.columns]]
                    .sort_values(["store_type", "store_id"])
                    .rename(
                        columns={
                            "store_id": "Store ID",
                            "store_name": "Store Name",
                            "store_type": "Store Type",
                            "store_area": "Area",
                            "zone_id": "Zone ID",
                            "zone_name": "Zone Name",
                            "zone_type": "Zone Type",
                            "latitude": "Latitude",
                            "longitude": "Longitude",
                        }
                    )
                )
                st.dataframe(stores_df, use_container_width=True, hide_index=True)
