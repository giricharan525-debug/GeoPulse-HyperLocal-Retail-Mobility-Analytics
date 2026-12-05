"""Shared Streamlit layout, data-notice, and safe loading helpers for GeoPulse."""

from __future__ import annotations

import sys
from pathlib import Path

import geopandas as gpd
import streamlit as st

APP_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = APP_DIR.parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from geopulse.analytics.footfall import aggregate_hourly_footfall
from geopulse.analytics.zone_summary import summarize_zones
from geopulse.config import CRS_GEOGRAPHIC, CRS_PROJECTED, SAMPLE_DATA_DIR, STUDY_AREAS
from geopulse.data.load_data import (
    load_candidate_sites,
    load_mobility_points,
    load_stores,
    load_zones,
)
from geopulse.spatial.spatial_join import assign_points_to_zones
from geopulse.spatial.zone_detection import prepare_zone_map_data


def configure_page(page_title: str, page_icon: str = "📍") -> None:
    """Configure Streamlit page metadata and render shared sidebar context."""
    st.set_page_config(
        page_title=f"{page_title} | GeoPulse",
        page_icon=page_icon,
        layout="wide",
        initial_sidebar_state="expanded",
    )
    with st.sidebar:
        st.markdown("### GeoPulse MVP")
        st.caption("Hyper-Local Retail Mobility Analytics")
        st.info(
            "**Synthetic Data Notice:** Demo datasets cover **Delhi** "
            "(Connaught Place, Karol Bagh, Lajpat Nagar) and are simulated for "
            "prototyping—not measured pedestrian counts or actual store sales."
        )
        st.markdown(
            f"**CRS:** `{CRS_GEOGRAPHIC}` (map) / `{CRS_PROJECTED}` (metric)\n\n"
            f"**Study Hubs:** {len(STUDY_AREAS)}"
        )


@st.cache_data(show_spinner=False)
def get_dataset_status(data_dir: Path = SAMPLE_DATA_DIR) -> dict[str, dict[str, int | str | bool]]:
    """Safely inspect sample dataset availability and row counts without crashing."""
    loaders = {
        "zones": ("zones.geojson", lambda p: load_zones(p)),
        "mobility_points": ("mobility_points.csv", lambda p: load_mobility_points(p, as_gdf=False)),
        "stores": ("stores.csv", lambda p: load_stores(p, as_gdf=False)),
        "candidate_sites": ("candidate_sites.csv", lambda p: load_candidate_sites(p, as_gdf=False)),
    }
    status: dict[str, dict[str, int | str | bool]] = {}
    for key, (filename, loader) in loaders.items():
        file_path = data_dir / filename
        if not file_path.exists():
            status[key] = {"available": False, "rows": 0, "message": f"Missing {filename}"}
            continue
        try:
            df = loader(file_path)
            if df.empty:
                status[key] = {"available": False, "rows": 0, "message": f"{filename} is empty"}
            else:
                status[key] = {"available": True, "rows": int(len(df)), "message": "Ready"}
        except Exception as exc:  # pragma: no cover - defensive UI fallback
            status[key] = {"available": False, "rows": 0, "message": f"Error: {exc}"}
    return status


def render_synthetic_banner() -> None:
    """Display an explicit synthetic-data banner at the top of a page."""
    st.warning(
        "Simulated Delhi retail & mobility demo data (`data/sample/`). "
        "Do not interpret observation counts as verified store visits or sales."
    )


@st.cache_data(show_spinner=False)
def load_zone_map_geodata(data_dir: Path = SAMPLE_DATA_DIR) -> tuple[gpd.GeoDataFrame, dict[str, str | bool]]:
    """Safely load EPSG:4326 zones enriched with area and footfall summary metrics."""
    zones_path = data_dir / "zones.geojson"
    if not zones_path.exists():
        return gpd.GeoDataFrame(), {"ok": False, "message": "Missing zones.geojson in data directory."}

    try:
        zones_gdf = load_zones(zones_path, crs=CRS_GEOGRAPHIC)
    except Exception as exc:
        return gpd.GeoDataFrame(), {"ok": False, "message": f"Failed to load zones.geojson: {exc}"}

    if zones_gdf.empty:
        return gpd.GeoDataFrame(), {"ok": False, "message": "zones.geojson contains no zone polygons."}

    zone_summary_df = None
    mobility_note = ""
    mobility_path = data_dir / "mobility_points.csv"
    if mobility_path.exists():
        try:
            mobility_gdf = load_mobility_points(mobility_path, as_gdf=True, crs=CRS_GEOGRAPHIC)
            if not mobility_gdf.empty:
                join_res = assign_points_to_zones(mobility_gdf, zones_gdf, predicate="intersects")
                hourly_df = aggregate_hourly_footfall(join_res.matched_points)
                zone_summary_df = summarize_zones(hourly_df, zones_gdf=zones_gdf)
            else:
                mobility_note = "mobility_points.csv is empty; showing zone geometry and zero traffic."
        except Exception as exc:
            mobility_note = f"Could not load mobility_points.csv ({exc}); showing zone polygons only."
    else:
        mobility_note = "mobility_points.csv not found; showing zone geometry and zero traffic."

    prepared = prepare_zone_map_data(zones_gdf, zone_summary_df=zone_summary_df)
    if prepared.empty:
        return gpd.GeoDataFrame(), {"ok": False, "message": "No valid zone geometries remain after validation."}

    return prepared, {"ok": True, "message": mobility_note}
