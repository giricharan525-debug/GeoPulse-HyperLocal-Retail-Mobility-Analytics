"""End-to-end GeoPulse workflow orchestrator (Day 26).

Connects ingestion, validation, spatial join, footfall aggregation, and
candidate suitability scoring + overlap proxy ranking into one reproducible flow.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import geopandas as gpd
import pandas as pd

from geopulse.analytics.footfall import aggregate_hourly_footfall
from geopulse.analytics.zone_summary import (
    compute_dashboard_kpis,
    compute_hourly_profile,
    summarize_by_zone_type,
    summarize_daily_footfall,
    summarize_zones,
)
from geopulse.config import CRS_GEOGRAPHIC, CRS_PROJECTED, PROCESSED_DATA_DIR, SAMPLE_DATA_DIR
from geopulse.data.load_data import (
    load_candidate_sites,
    load_mobility_points,
    load_stores,
    load_zones,
)
from geopulse.data.validate_data import (
    ValidationResult,
    validate_candidate_sites,
    validate_mobility_points,
    validate_stores,
    validate_zones,
)
from geopulse.recommendation.ranking import rank_and_explain_candidates
from geopulse.spatial.spatial_join import assign_points_to_zones
from geopulse.utils.logging_config import get_logger

logger = get_logger(__name__)


def _load_optional_dataset(
    path: Path,
    loader_fn: Any,
    validator_fn: Any | None,
    name: str,
    *,
    is_zones: bool = False,
) -> tuple[Any, ValidationResult | None, str]:
    """Safely load and validate a dataset, returning a clear status note when absent."""
    if not path.exists():
        return None, None, f"Missing {path.name}."
    try:
        loaded = loader_fn(path)
    except Exception as exc:
        return None, None, f"Failed to load {path.name}: {exc}"

    if loaded is None or len(loaded) == 0:
        return loaded, None, f"{path.name} is empty."

    validation: ValidationResult | None = None
    if validator_fn is not None:
        raw_df = loaded if is_zones else pd.DataFrame(loaded.drop(columns=["geometry"], errors="ignore"))
        validation = validator_fn(raw_df)
        if not validation.passed:
            logger.warning("%s validation reported errors: %s", name, validation.errors)
    return loaded, validation, ""


def run_geopulse_pipeline(
    data_dir: Path = SAMPLE_DATA_DIR,
    output_dir: Path = PROCESSED_DATA_DIR,
    *,
    weights: Mapping[str, float] | None = None,
    missing_mode: str = "renormalize",
    save_outputs: bool = False,
    geographic_crs: str = CRS_GEOGRAPHIC,
    projected_crs: str = CRS_PROJECTED,
) -> dict[str, Any]:
    """Run the complete GeoPulse pipeline from raw/sample files to ranked recommendations."""
    zones_gdf, zones_val, zones_note = _load_optional_dataset(
        data_dir / "zones.geojson",
        lambda p: load_zones(p, crs=geographic_crs),
        validate_zones,
        "zones",
        is_zones=True,
    )
    mobility_gdf, mobility_val, mobility_note = _load_optional_dataset(
        data_dir / "mobility_points.csv",
        lambda p: load_mobility_points(p, as_gdf=True, crs=geographic_crs),
        validate_mobility_points,
        "mobility_points",
    )
    stores_gdf, stores_val, stores_note = _load_optional_dataset(
        data_dir / "stores.csv",
        lambda p: load_stores(p, as_gdf=True, crs=geographic_crs),
        validate_stores,
        "stores",
    )
    candidates_gdf, candidates_val, candidates_note = _load_optional_dataset(
        data_dir / "candidate_sites.csv",
        lambda p: load_candidate_sites(p, as_gdf=True, crs=geographic_crs),
        validate_candidate_sites,
        "candidate_sites",
    )

    notes = [n for n in (zones_note, mobility_note, stores_note, candidates_note) if n]
    validation = {
        "zones": zones_val,
        "mobility_points": mobility_val,
        "stores": stores_val,
        "candidate_sites": candidates_val,
    }

    has_zones = zones_gdf is not None and not zones_gdf.empty
    has_mobility = mobility_gdf is not None and not mobility_gdf.empty

    if has_zones and has_mobility:
        join_res = assign_points_to_zones(mobility_gdf, zones_gdf, predicate="intersects")
        all_points = join_res.all_points
        unmatched_points = join_res.unmatched_points
        join_summary = join_res.summary
        hourly_df = aggregate_hourly_footfall(join_res.matched_points)
    else:
        all_points = gpd.GeoDataFrame()
        unmatched_points = gpd.GeoDataFrame()
        join_summary = {
            "total_points": int(len(mobility_gdf)) if mobility_gdf is not None else 0,
            "matched_points": 0,
            "unmatched_points": int(len(mobility_gdf)) if mobility_gdf is not None else 0,
            "match_rate_pct": 0.0,
            "boundary_ties_deduplicated": 0,
            "predicate": "intersects",
            "repaired_zone_geometries": 0,
        }
        hourly_df = aggregate_hourly_footfall(pd.DataFrame())

    daily_df = summarize_daily_footfall(hourly_df)
    hourly_profile_df = compute_hourly_profile(hourly_df)
    zone_summary_df = summarize_zones(
        hourly_df,
        zones_gdf=zones_gdf if has_zones else None,
    )
    zone_type_summary_df = summarize_by_zone_type(
        hourly_df,
        zones_gdf=zones_gdf if has_zones else None,
    )
    kpis = compute_dashboard_kpis(
        hourly_df,
        zones_gdf=zones_gdf if has_zones else None,
        zone_summary_df=zone_summary_df,
        matched_points_df=(
            all_points.loc[all_points["zone_id"].notna()] if not all_points.empty and "zone_id" in all_points.columns else None
        ),
        unmatched_points=int(join_summary.get("unmatched_points", 0)),
    )

    if candidates_gdf is not None and not candidates_gdf.empty:
        recommendations_df = rank_and_explain_candidates(
            candidates_gdf,
            zones_gdf=zones_gdf if has_zones else None,
            zone_summary_df=zone_summary_df if not zone_summary_df.empty else None,
            stores_gdf=stores_gdf if stores_gdf is not None and not stores_gdf.empty else None,
            weights=weights,
            missing_mode=missing_mode,
            geographic_crs=geographic_crs,
            projected_crs=projected_crs,
        )
    else:
        recommendations_df = rank_and_explain_candidates(
            gpd.GeoDataFrame(columns=["candidate_id", "geometry"], geometry="geometry", crs=geographic_crs),
            weights=weights,
            missing_mode=missing_mode,
            geographic_crs=geographic_crs,
            projected_crs=projected_crs,
        )

    if save_outputs:
        output_dir.mkdir(parents=True, exist_ok=True)
        if not all_points.empty:
            all_points.drop(columns=["geometry"], errors="ignore").to_csv(
                output_dir / "points_with_zones.csv", index=False
            )
            unmatched_points.drop(columns=["geometry"], errors="ignore").to_csv(
                output_dir / "unmatched_points.csv", index=False
            )
        hourly_df.to_csv(output_dir / "zone_footfall_hourly.csv", index=False)
        daily_df.to_csv(output_dir / "daily_footfall.csv", index=False)
        zone_summary_df.to_csv(output_dir / "zone_summary.csv", index=False)
        zone_type_summary_df.to_csv(output_dir / "zone_type_summary.csv", index=False)

        export_recs = recommendations_df.copy()
        if "missing_factors" in export_recs.columns:
            export_recs["missing_factors"] = export_recs["missing_factors"].apply(
                lambda items: ",".join(items) if isinstance(items, list) else str(items)
            )
        if "factor_breakdown" in export_recs.columns:
            export_recs["factor_breakdown"] = export_recs["factor_breakdown"].apply(
                lambda obj: json.dumps(obj) if isinstance(obj, dict) else str(obj)
            )
        export_recs.to_csv(output_dir / "candidate_recommendations.csv", index=False)
        logger.info("Saved end-to-end GeoPulse outputs to %s", output_dir)

    return {
        "validation": validation,
        "notes": notes,
        "join_summary": join_summary,
        "hourly": hourly_df,
        "daily": daily_df,
        "hourly_profile": hourly_profile_df,
        "zone_summary": zone_summary_df,
        "zone_type_summary": zone_type_summary_df,
        "kpis": kpis,
        "recommendations": recommendations_df,
    }


def main() -> None:
    res = run_geopulse_pipeline(save_outputs=True)
    print("Validation:")
    for name, val in res["validation"].items():
        status = "PASSED" if (val is not None and val.passed) else "MISSING/FAILED"
        rows = val.row_count if val is not None else 0
        print(f"  - {name}: {status} ({rows} rows)")
    print("\nJoin QA Summary:", res["join_summary"])
    print("KPIs:", {k: res["kpis"][k] for k in ("total_observations", "unique_devices", "zones_with_traffic", "zones_in_scope", "busiest_zone_name", "peak_hour_label")})
    print("\nRanked Candidate Recommendations:")
    cols = [
        "rank",
        "candidate_id",
        "zone_id",
        "total_score",
        "overlap_risk_proxy",
        "recommendation_label",
        "score_status",
    ]
    print(res["recommendations"][[c for c in cols if c in res["recommendations"].columns]].to_string(index=False))


if __name__ == "__main__":
    main()
