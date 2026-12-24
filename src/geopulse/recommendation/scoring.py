"""Transparent 0-100 candidate site suitability scoring with factor breakdown (Day 23).

Implements the scoring specification defined in SCORING_METHODOLOGY.md:
- Geographic coordinates (`EPSG:4326`) are used for point-in-polygon zone lookup.
- Local projected CRS (`EPSG:32643`) is used for all metric distance calculations.
- Each factor is normalized to [0, 100] before weighting, and missing factors are
  tracked explicitly via renormalization or strict-incomplete mode rather than
  silently coerced to zero.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd

from geopulse.config import CRS_GEOGRAPHIC, CRS_PROJECTED, DEFAULT_SCORING_WEIGHTS
from geopulse.spatial.spatial_join import assign_points_to_zones
from geopulse.spatial.zone_detection import ensure_crs, to_projected_crs
from geopulse.utils.logging_config import get_logger

logger = get_logger(__name__)

FACTOR_KEYS: tuple[str, ...] = (
    "zone_suitability",
    "footfall_level",
    "own_store_distance",
    "competitor_context",
    "rent_cost",
)

DEFAULT_ZONE_TYPE_SCORES: dict[str, float] = {
    "commercial": 95.0,
    "mixed-use": 80.0,
    "residential": 45.0,
    "industrial": 20.0,
}

DEFAULT_OWN_LOW_OVERLAP_M = 300.0
DEFAULT_OWN_HIGH_CLEARANCE_M = 1000.0
DEFAULT_COMPETITOR_RADIUS_M = 500.0
DEFAULT_COMPETITOR_SATURATION_CAP = 20
DEFAULT_MIN_WEIGHT_COVERAGE = 0.60
VALID_FOOTFALL_SCALE_SCOPES = {"zones", "candidates"}


def normalize_scoring_weights(
    weights: Mapping[str, float] | None = None,
) -> dict[str, float]:
    """Validate and normalize candidate scoring weights so active keys sum to 1.0."""
    raw = dict(DEFAULT_SCORING_WEIGHTS if weights is None else weights)
    unknown = set(raw.keys()) - set(FACTOR_KEYS)
    if unknown:
        raise ValueError(f"Unknown scoring weight keys: {sorted(unknown)}")

    cleaned: dict[str, float] = {}
    for key in FACTOR_KEYS:
        val = float(raw.get(key, 0.0))
        if val < 0.0 or not np.isfinite(val):
            raise ValueError(f"Weight for '{key}' must be a non-negative finite number, got {val}.")
        cleaned[key] = val

    total = sum(cleaned.values())
    if total <= 0.0:
        raise ValueError("Sum of scoring weights must be positive.")

    return {key: round(cleaned[key] / total, 6) for key in FACTOR_KEYS}


def _min_max_normalize(
    series: pd.Series,
    *,
    higher_is_better: bool = True,
    zero_all_score: float = 0.0,
    constant_nonzero_score: float = 50.0,
) -> pd.Series:
    """Normalize valid numeric values in a Series to [0, 100], preserving missing entries."""
    numeric = pd.to_numeric(series, errors="coerce")
    result = pd.Series(np.nan, index=series.index, dtype="float64")
    valid_mask = numeric.notna() & np.isfinite(numeric)
    if not valid_mask.any():
        return result

    valid_vals = numeric.loc[valid_mask]
    v_min = float(valid_vals.min())
    v_max = float(valid_vals.max())

    if v_max == v_min:
        fill_val = zero_all_score if v_max == 0.0 else constant_nonzero_score
        result.loc[valid_mask] = fill_val
        return result

    if higher_is_better:
        scaled = 100.0 * (valid_vals - v_min) / (v_max - v_min)
    else:
        scaled = 100.0 * (v_max - valid_vals) / (v_max - v_min)

    result.loc[valid_mask] = scaled.clip(0.0, 100.0).round(2)
    return result


def score_own_store_distance(
    distance_m: float | None,
    low_overlap_m: float = DEFAULT_OWN_LOW_OVERLAP_M,
    high_clearance_m: float = DEFAULT_OWN_HIGH_CLEARANCE_M,
) -> float | None:
    """Convert distance (meters) from nearest own store into a 0-100 score."""
    if distance_m is None or pd.isna(distance_m) or not np.isfinite(distance_m):
        return None
    dist = max(0.0, float(distance_m))
    if high_clearance_m <= low_overlap_m:
        raise ValueError("high_clearance_m must be greater than low_overlap_m.")

    if dist < low_overlap_m:
        score = 30.0 * (dist / low_overlap_m) if low_overlap_m > 0 else 0.0
    elif dist < high_clearance_m:
        score = 30.0 + 70.0 * ((dist - low_overlap_m) / (high_clearance_m - low_overlap_m))
    else:
        score = 100.0
    return round(float(np.clip(score, 0.0, 100.0)), 2)


def score_competitor_density(
    competitor_count: int | float | None,
    saturation_cap: int = DEFAULT_COMPETITOR_SATURATION_CAP,
) -> float | None:
    """Convert nearby competitor store count into a 0-100 saturation-adjusted score."""
    if competitor_count is None or pd.isna(competitor_count) or not np.isfinite(competitor_count):
        return None
    if saturation_cap <= 0:
        raise ValueError("saturation_cap must be positive.")
    count = max(0.0, float(competitor_count))
    score = 100.0 * max(0.0, 1.0 - (count / float(saturation_cap)))
    return round(score, 2)


def _compute_store_proximity_metrics(
    candidates_proj: gpd.GeoDataFrame,
    stores_gdf: gpd.GeoDataFrame | None,
    projected_crs: str,
    competitor_radius_m: float,
) -> tuple[pd.Series, pd.Series]:
    """Compute metric distance to nearest own store and competitor counts within radius."""
    own_dist = pd.Series(np.nan, index=candidates_proj.index, dtype="float64")
    comp_count = pd.Series(np.nan, index=candidates_proj.index, dtype="float64")

    if stores_gdf is None or stores_gdf.empty:
        return own_dist, comp_count

    clean_stores = stores_gdf.loc[
        (~stores_gdf.geometry.isna()) & (~stores_gdf.geometry.is_empty) & stores_gdf.geometry.is_valid
    ].copy()
    if clean_stores.empty:
        return own_dist, comp_count

    stores_proj = to_projected_crs(clean_stores, projected_crs=projected_crs)
    if "store_type" in stores_proj.columns:
        store_types = (
            stores_proj["store_type"].fillna("unknown").astype(str).str.strip().str.lower()
        )
    else:
        store_types = pd.Series("unknown", index=stores_proj.index)

    own_stores = stores_proj.loc[store_types == "own"]
    comp_stores = stores_proj.loc[store_types == "competitor"]

    if not own_stores.empty:
        for idx, geom in candidates_proj.geometry.items():
            own_dist.at[idx] = round(float(own_stores.geometry.distance(geom).min()), 2)

    if not comp_stores.empty:
        for idx, geom in candidates_proj.geometry.items():
            dists = comp_stores.geometry.distance(geom)
            comp_count.at[idx] = float(int((dists <= competitor_radius_m).sum()))

    return own_dist, comp_count


def score_candidate_sites(
    candidates_gdf: gpd.GeoDataFrame,
    zones_gdf: gpd.GeoDataFrame | None = None,
    zone_summary_df: pd.DataFrame | None = None,
    stores_gdf: gpd.GeoDataFrame | None = None,
    *,
    weights: Mapping[str, float] | None = None,
    zone_type_scores: Mapping[str, float] | None = None,
    footfall_col: str = "total_observations",
    footfall_scale_scope: str = "zones",
    own_low_overlap_m: float = DEFAULT_OWN_LOW_OVERLAP_M,
    own_high_clearance_m: float = DEFAULT_OWN_HIGH_CLEARANCE_M,
    competitor_radius_m: float = DEFAULT_COMPETITOR_RADIUS_M,
    competitor_saturation_cap: int = DEFAULT_COMPETITOR_SATURATION_CAP,
    missing_mode: str = "renormalize",
    min_weight_coverage: float = DEFAULT_MIN_WEIGHT_COVERAGE,
    geographic_crs: str = CRS_GEOGRAPHIC,
    projected_crs: str = CRS_PROJECTED,
) -> pd.DataFrame:
    """Score proposed candidate sites on a 0-100 scale with transparent factor breakdowns.

    Parameters
    ----------
    candidates_gdf:
        Candidate locations GeoDataFrame (points).
    zones_gdf:
        Zone polygons GeoDataFrame used for point-in-polygon zone attribution.
    zone_summary_df:
        Output of ``summarize_zones()`` containing zone-level traffic columns.
    stores_gdf:
        Existing store locations GeoDataFrame with ``store_type`` (``own`` / ``competitor``).
    weights:
        Optional override weights matching ``DEFAULT_SCORING_WEIGHTS`` keys.
    footfall_scale_scope:
        ``"zones"`` (default: scale footfall min-max bounds across all zones in
        ``zone_summary_df``, falling back to candidate values when unavailable) or
        ``"candidates"`` (scale purely across candidate rows' ``zone_observations``).
    missing_mode:
        ``"renormalize"`` (rescale available factor weights) or ``"strict"``
        (mark candidates with any missing factor as ``"Incomplete"`` and ``total_score = NA``).
    """
    if missing_mode not in {"renormalize", "strict"}:
        raise ValueError(f"Unsupported missing_mode '{missing_mode}'. Expected 'renormalize' or 'strict'.")
    if footfall_scale_scope not in VALID_FOOTFALL_SCALE_SCOPES:
        raise ValueError(
            f"Unsupported footfall_scale_scope '{footfall_scale_scope}'. "
            f"Expected one of {sorted(VALID_FOOTFALL_SCALE_SCOPES)}."
        )

    norm_weights = normalize_scoring_weights(weights)
    zone_scores_map = {
        str(k).strip().lower(): float(v)
        for k, v in (DEFAULT_ZONE_TYPE_SCORES if zone_type_scores is None else zone_type_scores).items()
    }

    output_columns = [
        "candidate_id",
        "candidate_name",
        "area_name",
        "zone_id",
        "zone_name",
        "zone_type",
        "zone_observations",
        "nearest_own_store_m",
        "competitors_within_500m",
        "estimated_monthly_rent_inr",
        "zone_suitability_score",
        "footfall_level_score",
        "own_store_distance_score",
        "competitor_context_score",
        "rent_cost_score",
        "zone_suitability_contribution",
        "footfall_level_contribution",
        "own_store_distance_contribution",
        "competitor_context_contribution",
        "rent_cost_contribution",
        "total_score",
        "available_weight_pct",
        "missing_factors",
        "missing_factor_count",
        "score_status",
        "factor_breakdown",
    ]
    if candidates_gdf.empty:
        return pd.DataFrame(columns=output_columns)

    geo_candidates = ensure_crs(candidates_gdf, geographic_crs)
    valid_geom = (~geo_candidates.geometry.isna()) & (~geo_candidates.geometry.is_empty) & geo_candidates.geometry.is_valid
    geo_candidates = geo_candidates.loc[valid_geom].copy()
    if geo_candidates.empty:
        return pd.DataFrame(columns=output_columns)

    if "candidate_id" not in geo_candidates.columns:
        geo_candidates["candidate_id"] = [f"C{i + 1:03d}" for i in range(len(geo_candidates))]
    if "candidate_name" not in geo_candidates.columns:
        geo_candidates["candidate_name"] = geo_candidates["candidate_id"].astype(str)
    if "area_name" not in geo_candidates.columns:
        geo_candidates["area_name"] = ""

    for stale_col in ("zone_id", "zone_name", "zone_type"):
        if stale_col in geo_candidates.columns:
            geo_candidates = geo_candidates.drop(columns=[stale_col])

    # 1. Assign each candidate to its intersecting zone in geographic CRS
    if zones_gdf is not None and not zones_gdf.empty:
        join_res = assign_points_to_zones(
            geo_candidates,
            zones_gdf,
            predicate="intersects",
            id_col="candidate_id",
        )
        enriched = join_res.all_points.copy()
    else:
        enriched = geo_candidates.copy()
        enriched["zone_id"] = pd.NA
        enriched["zone_name"] = "Outside defined zones"
        enriched["zone_type"] = pd.NA

    enriched["zone_name"] = enriched["zone_name"].fillna("Outside defined zones").astype(str)

    # 2. Attach zone footfall observations for candidates inside defined zones
    enriched["zone_observations"] = np.nan
    if (
        zone_summary_df is not None
        and not zone_summary_df.empty
        and {"zone_id", footfall_col}.issubset(zone_summary_df.columns)
    ):
        traffic_lookup = (
            zone_summary_df[["zone_id", footfall_col]]
            .drop_duplicates(subset=["zone_id"])
            .set_index("zone_id")[footfall_col]
        )
        matched_zone_mask = enriched["zone_id"].notna()
        enriched.loc[matched_zone_mask, "zone_observations"] = pd.to_numeric(
            enriched.loc[matched_zone_mask, "zone_id"].map(traffic_lookup),
            errors="coerce",
        )

    # 3. Compute metric store proximity in projected UTM CRS (EPSG:32643)
    proj_candidates = to_projected_crs(enriched, projected_crs=projected_crs)
    own_dist_m, comp_within_500m = _compute_store_proximity_metrics(
        proj_candidates,
        stores_gdf=stores_gdf,
        projected_crs=projected_crs,
        competitor_radius_m=competitor_radius_m,
    )
    enriched["nearest_own_store_m"] = own_dist_m.values
    enriched["competitors_within_500m"] = comp_within_500m.values

    # 4. Normalize each factor cleanly to 0-100 (preserving missing values as NaN)
    normalized_zone_types = (
        enriched["zone_type"].astype(str).str.strip().str.lower().where(enriched["zone_type"].notna(), "")
    )
    enriched["zone_suitability_score"] = normalized_zone_types.map(zone_scores_map)

    if footfall_scale_scope == "zones" and (
        zone_summary_df is not None
        and not zone_summary_df.empty
        and footfall_col in zone_summary_df.columns
    ):
        zone_vals = pd.to_numeric(zone_summary_df[footfall_col], errors="coerce")
        zone_vals = zone_vals.loc[zone_vals.notna() & np.isfinite(zone_vals)]
        if not zone_vals.empty:
            f_min = float(zone_vals.min())
            f_max = float(zone_vals.max())
            obs_num = pd.to_numeric(enriched["zone_observations"], errors="coerce")
            valid_obs = obs_num.notna() & np.isfinite(obs_num)
            footfall_scores = pd.Series(np.nan, index=enriched.index, dtype="float64")
            if valid_obs.any():
                if f_max == 0.0:
                    footfall_scores.loc[valid_obs] = 0.0
                elif f_max == f_min:
                    footfall_scores.loc[valid_obs] = 50.0
                else:
                    scaled = 100.0 * (obs_num.loc[valid_obs] - f_min) / (f_max - f_min)
                    footfall_scores.loc[valid_obs] = scaled.clip(0.0, 100.0).round(2)
            enriched["footfall_level_score"] = footfall_scores
        else:
            enriched["footfall_level_score"] = _min_max_normalize(
                enriched["zone_observations"],
                higher_is_better=True,
                zero_all_score=0.0,
                constant_nonzero_score=50.0,
            )
    else:
        enriched["footfall_level_score"] = _min_max_normalize(
            enriched["zone_observations"],
            higher_is_better=True,
            zero_all_score=0.0,
            constant_nonzero_score=50.0,
        )

    enriched["own_store_distance_score"] = enriched["nearest_own_store_m"].apply(
        lambda d: score_own_store_distance(
            d,
            low_overlap_m=own_low_overlap_m,
            high_clearance_m=own_high_clearance_m,
        )
    )

    enriched["competitor_context_score"] = enriched["competitors_within_500m"].apply(
        lambda c: score_competitor_density(c, saturation_cap=competitor_saturation_cap)
    )

    if "estimated_monthly_rent_inr" in enriched.columns:
        rent_series = pd.to_numeric(enriched["estimated_monthly_rent_inr"], errors="coerce")
        rent_series = rent_series.where(rent_series > 0, np.nan)
    else:
        rent_series = pd.Series(np.nan, index=enriched.index, dtype="float64")
    enriched["estimated_monthly_rent_inr"] = rent_series
    enriched["rent_cost_score"] = _min_max_normalize(
        rent_series,
        higher_is_better=False,
        zero_all_score=np.nan,
        constant_nonzero_score=50.0,
    )

    # 5. Aggregate weighted scores and build explicit factor breakdown per candidate
    records: list[dict[str, Any]] = []
    score_col_map = {key: f"{key}_score" for key in FACTOR_KEYS}

    for _, row in enriched.iterrows():
        factor_scores: dict[str, float | None] = {}
        missing_factors: list[str] = []
        available_weight = 0.0

        for key in FACTOR_KEYS:
            val = row[score_col_map[key]]
            if pd.isna(val) or not np.isfinite(float(val)):
                factor_scores[key] = None
                missing_factors.append(key)
            else:
                factor_scores[key] = round(float(val), 2)
                available_weight += norm_weights[key]

        available_weight_pct = round(available_weight * 100.0, 1)
        contributions: dict[str, float | None] = {key: None for key in FACTOR_KEYS}
        effective_weights: dict[str, float] = {key: 0.0 for key in FACTOR_KEYS}

        if missing_mode == "strict" and missing_factors:
            total_score: float | object = pd.NA
            score_status = "Incomplete"
        elif available_weight <= 0.0:
            total_score = pd.NA
            score_status = "Incomplete"
        else:
            weighted_sum = 0.0
            for key in FACTOR_KEYS:
                s_val = factor_scores[key]
                if s_val is not None and norm_weights[key] > 0.0:
                    eff_w = norm_weights[key] / available_weight
                    effective_weights[key] = round(eff_w, 6)
                    contrib = round(eff_w * s_val, 2)
                    contributions[key] = contrib
                    weighted_sum += eff_w * s_val
            total_score = round(weighted_sum, 2)
            if not missing_factors:
                score_status = "Complete"
            elif available_weight >= min_weight_coverage:
                score_status = "Partial (Renormalized)"
            else:
                score_status = "Low Coverage"

        breakdown = {
            key: {
                "score": factor_scores[key],
                "configured_weight": norm_weights[key],
                "effective_weight": effective_weights[key],
                "contribution": contributions[key],
                "missing": factor_scores[key] is None,
            }
            for key in FACTOR_KEYS
        }

        rec: dict[str, Any] = {
            "candidate_id": str(row["candidate_id"]),
            "candidate_name": str(row["candidate_name"]),
            "area_name": str(row.get("area_name", "")),
            "zone_id": row["zone_id"] if pd.notna(row.get("zone_id")) else pd.NA,
            "zone_name": str(row["zone_name"]),
            "zone_type": str(row["zone_type"]) if pd.notna(row.get("zone_type")) else "outside",
            "zone_observations": (
                int(row["zone_observations"]) if pd.notna(row["zone_observations"]) else pd.NA
            ),
            "nearest_own_store_m": (
                round(float(row["nearest_own_store_m"]), 1)
                if pd.notna(row["nearest_own_store_m"])
                else pd.NA
            ),
            "competitors_within_500m": (
                int(row["competitors_within_500m"])
                if pd.notna(row["competitors_within_500m"])
                else pd.NA
            ),
            "estimated_monthly_rent_inr": (
                round(float(row["estimated_monthly_rent_inr"]), 2)
                if pd.notna(row["estimated_monthly_rent_inr"])
                else pd.NA
            ),
            "total_score": total_score,
            "available_weight_pct": available_weight_pct,
            "missing_factors": missing_factors,
            "missing_factor_count": len(missing_factors),
            "score_status": score_status,
            "factor_breakdown": breakdown,
        }
        for key in FACTOR_KEYS:
            rec[f"{key}_score"] = factor_scores[key] if factor_scores[key] is not None else pd.NA
            rec[f"{key}_contribution"] = contributions[key] if contributions[key] is not None else pd.NA
        records.append(rec)

    scored_df = pd.DataFrame(records)[output_columns]
    scored_df["_sort_score"] = pd.to_numeric(scored_df["total_score"], errors="coerce")
    scored_df = (
        scored_df.sort_values(
            ["_sort_score", "candidate_id"],
            ascending=[False, True],
            na_position="last",
        )
        .drop(columns=["_sort_score"])
        .reset_index(drop=True)
    )
    logger.info(
        "Scored %d candidate sites (mode=%s, weights=%s).",
        len(scored_df),
        missing_mode,
        norm_weights,
    )
    return scored_df
