"""CRS checks, geometry validation/repair, and zone filtering (Day 9)."""

from __future__ import annotations

from typing import Iterable

import geopandas as gpd
from shapely import make_valid

from geopulse.config import CRS_GEOGRAPHIC, CRS_PROJECTED
from geopulse.utils.logging_config import get_logger

logger = get_logger(__name__)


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
