"""CRS checks, geometry validation/repair, and zone filtering (Day 9)."""

from __future__ import annotations

from typing import Iterable

import geopandas as gpd
import pandas as pd
from shapely import make_valid

from geopulse.config import CRS_GEOGRAPHIC, CRS_PROJECTED
from geopulse.utils.logging_config import get_logger

logger = get_logger(__name__)

ZONE_TYPE_COLORS: dict[str, str] = {
    "commercial": "#2563eb",
    "mixed-use": "#7c3aed",
    "residential": "#16a34a",
    "industrial": "#ea580c",
}
DEFAULT_ZONE_COLOR = "#64748b"

STORE_TYPE_COLORS: dict[str, str] = {
    "own": "#0f766e",
    "competitor": "#e11d48",
}
DEFAULT_STORE_COLOR = "#475569"
CANDIDATE_SITE_COLOR = "#f59e0b"


def get_zone_color(zone_type: object) -> str:
    """Return consistent hex color for a zone_type with fallback for unknown values."""
    if zone_type is None or pd.isna(zone_type):
        return DEFAULT_ZONE_COLOR
    normalized = str(zone_type).strip().lower()
    if not normalized:
        return DEFAULT_ZONE_COLOR
    return ZONE_TYPE_COLORS.get(normalized, DEFAULT_ZONE_COLOR)


def get_store_color(store_type: object) -> str:
    """Return consistent hex color for an existing store_type (own vs competitor)."""
    if store_type is None or pd.isna(store_type):
        return DEFAULT_STORE_COLOR
    normalized = str(store_type).strip().lower()
    if not normalized:
        return DEFAULT_STORE_COLOR
    return STORE_TYPE_COLORS.get(normalized, DEFAULT_STORE_COLOR)


def ensure_crs(
    gdf: gpd.GeoDataFrame,
    target_crs: str = CRS_GEOGRAPHIC,
) -> gpd.GeoDataFrame:
    """Return a GeoDataFrame guaranteed to be in target_crs."""
    result = gdf.copy()
    if result.crs is None:
        logger.warning("GeoDataFrame has no CRS; assuming %s.", target_crs)
        return result.set_crs(target_crs)
    if result.crs.to_string() != target_crs:
        return result.to_crs(target_crs)
    return result


def to_projected_crs(
    gdf: gpd.GeoDataFrame,
    projected_crs: str = CRS_PROJECTED,
) -> gpd.GeoDataFrame:
    """Reproject a GeoDataFrame to a local metric CRS for distance/area calculations."""
    geo_gdf = ensure_crs(gdf, CRS_GEOGRAPHIC)
    return geo_gdf.to_crs(projected_crs)


def inspect_and_fix_geometries(
    gdf: gpd.GeoDataFrame,
    repair: bool = True,
) -> tuple[gpd.GeoDataFrame, dict[str, int]]:
    """Inspect missing/empty/invalid geometries and optionally repair invalid ones."""
    result = gdf.copy()
    null_or_empty = int((result.geometry.isna() | result.geometry.is_empty).sum())
    invalid_mask = (~result.geometry.isna()) & (~result.geometry.is_valid)
    invalid_before = int(invalid_mask.sum())
    repaired_count = 0

    if repair and invalid_before > 0:
        result.loc[invalid_mask, "geometry"] = result.loc[invalid_mask, "geometry"].apply(make_valid)
        still_invalid = int((~result.geometry.isna() & ~result.geometry.is_valid).sum())
        repaired_count = invalid_before - still_invalid
        logger.info("Repaired %d of %d invalid geometries.", repaired_count, invalid_before)
    else:
        still_invalid = invalid_before

    summary = {
        "total_rows": len(result),
        "null_or_empty_geometries": null_or_empty,
        "invalid_before": invalid_before,
        "repaired": repaired_count,
        "remaining_invalid": still_invalid,
    }
    return result, summary


def compute_zone_areas_km2(
    zones_gdf: gpd.GeoDataFrame,
    projected_crs: str = CRS_PROJECTED,
) -> gpd.GeoDataFrame:
    """Compute polygon area in square kilometers using a projected metric CRS."""
    result = ensure_crs(zones_gdf, CRS_GEOGRAPHIC)
    projected = to_projected_crs(result, projected_crs=projected_crs)
    result["area_km2"] = (projected.geometry.area / 1_000_000.0).round(4)
    return result


def filter_zones_by_type(
    zones_gdf: gpd.GeoDataFrame,
    zone_types: Iterable[str] | None = None,
) -> gpd.GeoDataFrame:
    """Filter zone polygons by one or more zone_type categories (case-insensitive)."""
    if zone_types is None:
        return zones_gdf.copy()
    normalized = {str(zt).strip().lower() for zt in zone_types if str(zt).strip()}
    if not normalized:
        return zones_gdf.copy()
    mask = zones_gdf["zone_type"].astype(str).str.strip().str.lower().isin(normalized)
    return zones_gdf.loc[mask].copy()


def prepare_zone_map_data(
    zones_gdf: gpd.GeoDataFrame,
    zone_summary_df: pd.DataFrame | None = None,
) -> gpd.GeoDataFrame:
    """Prepare validated EPSG:4326 zone polygons with colors, areas, and summary metrics."""
    expected_cols = [
        "zone_id",
        "zone_name",
        "zone_type",
        "area_km2",
        "zone_color",
        "total_observations",
        "active_days",
        "avg_daily_observations",
        "avg_hourly_observations",
        "peak_hour_label",
        "observations_per_km2",
        "geometry",
    ]
    if zones_gdf.empty:
        return gpd.GeoDataFrame(columns=expected_cols, geometry="geometry", crs=CRS_GEOGRAPHIC)

    clean = ensure_crs(zones_gdf, CRS_GEOGRAPHIC)
    clean, _ = inspect_and_fix_geometries(clean, repair=True)
    clean = clean.loc[~(clean.geometry.isna() | clean.geometry.is_empty)].copy()
    if clean.empty:
        return gpd.GeoDataFrame(columns=expected_cols, geometry="geometry", crs=CRS_GEOGRAPHIC)

    clean = compute_zone_areas_km2(clean, projected_crs=CRS_PROJECTED)
    clean["zone_type"] = (
        clean["zone_type"]
        .fillna("unknown")
        .astype(str)
        .str.strip()
        .replace("", "unknown")
        .str.lower()
    )
    clean["zone_color"] = clean["zone_type"].map(get_zone_color)

    if zone_summary_df is not None and not zone_summary_df.empty and "zone_id" in zone_summary_df.columns:
        metric_cols = [
            col
            for col in (
                "zone_id",
                "total_observations",
                "active_days",
                "avg_daily_observations",
                "avg_hourly_observations",
                "peak_hour",
                "observations_per_km2",
            )
            if col in zone_summary_df.columns
        ]
        clean = clean.merge(zone_summary_df[metric_cols], on="zone_id", how="left")

    defaults: dict[str, int | float] = {
        "total_observations": 0,
        "active_days": 0,
        "avg_daily_observations": 0.0,
        "avg_hourly_observations": 0.0,
        "observations_per_km2": 0.0,
    }
    for col_name, default_val in defaults.items():
        if col_name not in clean.columns:
            clean[col_name] = default_val
    clean = clean.fillna(defaults)

    clean["total_observations"] = clean["total_observations"].astype(int)
    clean["active_days"] = clean["active_days"].astype(int)
    clean["avg_daily_observations"] = clean["avg_daily_observations"].round(2)
    clean["avg_hourly_observations"] = clean["avg_hourly_observations"].round(2)
    clean["observations_per_km2"] = clean["observations_per_km2"].round(1)

    if "peak_hour" in clean.columns:
        clean["peak_hour_label"] = clean["peak_hour"].apply(
            lambda h: f"{int(h):02d}:00" if pd.notna(h) else "No traffic"
        )
        clean = clean.drop(columns=["peak_hour"])
    else:
        clean["peak_hour_label"] = "No traffic"

    return gpd.GeoDataFrame(clean, geometry="geometry", crs=CRS_GEOGRAPHIC)
