"""Point-in-polygon spatial join assigning mobility observations to zones (Day 10)."""

from __future__ import annotations

from dataclasses import dataclass

import geopandas as gpd

from geopulse.config import CRS_GEOGRAPHIC
from geopulse.spatial.zone_detection import ensure_crs, inspect_and_fix_geometries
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
