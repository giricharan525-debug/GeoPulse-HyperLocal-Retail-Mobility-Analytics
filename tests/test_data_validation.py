"""Tests for Day 7 data quality validation and Day 8 geospatial loading."""

from __future__ import annotations

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Polygon

from geopulse.config import CRS_GEOGRAPHIC
from geopulse.data.load_data import load_all_geospatial_data, points_from_dataframe
from geopulse.data.validate_data import (
    validate_all_sample_datasets,
    validate_candidate_sites,
    validate_mobility_points,
    validate_stores,
    validate_zones,
)


def test_all_sample_datasets_pass_validation() -> None:
    results = validate_all_sample_datasets()
    assert set(results.keys()) == {"zones", "mobility_points", "stores", "candidate_sites"}
    for name, res in results.items():
        assert res.passed, f"{name} failed validation: {res.errors}"


def test_load_all_geospatial_data_returns_expected_geodataframes() -> None:
    datasets = load_all_geospatial_data()
    assert len(datasets["zones"]) == 8
    assert len(datasets["mobility_points"]) == 60_000
    assert len(datasets["stores"]) == 150
    assert len(datasets["candidate_sites"]) == 8

    for name, gdf in datasets.items():
        assert isinstance(gdf, gpd.GeoDataFrame), f"{name} should be a GeoDataFrame"
        assert gdf.crs.to_string() == CRS_GEOGRAPHIC


def test_points_from_dataframe_drops_invalid_coordinates_and_checks_columns() -> None:
    df = pd.DataFrame(
        {
            "id": ["A", "B", "C"],
            "latitude": [28.63, 95.0, None],
            "longitude": [77.21, 77.21, 77.21],
        }
    )
    gdf = points_from_dataframe(df)
    assert len(gdf) == 1
    assert gdf.iloc[0]["id"] == "A"
    assert gdf.geom_type.iloc[0] == "Point"

    with pytest.raises(ValueError, match="Missing coordinate columns"):
        points_from_dataframe(pd.DataFrame({"x": [1]}))


def test_validate_mobility_points_catches_bad_coords_and_timestamps() -> None:
    bad_df = pd.DataFrame(
        {
            "point_id": ["P1", "P1"],
            "timestamp": ["2025-01-01 10:00:00", "not-a-timestamp"],
            "latitude": [28.63, -99.0],
            "longitude": [77.21, 190.0],
            "hour": [10, 25],
            "source_type": ["synthetic", "synthetic"],
        }
    )
    res = validate_mobility_points(bad_df)
    assert not res.passed
    assert res.checks["duplicate_ids"] == 1
    assert res.checks["invalid_latitudes"] == 1
    assert res.checks["invalid_longitudes"] == 1
    assert res.checks["invalid_timestamps"] == 1
    assert res.checks["invalid_hours"] == 1


def test_validate_zones_catches_invalid_polygon_and_few_types() -> None:
    bowtie = Polygon([(0, 0), (1, 1), (1, 0), (0, 1), (0, 0)])
    bad_zones = gpd.GeoDataFrame(
        {
            "zone_id": ["Z1"],
            "zone_name": ["Bowtie"],
            "zone_type": ["commercial"],
        },
        geometry=[bowtie],
        crs=CRS_GEOGRAPHIC,
    )
    res = validate_zones(bad_zones)
    assert not res.passed
    assert res.checks["invalid_geometries"] == 1
    assert res.checks["zone_types_present"] == 1


def test_validate_stores_and_candidates_catch_missing_and_bad_rent() -> None:
    bad_stores = pd.DataFrame(
        {
            "store_id": ["S1"],
            "store_name": [None],
            "latitude": [28.6],
            "longitude": [77.2],
            "store_type": ["own"],
        }
    )
    assert not validate_stores(bad_stores).passed

    bad_cands = pd.DataFrame(
        {
            "candidate_id": ["C1"],
            "candidate_name": ["Site 1"],
            "latitude": [28.6],
            "longitude": [77.2],
            "estimated_monthly_rent_inr": [-500],
        }
    )
    res_cands = validate_candidate_sites(bad_cands)
    assert not res_cands.passed
    assert res_cands.checks["invalid_rent_values"] == 1


def test_validate_zones_allows_touching_borders_but_flags_interior_overlaps() -> None:
    touching_zones = gpd.GeoDataFrame(
        {
            "zone_id": ["Z1", "Z2", "Z3"],
            "zone_name": ["Zone 1", "Zone 2", "Zone 3"],
            "zone_type": ["commercial", "mixed-use", "residential"],
        },
        geometry=[
            Polygon([(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]),
            Polygon([(1, 0), (2, 0), (2, 1), (1, 1), (1, 0)]),  # shares border x=1 with Z1
            Polygon([(3, 0), (4, 0), (4, 1), (3, 1), (3, 0)]),
        ],
        crs=CRS_GEOGRAPHIC,
    )
    touching_res = validate_zones(touching_zones)
    assert touching_res.passed
    assert touching_res.checks["overlapping_zone_pairs"] == 0
    assert not touching_res.warnings

    overlapping_zones = gpd.GeoDataFrame(
        {
            "zone_id": ["Z1", "Z2", "Z3"],
            "zone_name": ["Zone 1", "Zone 2", "Zone 3"],
            "zone_type": ["commercial", "mixed-use", "residential"],
        },
        geometry=[
            Polygon([(0, 0), (2, 0), (2, 2), (0, 2), (0, 0)]),
            Polygon([(1, 1), (3, 1), (3, 3), (1, 3), (1, 1)]),  # interior overlap with Z1
            Polygon([(4, 0), (5, 0), (5, 1), (4, 1), (4, 0)]),
        ],
        crs=CRS_GEOGRAPHIC,
    )
    overlap_res = validate_zones(overlapping_zones)
    assert overlap_res.passed
    assert overlap_res.checks["overlapping_zone_pairs"] == 1
    assert any("overlapping" in w.lower() for w in overlap_res.warnings)
