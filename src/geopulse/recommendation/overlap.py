"""Store proximity and shared-zone catchment overlap proxy indicator (Day 24).

Guardrail:
- Proximity distances, 500 m trade-area buffer intersections, and shared-zone
  counts are strictly **estimated overlap risk proxies** computed in a projected
  metric CRS (`EPSG:32643`).
- They do **not** measure verified customer transfers, lost revenue, or proven
  sales cannibalization (which would require transaction-level store data).
"""

from __future__ import annotations

from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd

from geopulse.config import CRS_GEOGRAPHIC, CRS_PROJECTED
from geopulse.spatial.spatial_join import assign_points_to_zones
from geopulse.spatial.zone_detection import ensure_crs, to_projected_crs
from geopulse.utils.logging_config import get_logger

logger = get_logger(__name__)

DEFAULT_CATCHMENT_RADIUS_M = 500.0
DEFAULT_HIGH_OVERLAP_DISTANCE_M = 300.0
DEFAULT_MEDIUM_OVERLAP_DISTANCE_M = 600.0
# For equal 500 m circular catchments, a single store at 300 m already overlaps
# 62.38% of area (and 28.48% at 600 m). Setting High >= 70% and Medium >= 30%
# ensures distance rules catch single-store proximity while buffer-% rules
# specifically catch multi-store catchment encirclement beyond those distances.
DEFAULT_HIGH_BUFFER_OVERLAP_PCT = 70.0
DEFAULT_MEDIUM_BUFFER_OVERLAP_PCT = 30.0
OVERLAP_PROXY_METRIC_LABEL = (
    "Proximity & shared-zone overlap risk proxy (not proven sales cannibalization)"
)
OVERLAP_PROXY_DISCLAIMER = (
    "Estimated proximity and shared-zone overlap proxy in EPSG:32643. "
    "Does not represent confirmed pedestrian visits or proven sales cannibalization."
)

OUTPUT_COLUMNS: list[str] = [
    "candidate_id",
    "candidate_name",
    "area_name",
    "zone_id",
    "zone_name",
    "zone_type",
    "zone_total_observations",
    "nearest_own_store_id",
    "nearest_own_store_m",
    "nearest_competitor_store_id",
    "nearest_competitor_store_m",
    "nearest_any_store_id",
    "nearest_any_store_type",
    "nearest_any_store_m",
    "own_stores_within_radius",
    "competitors_within_radius",
    "total_stores_within_radius",
    "own_buffer_overlap_pct",
    "any_store_buffer_overlap_pct",
    "same_zone_own_stores",
    "same_zone_competitor_stores",
    "competitive_density_proxy",
    "overlap_risk_proxy",
    "overlap_metric_type",
    "overlap_explanation",
]


def _clean_valid_points(gdf: gpd.GeoDataFrame, target_crs: str) -> gpd.GeoDataFrame:
    """Ensure CRS and drop null, empty, or invalid geometries."""
    if gdf.empty:
        return gpd.GeoDataFrame(gdf.iloc[0:0].copy(), geometry="geometry", crs=target_crs)
    ensured = ensure_crs(gdf, target_crs)
    valid_mask = (~ensured.geometry.isna()) & (~ensured.geometry.is_empty) & ensured.geometry.is_valid
    return ensured.loc[valid_mask].copy()


def _nearest_store_info(
    point_geom: Any,
    stores_proj: gpd.GeoDataFrame,
    id_col: str = "store_id",
) -> tuple[Any, float]:
    """Return (nearest_store_id, distance_m) for a projected point and store subset."""
    if stores_proj.empty:
        return pd.NA, float("nan")
    dists = stores_proj.geometry.distance(point_geom)
    min_idx = dists.idxmin()
    min_dist = round(float(dists.loc[min_idx]), 1)
    store_id = stores_proj.loc[min_idx, id_col] if id_col in stores_proj.columns else min_idx
    return str(store_id), min_dist


def _buffer_overlap_pct(
    candidate_buffer: Any,
    stores_union_geom: Any,
) -> float:
    """Compute percentage of a candidate's circular catchment buffer overlapping store buffers."""
    if stores_union_geom is None or stores_union_geom.is_empty or candidate_buffer.area <= 0.0:
        return 0.0
    inter_area = float(candidate_buffer.intersection(stores_union_geom).area)
    return round(min(100.0, max(0.0, (inter_area / float(candidate_buffer.area)) * 100.0)), 1)


def _classify_competitive_density(comp_count: float | int | None) -> str:
    if comp_count is None or pd.isna(comp_count):
        return "Unavailable"
    n = int(comp_count)
    if n >= 15:
        return "High"
    if n >= 5:
        return "Moderate"
    return "Low"


def _classify_own_overlap_risk(
    nearest_own_m: float,
    own_buffer_pct: float | Any,
    same_zone_own: int | Any,
    high_distance_m: float,
    medium_distance_m: float,
    high_buffer_overlap_pct: float = DEFAULT_HIGH_BUFFER_OVERLAP_PCT,
    medium_buffer_overlap_pct: float = DEFAULT_MEDIUM_BUFFER_OVERLAP_PCT,
) -> str:
    """Classify estimated brand catchment overlap risk tier from metric proxy inputs.

    Tiers (for default 500 m catchment):
    - Unavailable: no own stores available in scope.
    - High: nearest_own_m < 300 m OR cumulative own 500 m buffer overlap >= 70%.
    - Medium: not High, and (nearest_own_m < 600 m OR buffer overlap >= 30% OR same_zone_own > 0).
    - Low: nearest_own_m >= 600 m AND buffer overlap < 30% AND same_zone_own == 0.
    """
    if pd.isna(nearest_own_m):
        return "Unavailable"
    buf_pct = 0.0 if pd.isna(own_buffer_pct) else float(own_buffer_pct)
    same_z = 0 if pd.isna(same_zone_own) else int(same_zone_own)

    if nearest_own_m < high_distance_m or buf_pct >= high_buffer_overlap_pct:
        return "High"
    if nearest_own_m < medium_distance_m or buf_pct >= medium_buffer_overlap_pct or same_z > 0:
        return "Medium"
    return "Low"


def _build_overlap_explanation(row_data: dict[str, Any], radius_m: float) -> str:
    """Format a plain-English proxy explanation clearly noting it is an indicator."""
    risk = str(row_data["overlap_risk_proxy"])
    z_id = row_data["zone_id"]
    z_obs = row_data["zone_total_observations"]
    zone_note = (
        f"outside defined zones"
        if pd.isna(z_id)
        else (
            f"zero-traffic zone {z_id}"
            if pd.notna(z_obs) and int(z_obs) == 0
            else f"zone {z_id}"
        )
    )

    if risk == "Unavailable":
        comp_cnt = row_data["competitors_within_radius"]
        if pd.isna(row_data["nearest_any_store_m"]):
            return (
                "No existing store records available in scope; catchment overlap proxy is unavailable "
                "(not proven sales cannibalization)."
            )
        return (
            f"No existing brand ('own') stores available in scope (in {zone_note}; "
            f"{int(comp_cnt) if pd.notna(comp_cnt) else 0} competitor stores within {int(radius_m)} m). "
            "Brand overlap proxy is unavailable; proximity metrics do not prove sales cannibalization."
        )

    own_m = float(row_data["nearest_own_store_m"])
    own_id = row_data["nearest_own_store_id"]
    buf_pct = float(row_data["own_buffer_overlap_pct"])
    same_z_own = row_data["same_zone_own_stores"]
    same_z_text = (
        f"{int(same_z_own)} own store(s) in {zone_note}"
        if pd.notna(same_z_own)
        else zone_note
    )
    return (
        f"{risk} proximity overlap proxy: {own_m:.1f} m from nearest own store {own_id} "
        f"({buf_pct:.1f}% of {int(radius_m)} m catchment overlaps existing brand buffers; "
        f"{same_z_text}). Estimated overlap risk indicator only, not proven sales cannibalization."
    )


def compute_store_overlap_proxy(
    candidates_gdf: gpd.GeoDataFrame,
    stores_gdf: gpd.GeoDataFrame | None = None,
    zones_gdf: gpd.GeoDataFrame | None = None,
    zone_summary_df: pd.DataFrame | None = None,
    *,
    catchment_radius_m: float = DEFAULT_CATCHMENT_RADIUS_M,
    high_risk_distance_m: float = DEFAULT_HIGH_OVERLAP_DISTANCE_M,
    medium_risk_distance_m: float = DEFAULT_MEDIUM_OVERLAP_DISTANCE_M,
    high_buffer_overlap_pct: float = DEFAULT_HIGH_BUFFER_OVERLAP_PCT,
    medium_buffer_overlap_pct: float = DEFAULT_MEDIUM_BUFFER_OVERLAP_PCT,
    geographic_crs: str = CRS_GEOGRAPHIC,
    projected_crs: str = CRS_PROJECTED,
) -> pd.DataFrame:
    """Compute metric distance, buffer intersection, and shared-zone overlap proxies.

    Parameters
    ----------
    candidates_gdf:
        Candidate site GeoDataFrame (points). Invalid/missing geometries are dropped cleanly.
    stores_gdf:
        Existing stores GeoDataFrame with optional ``store_type`` (``own`` / ``competitor``).
        When missing or empty, overlap risk is explicitly marked ``"Unavailable"``.
    zones_gdf:
        Optional zone polygons used to compute shared-zone store presence.
    zone_summary_df:
        Optional output of ``summarize_zones()`` used to attach observed zone traffic context.
    """
    if catchment_radius_m <= 0.0:
        raise ValueError("catchment_radius_m must be positive.")
    if high_risk_distance_m < 0.0 or medium_risk_distance_m < high_risk_distance_m:
        raise ValueError("Distance thresholds must satisfy 0 <= high_risk_distance_m <= medium_risk_distance_m.")
    if not (0.0 <= medium_buffer_overlap_pct <= high_buffer_overlap_pct <= 100.0):
        raise ValueError(
            "Buffer overlap thresholds must satisfy 0 <= medium_buffer_overlap_pct <= high_buffer_overlap_pct <= 100."
        )

    if candidates_gdf.empty:
        return pd.DataFrame(columns=OUTPUT_COLUMNS)

    clean_candidates = _clean_valid_points(candidates_gdf, geographic_crs)
    if clean_candidates.empty:
        return pd.DataFrame(columns=OUTPUT_COLUMNS)

    if "candidate_id" not in clean_candidates.columns:
        clean_candidates["candidate_id"] = [f"C{i + 1:03d}" for i in range(len(clean_candidates))]
    if "candidate_name" not in clean_candidates.columns:
        clean_candidates["candidate_name"] = clean_candidates["candidate_id"].astype(str)
    if "area_name" not in clean_candidates.columns:
        clean_candidates["area_name"] = ""

    for stale_col in ("zone_id", "zone_name", "zone_type"):
        if stale_col in clean_candidates.columns:
            clean_candidates = clean_candidates.drop(columns=[stale_col])

    has_zones = zones_gdf is not None and not zones_gdf.empty
    if has_zones:
        cand_join = assign_points_to_zones(
            clean_candidates, zones_gdf, predicate="intersects", id_col="candidate_id"
        )
        cand_geo = cand_join.all_points.copy()
    else:
        cand_geo = clean_candidates.copy()
        cand_geo["zone_id"] = pd.NA
        cand_geo["zone_name"] = "Outside defined zones"
        cand_geo["zone_type"] = "outside"

    cand_geo["zone_name"] = cand_geo["zone_name"].fillna("Outside defined zones").astype(str)
    cand_geo["zone_type"] = cand_geo["zone_type"].fillna("outside").astype(str)

    traffic_lookup: dict[Any, int] = {}
    if (
        zone_summary_df is not None
        and not zone_summary_df.empty
        and {"zone_id", "total_observations"}.issubset(zone_summary_df.columns)
    ):
        traffic_lookup = (
            zone_summary_df[["zone_id", "total_observations"]]
            .drop_duplicates(subset=["zone_id"])
            .set_index("zone_id")["total_observations"]
            .to_dict()
        )

    clean_stores = (
        _clean_valid_points(stores_gdf, geographic_crs)
        if stores_gdf is not None and not stores_gdf.empty
        else gpd.GeoDataFrame(columns=["store_id", "store_type", "geometry"], geometry="geometry", crs=geographic_crs)
    )

    if not clean_stores.empty:
        if "store_id" not in clean_stores.columns:
            clean_stores["store_id"] = [f"S{i + 1:03d}" for i in range(len(clean_stores))]
        if "store_type" not in clean_stores.columns:
            clean_stores["store_type"] = "unknown"
        else:
            clean_stores["store_type"] = (
                clean_stores["store_type"].fillna("unknown").astype(str).str.strip().replace("", "unknown").str.lower()
            )
        if has_zones:
            for stale_col in ("zone_id", "zone_name", "zone_type"):
                if stale_col in clean_stores.columns:
                    clean_stores = clean_stores.drop(columns=[stale_col])
            stores_join = assign_points_to_zones(
                clean_stores, zones_gdf, predicate="intersects", id_col="store_id"
            )
            stores_geo = stores_join.all_points.copy()
        else:
            stores_geo = clean_stores.copy()
            stores_geo["zone_id"] = pd.NA
    else:
        stores_geo = clean_stores.copy()
        stores_geo["zone_id"] = pd.NA

    cand_proj = to_projected_crs(cand_geo, projected_crs=projected_crs)
    stores_proj = (
        to_projected_crs(stores_geo, projected_crs=projected_crs)
        if not stores_geo.empty
        else gpd.GeoDataFrame(columns=list(stores_geo.columns), geometry="geometry", crs=projected_crs)
    )

    own_stores_proj = (
        stores_proj.loc[stores_proj["store_type"] == "own"]
        if not stores_proj.empty
        else stores_proj
    )
    comp_stores_proj = (
        stores_proj.loc[stores_proj["store_type"] == "competitor"]
        if not stores_proj.empty
        else stores_proj
    )

    own_union = (
        own_stores_proj.geometry.buffer(catchment_radius_m).union_all()
        if not own_stores_proj.empty
        else None
    )
    any_union = (
        stores_proj.geometry.buffer(catchment_radius_m).union_all()
        if not stores_proj.empty
        else None
    )

    rows: list[dict[str, Any]] = []
    for _, c_row in cand_proj.iterrows():
        c_geom = c_row.geometry
        c_buffer = c_geom.buffer(catchment_radius_m)
        z_id = c_row["zone_id"] if pd.notna(c_row.get("zone_id")) else pd.NA
        z_obs = (
            int(traffic_lookup[z_id])
            if pd.notna(z_id) and z_id in traffic_lookup and pd.notna(traffic_lookup[z_id])
            else pd.NA
        )

        own_id, own_m = _nearest_store_info(c_geom, own_stores_proj)
        comp_id, comp_m = _nearest_store_info(c_geom, comp_stores_proj)
        any_id, any_m = _nearest_store_info(c_geom, stores_proj)
        if pd.notna(any_id) and not stores_proj.empty:
            any_type = str(
                stores_proj.loc[stores_proj["store_id"].astype(str) == str(any_id), "store_type"].iloc[0]
            )
        else:
            any_type = pd.NA

        if not stores_proj.empty:
            any_within = int((stores_proj.geometry.distance(c_geom) <= catchment_radius_m).sum())
            any_buf_pct: float | Any = _buffer_overlap_pct(c_buffer, any_union)
        else:
            any_within = pd.NA
            any_buf_pct = pd.NA

        if not own_stores_proj.empty:
            own_within = int((own_stores_proj.geometry.distance(c_geom) <= catchment_radius_m).sum())
            own_buf_pct: float | Any = _buffer_overlap_pct(c_buffer, own_union)
        else:
            own_within = pd.NA
            own_buf_pct = pd.NA

        if not comp_stores_proj.empty:
            comp_within = int((comp_stores_proj.geometry.distance(c_geom) <= catchment_radius_m).sum())
        else:
            comp_within = pd.NA

        if pd.notna(z_id) and not stores_proj.empty:
            same_z_own: int | Any = int(
                ((own_stores_proj["zone_id"] == z_id) & own_stores_proj["zone_id"].notna()).sum()
            ) if not own_stores_proj.empty else 0
            same_z_comp: int | Any = int(
                ((comp_stores_proj["zone_id"] == z_id) & comp_stores_proj["zone_id"].notna()).sum()
            ) if not comp_stores_proj.empty else 0
        elif pd.notna(z_id) and stores_proj.empty:
            same_z_own = pd.NA
            same_z_comp = pd.NA
        else:
            same_z_own = pd.NA
            same_z_comp = pd.NA

        risk_tier = _classify_own_overlap_risk(
            nearest_own_m=own_m,
            own_buffer_pct=own_buf_pct,
            same_zone_own=same_z_own,
            high_distance_m=high_risk_distance_m,
            medium_distance_m=medium_risk_distance_m,
            high_buffer_overlap_pct=high_buffer_overlap_pct,
            medium_buffer_overlap_pct=medium_buffer_overlap_pct,
        )
        comp_density_tier = _classify_competitive_density(comp_within)

        row_dict: dict[str, Any] = {
            "candidate_id": str(c_row["candidate_id"]),
            "candidate_name": str(c_row["candidate_name"]),
            "area_name": str(c_row.get("area_name", "")),
            "zone_id": z_id,
            "zone_name": str(c_row["zone_name"]),
            "zone_type": str(c_row["zone_type"]),
            "zone_total_observations": z_obs,
            "nearest_own_store_id": own_id,
            "nearest_own_store_m": own_m if not np.isnan(own_m) else pd.NA,
            "nearest_competitor_store_id": comp_id,
            "nearest_competitor_store_m": comp_m if not np.isnan(comp_m) else pd.NA,
            "nearest_any_store_id": any_id,
            "nearest_any_store_type": any_type,
            "nearest_any_store_m": any_m if not np.isnan(any_m) else pd.NA,
            "own_stores_within_radius": own_within,
            "competitors_within_radius": comp_within,
            "total_stores_within_radius": any_within,
            "own_buffer_overlap_pct": own_buf_pct,
            "any_store_buffer_overlap_pct": any_buf_pct,
            "same_zone_own_stores": same_z_own,
            "same_zone_competitor_stores": same_z_comp,
            "competitive_density_proxy": comp_density_tier,
            "overlap_risk_proxy": risk_tier,
            "overlap_metric_type": OVERLAP_PROXY_METRIC_LABEL,
        }
        row_dict["overlap_explanation"] = _build_overlap_explanation(row_dict, catchment_radius_m)
        rows.append(row_dict)

    return pd.DataFrame(rows)[OUTPUT_COLUMNS]
