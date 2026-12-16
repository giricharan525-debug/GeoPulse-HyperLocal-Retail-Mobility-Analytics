"""Comprehensive Day 27 edge-case tests for GeoPulse.

Covers:
1. Invalid coordinates (out-of-range, non-numeric, NaN, all-invalid rows)
2. Missing / malformed timestamps and out-of-range hours
3. Empty zones (empty GeoJSON / empty GeoDataFrame across pipeline & UI loaders)
4. Duplicate IDs and duplicate rows (mobility points, validation, candidate ranking)
5. No candidate sites (missing file, empty CSV, all-invalid candidate geometries)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Point, Polygon

from geopulse import run_geopulse_pipeline
from geopulse.analytics.footfall import aggregate_hourly_footfall
from geopulse.analytics.zone_summary import compute_dashboard_kpis, summarize_zones
from geopulse.config import CRS_GEOGRAPHIC, DEFAULT_SCORING_WEIGHTS
from geopulse.data.load_data import load_candidate_sites, load_mobility_points, load_zones
from geopulse.data.validate_data import (
    validate_candidate_sites,
    validate_mobility_points,
    validate_zones,
)
from geopulse.recommendation import (
    compute_store_overlap_proxy,
    rank_and_explain_candidates,
    score_candidate_sites,
)
from geopulse.spatial.spatial_join import assign_points_to_zones
from geopulse.spatial.zone_detection import prepare_zone_map_data

APP_DIR = Path(__file__).resolve().parents[1] / "app"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from ui_shared import load_base_geospatial_bundle, load_cached_recommendations


def _one_zone_gdf() -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame(
        {
            "zone_id": ["Z1"],
            "zone_name": ["Test Hub"],
            "zone_type": ["commercial"],
        },
        geometry=[Polygon([(77.20, 28.60), (77.22, 28.60), (77.22, 28.62), (77.20, 28.62), (77.20, 28.60)])],
        crs=CRS_GEOGRAPHIC,
    )


def test_edge_case_invalid_coordinates_across_loader_pipeline_and_validation(tmp_path: Path) -> None:
    # Missing/non-numeric/out-of-range coordinates dropped cleanly by loaders
    mob_path = tmp_path / "mobility_points.csv"
    mob_path.write_text(
        "point_id,device_id,timestamp,latitude,longitude,source_type\n"
        "P_BAD_LAT,D1,2025-01-01 10:00:00,91.5,77.21,synthetic\n"
        "P_BAD_LON,D2,2025-01-01 10:00:00,28.61,-181.2,synthetic\n"
        "P_NAN,D3,2025-01-01 10:00:00,bad_lat,77.21,synthetic\n"
        "P_OK,D4,2025-01-01 10:00:00,28.61,77.21,synthetic\n",
        encoding="utf-8",
    )
    loaded_mob = load_mobility_points(mob_path, as_gdf=True)
    assert list(loaded_mob["point_id"]) == ["P_OK"]

    val_mob = validate_mobility_points(pd.read_csv(mob_path))
    assert not val_mob.passed
    assert val_mob.checks["invalid_latitudes"] == 2
    assert val_mob.checks["invalid_longitudes"] == 1

    # All-invalid candidate coordinates survive without crash and return empty scored results
    cand_path = tmp_path / "candidate_sites.csv"
    cand_path.write_text(
        "candidate_id,candidate_name,latitude,longitude,area_name,estimated_monthly_rent_inr\n"
        "C_BAD,Bad Site,120.0,200.0,Nowhere,100000\n",
        encoding="utf-8",
    )
    loaded_cands = load_candidate_sites(cand_path, as_gdf=True)
    assert loaded_cands.empty
    assert not validate_candidate_sites(pd.read_csv(cand_path)).passed

    # End-to-end pipeline handles directory where candidate/store/mobility coords are all invalid
    (tmp_path / "zones.geojson").write_text(
        json.dumps(
            {
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "properties": {"zone_id": "Z1", "zone_name": "Hub", "zone_type": "commercial"},
                        "geometry": {
                            "type": "Polygon",
                            "coordinates": [[[77.20, 28.60], [77.22, 28.60], [77.22, 28.62], [77.20, 28.62], [77.20, 28.60]]],
                        },
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "stores.csv").write_text(
        "store_id,store_name,latitude,longitude,store_type\nS1,Bad Store,-95.0,77.21,own\n",
        encoding="utf-8",
    )
    mob_all_bad = tmp_path / "mob_bad"
    mob_all_bad.mkdir()
    (mob_all_bad / "zones.geojson").write_text((tmp_path / "zones.geojson").read_text(encoding="utf-8"), encoding="utf-8")
    (mob_all_bad / "mobility_points.csv").write_text(
        "point_id,device_id,timestamp,latitude,longitude,source_type\nP1,D1,2025-01-01 10:00:00,99.0,77.2,synthetic\n",
        encoding="utf-8",
    )
    (mob_all_bad / "stores.csv").write_text((tmp_path / "stores.csv").read_text(encoding="utf-8"), encoding="utf-8")
    (mob_all_bad / "candidate_sites.csv").write_text(cand_path.read_text(encoding="utf-8"), encoding="utf-8")

    res = run_geopulse_pipeline(data_dir=mob_all_bad, save_outputs=False)
    assert res["kpis"]["total_observations"] == 0
    assert res["recommendations"].empty
    assert len(res["notes"]) == 3


def test_edge_case_missing_and_malformed_timestamps_and_hours(tmp_path: Path) -> None:
    # Missing 'timestamp' column raises explicit ValueError instead of raw KeyError
    missing_ts_csv = tmp_path / "missing_ts.csv"
    missing_ts_csv.write_text("point_id,latitude,longitude,source_type\nP1,28.61,77.21,synthetic\n", encoding="utf-8")
    with pytest.raises(ValueError, match="timestamp"):
        load_mobility_points(missing_ts_csv)

    # Unparseable & null timestamps are dropped cleanly while valid rows aggregate
    mixed_ts_csv = tmp_path / "mixed_ts.csv"
    mixed_ts_csv.write_text(
        "point_id,device_id,timestamp,latitude,longitude,source_type\n"
        "P1,D1,,28.61,77.21,synthetic\n"
        "P2,D2,not-a-timestamp,28.61,77.21,synthetic\n"
        "P3,D3,2025-01-01 14:30:00,28.61,77.21,synthetic\n",
        encoding="utf-8",
    )
    raw_df = pd.read_csv(mixed_ts_csv)
    val = validate_mobility_points(raw_df)
    assert not val.passed
    assert val.checks["invalid_timestamps"] == 2

    loaded = load_mobility_points(mixed_ts_csv, as_gdf=True)
    assert list(loaded["point_id"]) == ["P3"]

    # Date+hour aggregation drops bad/out-of-range hours cleanly without IntCastingNaNError
    joined_bad_hours = pd.DataFrame(
        {
            "zone_id": ["Z1", "Z1", "Z1", "Z1"],
            "zone_name": ["Hub"] * 4,
            "zone_type": ["commercial"] * 4,
            "date": ["2025-01-01", "2025-01-01", "2025-01-01", ""],
            "hour": [10, "bad_hour", 25, 11],
            "device_id": ["D1", "D2", "D3", "D4"],
        }
    )
    hourly = aggregate_hourly_footfall(joined_bad_hours)
    assert len(hourly) == 1
    assert int(hourly.iloc[0]["hour"]) == 10
    assert int(hourly.iloc[0]["observation_count"]) == 1

    all_bad_hours = aggregate_hourly_footfall(joined_bad_hours.iloc[1:].copy())
    assert all_bad_hours.empty


def test_edge_case_empty_zones_across_spatial_analytics_and_ui(tmp_path: Path) -> None:
    empty_zones_path = tmp_path / "zones.geojson"
    empty_zones_path.write_text(json.dumps({"type": "FeatureCollection", "features": []}), encoding="utf-8")

    empty_zones_gdf = load_zones(empty_zones_path)
    assert empty_zones_gdf.empty
    assert not validate_zones(empty_zones_gdf).passed
    assert prepare_zone_map_data(empty_zones_gdf).empty
    assert summarize_zones(pd.DataFrame(), zones_gdf=empty_zones_gdf).empty

    # Spatial join against empty zones retains all input points as unmatched without crash
    pts = gpd.GeoDataFrame(
        {"point_id": ["P1", "P2"], "timestamp": ["2025-01-01 10:00:00", "2025-01-01 11:00:00"]},
        geometry=[Point(77.21, 28.61), Point(77.22, 28.62)],
        crs=CRS_GEOGRAPHIC,
    )
    join_res = assign_points_to_zones(pts, empty_zones_gdf)
    assert join_res.summary["total_points"] == 2
    assert join_res.summary["matched_points"] == 0
    assert join_res.summary["unmatched_points"] == 2
    assert len(join_res.unmatched_points) == 2

    # UI bundle and recommendation loader handle empty zones gracefully
    load_base_geospatial_bundle.clear()
    bundle_res = load_base_geospatial_bundle(tmp_path)
    assert not bundle_res["ok"]

    (tmp_path / "candidate_sites.csv").write_text(
        "candidate_id,candidate_name,latitude,longitude,area_name,estimated_monthly_rent_inr\n"
        "C1,Standalone Site,28.61,77.21,Central,250000\n",
        encoding="utf-8",
    )
    load_cached_recommendations.clear()
    rec_res = load_cached_recommendations(tuple(DEFAULT_SCORING_WEIGHTS.items()), data_dir=tmp_path)
    assert rec_res["ok"]
    assert len(rec_res["ranked_df"]) == 1
    assert "zone_suitability" in rec_res["ranked_df"].iloc[0]["missing_factors"]


def test_edge_case_duplicate_records_and_duplicate_ids() -> None:
    zones = _one_zone_gdf()

    # Exact duplicate mobility rows flagged in validation and safely aggregated
    dup_mob_df = pd.DataFrame(
        {
            "point_id": ["P1", "P1"],
            "device_id": ["D1", "D1"],
            "timestamp": ["2025-01-01 10:05:00", "2025-01-01 10:15:00"],
            "latitude": [28.61, 28.61],
            "longitude": [77.21, 77.21],
            "source_type": ["synthetic", "synthetic"],
        }
    )
    val = validate_mobility_points(dup_mob_df)
    assert not val.passed
    assert val.checks["duplicate_ids"] == 1

    # Duplicate exact rows warning
    exact_dup_df = pd.concat([dup_mob_df.iloc[[0]], dup_mob_df.iloc[[0]]], ignore_index=True)
    exact_val = validate_mobility_points(exact_dup_df)
    assert exact_val.checks["duplicate_rows"] == 1

    # Spatial join & KPIs preserve distinct rows and deduplicate device count
    pts_gdf = gpd.GeoDataFrame(dup_mob_df, geometry=gpd.points_from_xy(dup_mob_df["longitude"], dup_mob_df["latitude"]), crs=CRS_GEOGRAPHIC)
    joined = assign_points_to_zones(pts_gdf, zones)
    hourly = aggregate_hourly_footfall(joined.matched_points)
    kpis = compute_dashboard_kpis(hourly, zones_gdf=zones, matched_points_df=joined.matched_points)
    assert kpis["total_observations"] == 2
    assert kpis["unique_devices"] == 1

    # Duplicate candidate_id in rank_and_explain_candidates must NOT Cartesian-explode (2 -> 2, not 4)
    dup_cands = gpd.GeoDataFrame(
        {
            "candidate_id": ["C_DUP", "C_DUP"],
            "candidate_name": ["Site A", "Site B"],
            "area_name": ["North", "South"],
            "estimated_monthly_rent_inr": [200_000, 350_000],
        },
        geometry=[Point(77.21, 28.61), Point(77.25, 28.65)],
        crs=CRS_GEOGRAPHIC,
    )
    ranked = rank_and_explain_candidates(dup_cands, zones_gdf=zones)
    assert len(ranked) == 2
    assert list(ranked["candidate_id"]) == ["C_DUP", "C_DUP"]
    assert list(ranked["rank"]) == [1, 2]
    assert set(ranked["candidate_name"]) == {"Site A", "Site B"}


def test_edge_case_no_candidate_sites_across_pipeline_and_ui(tmp_path: Path) -> None:
    zones = _one_zone_gdf()

    # Empty candidates CSV (header only) fails validation cleanly and returns empty outputs
    empty_cand_path = tmp_path / "candidate_sites.csv"
    empty_cand_path.write_text(
        "candidate_id,candidate_name,latitude,longitude,area_name,estimated_monthly_rent_inr\n",
        encoding="utf-8",
    )
    raw_cands = pd.read_csv(empty_cand_path)
    val_cand = validate_candidate_sites(raw_cands)
    assert not val_cand.passed
    assert "empty" in " ".join(val_cand.errors).lower()

    empty_cands_gdf = load_candidate_sites(empty_cand_path, as_gdf=True)
    assert empty_cands_gdf.empty
    assert score_candidate_sites(empty_cands_gdf, zones_gdf=zones).empty
    assert compute_store_overlap_proxy(empty_cands_gdf, zones_gdf=zones).empty
    assert rank_and_explain_candidates(empty_cands_gdf, zones_gdf=zones).empty

    # Valid zones + empty candidates through pipeline & UI recommendation loader
    (tmp_path / "zones.geojson").write_text(zones.to_json(), encoding="utf-8")
    pipe_res = run_geopulse_pipeline(data_dir=tmp_path, save_outputs=False)
    assert pipe_res["recommendations"].empty
    assert "candidate_sites.csv is empty." in pipe_res["notes"]

    load_cached_recommendations.clear()
    ui_rec_res = load_cached_recommendations(tuple(DEFAULT_SCORING_WEIGHTS.items()), data_dir=tmp_path)
    assert not ui_rec_res["ok"]
    assert "empty" in ui_rec_res["message"].lower()

    # Missing candidate_sites.csv entirely
    empty_cand_path.unlink()
    pipe_missing = run_geopulse_pipeline(data_dir=tmp_path, save_outputs=False)
    assert pipe_missing["recommendations"].empty
    assert "Missing candidate_sites.csv." in pipe_missing["notes"]
