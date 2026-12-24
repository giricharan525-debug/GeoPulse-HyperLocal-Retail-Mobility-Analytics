"""Candidate site ranking, recommendation thresholds, and plain-English rationales (Day 25)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import geopandas as gpd
import pandas as pd

from geopulse.config import CRS_GEOGRAPHIC, CRS_PROJECTED
from geopulse.recommendation.overlap import (
    DEFAULT_CATCHMENT_RADIUS_M,
    DEFAULT_HIGH_BUFFER_OVERLAP_PCT,
    DEFAULT_HIGH_OVERLAP_DISTANCE_M,
    DEFAULT_MEDIUM_BUFFER_OVERLAP_PCT,
    DEFAULT_MEDIUM_OVERLAP_DISTANCE_M,
    compute_store_overlap_proxy,
)
from geopulse.recommendation.scoring import (
    DEFAULT_COMPETITOR_RADIUS_M,
    DEFAULT_COMPETITOR_SATURATION_CAP,
    DEFAULT_MIN_WEIGHT_COVERAGE,
    DEFAULT_OWN_HIGH_CLEARANCE_M,
    DEFAULT_OWN_LOW_OVERLAP_M,
    FACTOR_KEYS,
    score_candidate_sites,
)

HIGH_PRIORITY_SCORE_THRESHOLD = 65.0
WATCHLIST_SCORE_THRESHOLD = 50.0

FACTOR_LABELS: dict[str, str] = {
    "zone_suitability": "Zone Suitability",
    "footfall_level": "Footfall Level",
    "own_store_distance": "Own-Store Distance",
    "competitor_context": "Competitor Context",
    "rent_cost": "Rent Cost",
}

RECOMMENDATION_THRESHOLD_RULES: list[dict[str, str]] = [
    {
        "label": "High Priority Candidate",
        "rule": f"Total Score >= {HIGH_PRIORITY_SCORE_THRESHOLD:.0f} and Overlap Risk Proxy is not High",
        "tone": "green",
        "guidance": "Strong composite suitability without high own-brand catchment proximity overlap.",
    },
    {
        "label": "Review with Overlap Caution",
        "rule": f"Total Score >= {HIGH_PRIORITY_SCORE_THRESHOLD:.0f} and Overlap Risk Proxy is High",
        "tone": "amber",
        "guidance": "High demand/zoning score, but <300 m or >=70% 500 m buffer overlap with own stores requires format/cannibalization review.",
    },
    {
        "label": "Watchlist / Secondary Option",
        "rule": f"{WATCHLIST_SCORE_THRESHOLD:.0f} <= Total Score < {HIGH_PRIORITY_SCORE_THRESHOLD:.0f}",
        "tone": "blue",
        "guidance": "Moderate composite score; consider if strategic trade-area gaps or lower rent justify expansion.",
    },
    {
        "label": "Deprioritize (Low Score)",
        "rule": f"Total Score < {WATCHLIST_SCORE_THRESHOLD:.0f}",
        "tone": "gray",
        "guidance": "Lower composite suitability under active factor weights.",
    },
    {
        "label": "Low Coverage (Review Inputs)",
        "rule": "Available factor weight < 60% (score_status = Low Coverage)",
        "tone": "amber",
        "guidance": "Too few factors observed to compare reliably against fully scored sites.",
    },
    {
        "label": "Incomplete / Needs Data",
        "rule": "Strict mode missing factors or Total Score unavailable",
        "tone": "red",
        "guidance": "Missing required suitability inputs; collect data before ranking.",
    },
]


def classify_recommendation_label(
    total_score: object,
    overlap_risk_proxy: object,
    score_status: object,
) -> str:
    """Assign a transparent decision-support label using documented Day 25 thresholds."""
    status = str(score_status or "")
    if status == "Incomplete" or total_score is None or pd.isna(total_score):
        return "Incomplete / Needs Data"
    if status == "Low Coverage":
        return "Low Coverage (Review Inputs)"

    score = float(total_score)
    risk = str(overlap_risk_proxy or "Unavailable")
    if score >= HIGH_PRIORITY_SCORE_THRESHOLD:
        if risk == "High":
            return "Review with Overlap Caution"
        return "High Priority Candidate"
    if score >= WATCHLIST_SCORE_THRESHOLD:
        return "Watchlist / Secondary Option"
    return "Deprioritize (Low Score)"


def build_recommendation_rationale(row: Mapping[str, Any]) -> str:
    """Build a plain-English rationale summarizing drivers, missing inputs, and overlap proxy."""
    label = str(row.get("recommendation_label", ""))
    status = str(row.get("score_status", ""))
    total_score = row.get("total_score")
    risk = str(row.get("overlap_risk_proxy", "Unavailable"))
    missing = row.get("missing_factors") or []

    if total_score is None or pd.isna(total_score):
        missing_str = ", ".join(FACTOR_LABELS.get(f, f) for f in missing) if missing else "required inputs"
        return (
            f"{label}: score marked Incomplete because {missing_str} unavailable. "
            f"Overlap proxy status: {risk} (proximity indicator only, not proven lost sales)."
        )

    available_scores = {
        key: float(row[f"{key}_score"])
        for key in FACTOR_KEYS
        if row.get(f"{key}_score") is not None and not pd.isna(row.get(f"{key}_score"))
    }
    contributions = {
        key: float(row[f"{key}_contribution"])
        for key in FACTOR_KEYS
        if row.get(f"{key}_contribution") is not None and not pd.isna(row.get(f"{key}_contribution"))
    }

    parts: list[str] = [f"{label} ({float(total_score):.1f}/100, {status})."]
    if contributions:
        top_key = max(contributions, key=contributions.__getitem__)
        parts.append(
            f"Top driver: {FACTOR_LABELS[top_key]} "
            f"({available_scores[top_key]:.0f}/100, +{contributions[top_key]:.1f} pts)."
        )
    if available_scores:
        low_key = min(available_scores, key=available_scores.__getitem__)
        if available_scores[low_key] <= 50.0:
            parts.append(f"Limiting factor: {FACTOR_LABELS[low_key]} ({available_scores[low_key]:.0f}/100).")

    z_obs = row.get("zone_observations")
    z_id = row.get("zone_id")
    if pd.notna(z_id) and pd.notna(z_obs) and int(z_obs) == 0:
        parts.append(f"Located in zero-traffic zone {z_id} (0 observed GPS pings).")

    if missing:
        missing_names = ", ".join(FACTOR_LABELS.get(k, k) for k in missing)
        parts.append(f"Missing factor(s): {missing_names} ({float(row.get('available_weight_pct', 0.0)):.0f}% weight covered).")

    own_m = row.get("nearest_own_store_m")
    buf_pct = row.get("own_buffer_overlap_pct")
    if risk == "Unavailable":
        parts.append("Own-brand overlap proxy unavailable (no own stores in scope).")
    elif pd.notna(own_m) and pd.notna(buf_pct):
        parts.append(
            f"Overlap proxy: {risk} ({float(own_m):.1f} m from nearest own store, "
            f"{float(buf_pct):.1f}% 500 m buffer overlap; proxy only, not proven sales cannibalization)."
        )

    return " ".join(parts)


def rank_and_explain_candidates(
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
    catchment_radius_m: float = DEFAULT_CATCHMENT_RADIUS_M,
    high_risk_distance_m: float = DEFAULT_HIGH_OVERLAP_DISTANCE_M,
    medium_risk_distance_m: float = DEFAULT_MEDIUM_OVERLAP_DISTANCE_M,
    high_buffer_overlap_pct: float = DEFAULT_HIGH_BUFFER_OVERLAP_PCT,
    medium_buffer_overlap_pct: float = DEFAULT_MEDIUM_BUFFER_OVERLAP_PCT,
    missing_mode: str = "renormalize",
    min_weight_coverage: float = DEFAULT_MIN_WEIGHT_COVERAGE,
    geographic_crs: str = CRS_GEOGRAPHIC,
    projected_crs: str = CRS_PROJECTED,
) -> pd.DataFrame:
    """Score, attach overlap proxies, rank candidates, and generate rationales."""
    orig_id_map: dict[str, str] = {}
    work_candidates = candidates_gdf.copy()
    if (
        not work_candidates.empty
        and "candidate_id" in work_candidates.columns
        and work_candidates["candidate_id"].astype(str).duplicated().any()
    ):
        raw_ids = work_candidates["candidate_id"].astype(str).tolist()
        surrogate_ids = [f"__gp_cand_{idx:06d}__" for idx in range(len(work_candidates))]
        orig_id_map = dict(zip(surrogate_ids, raw_ids))
        work_candidates["candidate_id"] = surrogate_ids

    scored_df = score_candidate_sites(
        work_candidates,
        zones_gdf=zones_gdf,
        zone_summary_df=zone_summary_df,
        stores_gdf=stores_gdf,
        weights=weights,
        zone_type_scores=zone_type_scores,
        footfall_col=footfall_col,
        footfall_scale_scope=footfall_scale_scope,
        own_low_overlap_m=own_low_overlap_m,
        own_high_clearance_m=own_high_clearance_m,
        competitor_radius_m=competitor_radius_m,
        competitor_saturation_cap=competitor_saturation_cap,
        missing_mode=missing_mode,
        min_weight_coverage=min_weight_coverage,
        geographic_crs=geographic_crs,
        projected_crs=projected_crs,
    )
    overlap_df = compute_store_overlap_proxy(
        work_candidates,
        stores_gdf=stores_gdf,
        zones_gdf=zones_gdf,
        zone_summary_df=zone_summary_df,
        catchment_radius_m=catchment_radius_m,
        high_risk_distance_m=high_risk_distance_m,
        medium_risk_distance_m=medium_risk_distance_m,
        high_buffer_overlap_pct=high_buffer_overlap_pct,
        medium_buffer_overlap_pct=medium_buffer_overlap_pct,
        geographic_crs=geographic_crs,
        projected_crs=projected_crs,
    )

    extra_cols = [
        "rank",
        "recommendation_label",
        "recommendation_rationale",
    ]
    overlap_merge_cols = [
        col
        for col in overlap_df.columns
        if col not in scored_df.columns or col == "candidate_id"
    ]

    if scored_df.empty:
        all_cols = ["rank"] + list(scored_df.columns) + [c for c in overlap_merge_cols if c != "candidate_id"] + [
            "recommendation_label",
            "recommendation_rationale",
        ]
        return pd.DataFrame(columns=list(dict.fromkeys(all_cols)))

    merged = scored_df.merge(overlap_df[overlap_merge_cols], on="candidate_id", how="left")
    if orig_id_map:
        merged["candidate_id"] = merged["candidate_id"].map(orig_id_map).fillna(merged["candidate_id"])
    merged["rank"] = range(1, len(merged) + 1)
    merged["recommendation_label"] = [
        classify_recommendation_label(
            row.get("total_score"),
            row.get("overlap_risk_proxy"),
            row.get("score_status"),
        )
        for _, row in merged.iterrows()
    ]
    merged["recommendation_rationale"] = [
        build_recommendation_rationale(row) for _, row in merged.iterrows()
    ]

    ordered = ["rank"] + [c for c in merged.columns if c not in extra_cols] + [
        "recommendation_label",
        "recommendation_rationale",
    ]
    return merged[ordered].reset_index(drop=True)
