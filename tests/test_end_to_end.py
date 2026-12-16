"""End-to-end integration tests connecting ingestion, validation, analytics, scoring, and UI (Day 26)."""

from __future__ import annotations

import sys
from pathlib import Path

from geopulse import run_geopulse_pipeline
from geopulse.config import DEFAULT_SCORING_WEIGHTS

APP_DIR = Path(__file__).resolve().parents[1] / "app"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from ui_shared import apply_geopulse_filters, load_base_geospatial_bundle, load_cached_recommendations


def test_end_to_end_geopulse_pipeline_and_exports(tmp_path: Path) -> None:
    res = run_geopulse_pipeline(output_dir=tmp_path, save_outputs=True)

    # 1. Validation passed across all 4 sample datasets
    assert all(val is not None and val.passed for val in res["validation"].values())
    assert res["notes"] == []

    # 2. Spatial join & footfall aggregation intact
    assert res["join_summary"]["total_points"] == 60_000
    assert res["join_summary"]["matched_points"] == 60_000
    assert res["kpis"]["total_observations"] == 60_000
    assert res["kpis"]["unique_devices"] == 100
    assert res["kpis"]["zones_in_scope"] == 8
    assert res["kpis"]["zones_with_traffic"] == 3

    # 3. Ranked candidate recommendations connected cleanly
    recs = res["recommendations"]
    assert len(recs) == 8
    assert list(recs["rank"]) == list(range(1, 9))
    assert (recs["score_status"] == "Complete").all()
    assert recs.iloc[0]["candidate_id"] == "C004"
    assert recs.iloc[0]["recommendation_label"] == "Review with Overlap Caution"

    # 4. CSV exports saved cleanly to tmp_path
    expected_files = (
        "points_with_zones.csv",
        "unmatched_points.csv",
        "zone_footfall_hourly.csv",
        "daily_footfall.csv",
        "zone_summary.csv",
        "zone_type_summary.csv",
        "candidate_recommendations.csv",
    )
    for filename in expected_files:
        assert (tmp_path / filename).exists(), f"Missing exported output: {filename}"


def test_end_to_end_pipeline_handles_missing_inputs_and_matches_dashboard(tmp_path: Path) -> None:
    empty_dir = tmp_path / "empty_data"
    empty_dir.mkdir()
    empty_res = run_geopulse_pipeline(data_dir=empty_dir, save_outputs=False)
    assert len(empty_res["notes"]) == 4
    assert empty_res["kpis"]["total_observations"] == 0
    assert empty_res["recommendations"].empty

    # Verify CLI pipeline and Streamlit cached helpers produce identical numbers
    cli_res = run_geopulse_pipeline(save_outputs=False)
    load_base_geospatial_bundle.clear()
    load_cached_recommendations.clear()
    bundle = load_base_geospatial_bundle()
    ui_overview = apply_geopulse_filters(bundle)
    ui_recs = load_cached_recommendations(tuple(DEFAULT_SCORING_WEIGHTS.items()))

    assert ui_overview["kpis"]["total_observations"] == cli_res["kpis"]["total_observations"]
    assert ui_overview["kpis"]["unique_devices"] == cli_res["kpis"]["unique_devices"]
    assert list(ui_recs["ranked_df"]["candidate_id"]) == list(cli_res["recommendations"]["candidate_id"])
