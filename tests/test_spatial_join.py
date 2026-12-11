"""Tests for Day 9 CRS/geometry validation and Day 10 point-in-polygon spatial join."""

from __future__ import annotations

import geopandas as gpd
import pytest
from shapely.geometry import Point, Polygon

from geopulse.config import CRS_GEOGRAPHIC, CRS_PROJECTED
from geopulse.spatial.spatial_join import (
    assign_points_to_zones,
    prepare_candidate_overlay_data,
    prepare_store_overlay_data,
)
from geopulse.spatial.zone_detection import (
    CANDIDATE_SITE_COLOR,
    DEFAULT_STORE_COLOR,
    DEFAULT_ZONE_COLOR,
    STORE_TYPE_COLORS,
    ZONE_TYPE_COLORS,
    compute_zone_areas_km2,
    ensure_crs,
    filter_zones_by_type,
    get_store_color,
    get_zone_color,
    inspect_and_fix_geometries,
    prepare_zone_map_data,
)


def _sample_two_adjacent_zones() -> gpd.GeoDataFrame:
    z1 = Polygon([(77.20, 28.60), (77.21, 28.60), (77.21, 28.61), (77.20, 28.61), (77.20, 28.60)])
    z2 = Polygon([(77.21, 28.60), (77.22, 28.60), (77.22, 28.61), (77.21, 28.61), (77.21, 28.60)])
    return gpd.GeoDataFrame(
        {
            "zone_id": ["Z1", "Z2"],
            "zone_name": ["Zone One", "Zone Two"],
            "zone_type": ["commercial", "residential"],
        },
        geometry=[z1, z2],
        crs=CRS_GEOGRAPHIC,
    )


def test_spatial_join_inside_outside_and_boundary_cases() -> None:
    zones = _sample_two_adjacent_zones()
    points = gpd.GeoDataFrame(
        {
            "point_id": ["P_IN", "P_OUT", "P_BOUNDARY"],
            "timestamp": ["2025-01-01 10:00:00"] * 3,
        },
        geometry=[
            Point(77.205, 28.605),  # strictly inside Z1
            Point(77.250, 28.650),  # outside all zones
            Point(77.210, 28.605),  # exact shared boundary between Z1 and Z2
        ],
        crs=CRS_GEOGRAPHIC,
    )

    res_intersects = assign_points_to_zones(points, zones, predicate="intersects")
    assert res_intersects.summary["total_points"] == 3
    assert res_intersects.summary["matched_points"] == 2
    assert res_intersects.summary["unmatched_points"] == 1
    assert res_intersects.summary["boundary_ties_deduplicated"] == 1

    by_id = res_intersects.all_points.set_index("point_id")
    assert by_id.loc["P_IN", "zone_id"] == "Z1"
    assert by_id.loc["P_BOUNDARY", "zone_id"] == "Z1"
    assert by_id.loc["P_OUT", "zone_id"] != by_id.loc["P_OUT", "zone_id"]  # NaN

    # With strict interior predicate 'within', boundary point is unmatched
    res_within = assign_points_to_zones(points, zones, predicate="within")
    assert res_within.summary["matched_points"] == 1
    assert res_within.summary["unmatched_points"] == 2


def test_spatial_join_rejects_invalid_predicate_and_handles_empty_inputs() -> None:
    zones = _sample_two_adjacent_zones()
    empty_pts = gpd.GeoDataFrame({"point_id": []}, geometry=[], crs=CRS_GEOGRAPHIC)

    res = assign_points_to_zones(empty_pts, zones)
    assert res.summary["total_points"] == 0
    assert res.matched_points.empty

    with pytest.raises(ValueError, match="Unsupported spatial predicate"):
        assign_points_to_zones(empty_pts, zones, predicate="touches")


def test_geometry_inspection_repairs_invalid_polygon_and_computes_area() -> None:
    bowtie = Polygon([(77.20, 28.60), (77.21, 28.61), (77.21, 28.60), (77.20, 28.61), (77.20, 28.60)])
    gdf = gpd.GeoDataFrame(
        {"zone_id": ["Z_BAD"], "zone_type": ["commercial"]},
        geometry=[bowtie],
        crs=CRS_GEOGRAPHIC,
    )
    repaired_gdf, qa = inspect_and_fix_geometries(gdf, repair=True)
    assert qa["invalid_before"] == 1
    assert qa["repaired"] == 1
    assert qa["remaining_invalid"] == 0
    assert repaired_gdf.geometry.is_valid.all()

    with_area = compute_zone_areas_km2(_sample_two_adjacent_zones(), projected_crs=CRS_PROJECTED)
    assert (with_area["area_km2"] > 0).all()


def test_filter_zones_by_type_and_ensure_crs() -> None:
    zones = _sample_two_adjacent_zones()
    no_crs = gpd.GeoDataFrame(zones.drop(columns="geometry"), geometry=zones.geometry, crs=None)
    fixed = ensure_crs(no_crs, CRS_GEOGRAPHIC)
    assert fixed.crs.to_string() == CRS_GEOGRAPHIC

    comm = filter_zones_by_type(zones, ["Commercial"])
    assert len(comm) == 1
    assert comm.iloc[0]["zone_id"] == "Z1"
    assert len(filter_zones_by_type(zones, None)) == 2


def test_spatial_join_deduplicates_by_row_preserving_duplicate_point_ids() -> None:
    zones = _sample_two_adjacent_zones()
    points = gpd.GeoDataFrame(
        {
            "point_id": ["DUP_ID", "DUP_ID"],
            "timestamp": ["2025-01-01 10:00:00", "2025-01-01 11:00:00"],
        },
        geometry=[
            Point(77.210, 28.605),  # boundary tie between Z1 and Z2
            Point(77.215, 28.605),  # strictly inside Z2
        ],
        crs=CRS_GEOGRAPHIC,
    )
    res = assign_points_to_zones(points, zones, predicate="intersects")
    assert res.summary["total_points"] == 2
    assert res.summary["matched_points"] == 2
    assert res.summary["boundary_ties_deduplicated"] == 1
    assert list(res.all_points["zone_id"]) == ["Z1", "Z2"]


def test_zone_colors_and_prepare_zone_map_data() -> None:
    import json
    import pandas as pd

    assert get_zone_color("Commercial ") == ZONE_TYPE_COLORS["commercial"]
    assert get_zone_color("mixed-use") == ZONE_TYPE_COLORS["mixed-use"]
    assert get_zone_color(None) == DEFAULT_ZONE_COLOR
    assert get_zone_color("park") == DEFAULT_ZONE_COLOR

    zones = gpd.GeoDataFrame(
        {
            "zone_id": ["Z1", "Z2"],
            "zone_name": ["Zone 1", "Unlabelled Zone"],
            "zone_type": ["commercial", None],
        },
        geometry=[
            Polygon([(77.20, 28.60), (77.21, 28.60), (77.21, 28.61), (77.20, 28.61), (77.20, 28.60)]),
            Polygon([(77.22, 28.60), (77.23, 28.60), (77.23, 28.61), (77.22, 28.61), (77.22, 28.60)]),
        ],
        crs=CRS_GEOGRAPHIC,
    )
    summary_df = pd.DataFrame(
        {
            "zone_id": ["Z1", "Z2"],
            "total_observations": [150, 0],
            "active_days": [5, 0],
            "avg_daily_observations": [30.0, 0.0],
            "avg_hourly_observations": [12.5, 0.0],
            "peak_hour": pd.Series([13, pd.NA], dtype="Int64"),
            "observations_per_km2": [100.0, 0.0],
        }
    )

    map_gdf = prepare_zone_map_data(zones, zone_summary_df=summary_df)
    assert map_gdf.crs.to_string() == CRS_GEOGRAPHIC
    assert list(map_gdf["zone_type"]) == ["commercial", "unknown"]
    assert list(map_gdf["zone_color"]) == [ZONE_TYPE_COLORS["commercial"], DEFAULT_ZONE_COLOR]
    assert list(map_gdf["peak_hour_label"]) == ["13:00", "No traffic"]
    assert json.loads(map_gdf.to_json())["type"] == "FeatureCollection"

    empty_map = prepare_zone_map_data(zones.iloc[0:0].copy())
    assert empty_map.empty


def test_prepare_store_and_candidate_overlay_data_handles_zones_invalid_and_empty() -> None:
    import pandas as pd

    zones = _sample_two_adjacent_zones()

    stores = gpd.GeoDataFrame(
        {
            "store_id": ["S1", "S2", "S_OUT", "S_BAD"],
            "store_name": ["Own Inside", "Comp Outside", "Outside", "Empty Geom"],
            "store_type": ["Own", "competitor", None, "own"],
        },
        geometry=[
            Point(77.205, 28.605),  # inside Z1
            Point(77.215, 28.605),  # inside Z2
            Point(77.300, 28.700),  # outside zones
            None,                   # invalid null geometry dropped cleanly
        ],
        crs=CRS_GEOGRAPHIC,
    )
    stores_prep = prepare_store_overlay_data(stores, zones_gdf=zones).set_index("store_id")
    assert list(stores_prep.index) == ["S1", "S2", "S_OUT"]
    assert stores_prep.loc["S1", "store_color"] == STORE_TYPE_COLORS["own"]
    assert stores_prep.loc["S2", "store_color"] == STORE_TYPE_COLORS["competitor"]
    assert stores_prep.loc["S_OUT", "store_color"] == DEFAULT_STORE_COLOR
    assert stores_prep.loc["S1", "zone_id"] == "Z1"
    assert pd.isna(stores_prep.loc["S_OUT", "zone_id"])
    assert stores_prep.loc["S_OUT", "zone_name"] == "Outside defined zones"

    candidates = gpd.GeoDataFrame(
        {
            "candidate_id": ["C1", "C2"],
            "candidate_name": ["Site One", "Site Outside"],
            "area_name": ["Central", "Edge"],
            "estimated_monthly_rent_inr": ["250000", "bad"],
        },
        geometry=[Point(77.205, 28.605), Point(77.300, 28.700)],
        crs=CRS_GEOGRAPHIC,
    )
    cand_prep = prepare_candidate_overlay_data(candidates, zones_gdf=zones).set_index("candidate_id")
    assert list(cand_prep.index) == ["C1", "C2"]
    assert cand_prep.loc["C1", "candidate_color"] == CANDIDATE_SITE_COLOR
    assert cand_prep.loc["C1", "zone_id"] == "Z1"
    assert float(cand_prep.loc["C1", "estimated_monthly_rent_inr"]) == 250000.0
    assert pd.isna(cand_prep.loc["C2", "estimated_monthly_rent_inr"])
    assert cand_prep.loc["C2", "zone_name"] == "Outside defined zones"

    assert prepare_store_overlay_data(stores.iloc[0:0].copy(), zones_gdf=zones).empty
    assert prepare_candidate_overlay_data(candidates.iloc[0:0].copy(), zones_gdf=zones).empty
    assert get_store_color("own") == STORE_TYPE_COLORS["own"]
    assert get_store_color(None) == DEFAULT_STORE_COLOR

