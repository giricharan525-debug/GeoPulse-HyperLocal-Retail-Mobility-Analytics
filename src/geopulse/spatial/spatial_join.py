"""Point-in-polygon spatial join assigning mobility observations to zones (Day 10)."""

from __future__ import annotations

from dataclasses import dataclass

import geopandas as gpd
import pandas as pd

from geopulse.config import CRS_GEOGRAPHIC
from geopulse.spatial.zone_detection import (
    CANDIDATE_SITE_COLOR,
    ensure_crs,
    get_store_color,
    inspect_and_fix_geometries,
)
from geopulse.utils.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class SpatialJoinResult:
    """Outputs and QA metrics from a point-in-polygon zone assignment."""

    all_points: gpd.GeoDataFrame
    matched_points: gpd.GeoDataFrame
    unmatched_points: gpd.GeoDataFrame
    summary: dict[str, int | float | str]


def assign_points_to_zones(
    points_gdf: gpd.GeoDataFrame,
    zones_gdf: gpd.GeoDataFrame,
    predicate: str = "intersects",
    id_col: str = "point_id",
) -> SpatialJoinResult:
    """Assign point observations to zone polygons and preserve unmatched points for QA.

    Uses 'intersects' by default so boundary points are retained, and deduplicates
    shared-boundary ties deterministically by keeping the lowest sorted zone_id.
    """
    if predicate not in {"within", "intersects"}:
        raise ValueError(f"Unsupported spatial predicate '{predicate}'. Use 'within' or 'intersects'.")

    clean_points = ensure_crs(points_gdf, CRS_GEOGRAPHIC)
    clean_zones = ensure_crs(zones_gdf, CRS_GEOGRAPHIC)
    clean_zones, zone_geom_qa = inspect_and_fix_geometries(clean_zones, repair=True)

    if clean_points.empty or clean_zones.empty:
        empty_all = clean_points.copy()
        for col in ("zone_id", "zone_name", "zone_type"):
            if col not in empty_all.columns:
                empty_all[col] = None
        return SpatialJoinResult(
            all_points=empty_all,
            matched_points=empty_all.iloc[0:0].copy(),
            unmatched_points=empty_all.copy(),
            summary={
                "total_points": len(clean_points),
                "matched_points": 0,
                "unmatched_points": len(clean_points),
                "match_rate_pct": 0.0,
                "boundary_ties_deduplicated": 0,
                "predicate": predicate,
                "repaired_zone_geometries": zone_geom_qa["repaired"],
            },
        )

    zone_cols = [c for c in ("zone_id", "zone_name", "zone_type", "geometry") if c in clean_zones.columns]
    zones_subset = clean_zones[zone_cols].copy()

    orig_row_col = "_geopulse_orig_row_idx"
    indexed_points = clean_points.copy()
    indexed_points[orig_row_col] = range(len(indexed_points))

    joined = gpd.sjoin(indexed_points, zones_subset, how="left", predicate=predicate)
    if "index_right" in joined.columns:
        joined = joined.drop(columns=["index_right"])

    before_dedup = len(joined)
    joined = joined.sort_values([orig_row_col, "zone_id"], na_position="last")
    joined = joined.drop_duplicates(subset=[orig_row_col], keep="first")
    joined = joined.drop(columns=[orig_row_col]).reset_index(drop=True)
    boundary_ties = before_dedup - len(joined)

    matched_mask = joined["zone_id"].notna()
    matched = joined.loc[matched_mask].copy()
    unmatched = joined.loc[~matched_mask].copy()

    total = len(joined)
    matched_count = len(matched)
    unmatched_count = len(unmatched)
    match_rate = round((matched_count / total) * 100.0, 2) if total > 0 else 0.0

    summary = {
        "total_points": total,
        "matched_points": matched_count,
        "unmatched_points": unmatched_count,
        "match_rate_pct": match_rate,
        "boundary_ties_deduplicated": boundary_ties,
        "predicate": predicate,
        "repaired_zone_geometries": zone_geom_qa["repaired"],
    }
    logger.info("Spatial join (%s): %s", predicate, summary)
    return SpatialJoinResult(
        all_points=joined,
        matched_points=matched,
        unmatched_points=unmatched,
        summary=summary,
    )


def _prepare_point_overlay_layer(
    points_gdf: gpd.GeoDataFrame,
    zones_gdf: gpd.GeoDataFrame | None,
    id_col: str,
    expected_cols: list[str],
) -> gpd.GeoDataFrame:
    """Clean point geometries in EPSG:4326 and optionally attach intersecting zone context."""
    if points_gdf.empty:
        return gpd.GeoDataFrame(columns=expected_cols, geometry="geometry", crs=CRS_GEOGRAPHIC)

    clean = ensure_crs(points_gdf, CRS_GEOGRAPHIC)
    valid_geom = (~clean.geometry.isna()) & (~clean.geometry.is_empty) & clean.geometry.is_valid
    clean = clean.loc[valid_geom].copy()
    if clean.empty:
        return gpd.GeoDataFrame(columns=expected_cols, geometry="geometry", crs=CRS_GEOGRAPHIC)

    if "latitude" not in clean.columns:
        clean["latitude"] = clean.geometry.y.round(6)
    else:
        clean["latitude"] = pd.to_numeric(clean["latitude"], errors="coerce").fillna(clean.geometry.y).round(6)
    if "longitude" not in clean.columns:
        clean["longitude"] = clean.geometry.x.round(6)
    else:
        clean["longitude"] = pd.to_numeric(clean["longitude"], errors="coerce").fillna(clean.geometry.x).round(6)

    for stale_col in ("zone_id", "zone_name", "zone_type"):
        if stale_col in clean.columns:
            clean = clean.drop(columns=[stale_col])

    if zones_gdf is not None and not zones_gdf.empty:
        join_res = assign_points_to_zones(clean, zones_gdf, predicate="intersects", id_col=id_col)
        clean = join_res.all_points.copy()
    else:
        clean["zone_id"] = pd.NA
        clean["zone_name"] = "Outside defined zones"
        clean["zone_type"] = "outside"

    clean["zone_name"] = clean["zone_name"].fillna("Outside defined zones").astype(str)
    clean["zone_type"] = clean["zone_type"].fillna("outside").astype(str)
    return gpd.GeoDataFrame(clean, geometry="geometry", crs=CRS_GEOGRAPHIC)


def prepare_store_overlay_data(
    stores_gdf: gpd.GeoDataFrame,
    zones_gdf: gpd.GeoDataFrame | None = None,
) -> gpd.GeoDataFrame:
    """Prepare existing store locations (own vs competitor) in EPSG:4326 for map overlay."""
    expected_cols = [
        "store_id",
        "store_name",
        "store_type",
        "store_area",
        "store_color",
        "latitude",
        "longitude",
        "zone_id",
        "zone_name",
        "zone_type",
        "geometry",
    ]
    prepared = _prepare_point_overlay_layer(
        stores_gdf, zones_gdf=zones_gdf, id_col="store_id", expected_cols=expected_cols
    )
    if prepared.empty:
        return prepared

    if "store_id" not in prepared.columns:
        prepared["store_id"] = [f"S{idx + 1:03d}" for idx in range(len(prepared))]
    if "store_name" not in prepared.columns:
        prepared["store_name"] = prepared["store_id"].astype(str)
    if "store_area" not in prepared.columns:
        prepared["store_area"] = prepared["zone_name"]
    else:
        prepared["store_area"] = prepared["store_area"].fillna(prepared["zone_name"]).astype(str)

    if "store_type" not in prepared.columns:
        prepared["store_type"] = "unknown"
    else:
        prepared["store_type"] = (
            prepared["store_type"].fillna("unknown").astype(str).str.strip().replace("", "unknown").str.lower()
        )
    prepared["store_color"] = prepared["store_type"].map(get_store_color)
    return gpd.GeoDataFrame(prepared, geometry="geometry", crs=CRS_GEOGRAPHIC)


def prepare_candidate_overlay_data(
    candidates_gdf: gpd.GeoDataFrame,
    zones_gdf: gpd.GeoDataFrame | None = None,
) -> gpd.GeoDataFrame:
    """Prepare proposed candidate sites in EPSG:4326 for distinct map overlay."""
    expected_cols = [
        "candidate_id",
        "candidate_name",
        "area_name",
        "estimated_monthly_rent_inr",
        "candidate_color",
        "latitude",
        "longitude",
        "zone_id",
        "zone_name",
        "zone_type",
        "geometry",
    ]
    prepared = _prepare_point_overlay_layer(
        candidates_gdf, zones_gdf=zones_gdf, id_col="candidate_id", expected_cols=expected_cols
    )
    if prepared.empty:
        return prepared

    if "candidate_id" not in prepared.columns:
        prepared["candidate_id"] = [f"C{idx + 1:03d}" for idx in range(len(prepared))]
    if "candidate_name" not in prepared.columns:
        prepared["candidate_name"] = prepared["candidate_id"].astype(str)
    if "area_name" not in prepared.columns:
        prepared["area_name"] = prepared["zone_name"]
    else:
        prepared["area_name"] = prepared["area_name"].fillna(prepared["zone_name"]).astype(str)
    if "estimated_monthly_rent_inr" in prepared.columns:
        prepared["estimated_monthly_rent_inr"] = pd.to_numeric(
            prepared["estimated_monthly_rent_inr"], errors="coerce"
        )
    else:
        prepared["estimated_monthly_rent_inr"] = pd.NA
    prepared["candidate_color"] = CANDIDATE_SITE_COLOR
    return gpd.GeoDataFrame(prepared, geometry="geometry", crs=CRS_GEOGRAPHIC)
