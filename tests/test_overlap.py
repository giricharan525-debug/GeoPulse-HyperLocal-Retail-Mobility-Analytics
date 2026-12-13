"""Tests for Day 24 candidate store proximity and shared-zone overlap proxy indicators."""

from __future__ import annotations

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Point, Polygon

from geopulse.analytics.footfall import aggregate_hourly_footfall
from geopulse.analytics.zone_summary import summarize_zones
from geopulse.config import CRS_GEOGRAPHIC
from geopulse.data.load_data import load_all_geospatial_data
from geopulse.recommendation.overlap import (
    OVERLAP_PROXY_METRIC_LABEL,
    compute_store_overlap_proxy,
)
from geopulse.spatial.spatial_join import assign_points_to_zones


def test_compute_store_overlap_proxy_tiers_buffers_and_shared_zone() -> None:
    zones_gdf = gpd.GeoDataFrame(
        {
            "zone_id": ["Z1", "Z2"],
            "zone_name": ["Commercial Core", "Quiet Outer"],
            "zone_type": ["commercial", "residential"],
        },
        geometry=[
            Polygon([(77.200, 28.600), (77.220, 28.600), (77.220, 28.610), (77.200, 28.610), (77.200, 28.600)]),
            Polygon([(77.250, 28.600), (77.260, 28.600), (77.260, 28.610), (77.250, 28.610), (77.250, 28.600)]),
        ],
        crs=CRS_GEOGRAPHIC,
    )
    zone_summary_df = pd.DataFrame({"zone_id": ["Z1", "Z2"], "total_observations": [400, 0]})

    stores_gdf = gpd.GeoDataFrame(
        {
            "store_id": ["S_OWN1", "S_COMP1"],
            "store_type": ["own", "competitor"],
        },
        geometry=[
            Point(77.2050, 28.6050),  # inside Z1
            Point(77.2055, 28.6050),  # inside Z1 (~49 m east)
        ],
        crs=CRS_GEOGRAPHIC,
    )

    candidates_gdf = gpd.GeoDataFrame(
        {
            "candidate_id": ["C_HIGH", "C_MED", "C_LOW", "C_BAD"],
            "candidate_name": ["Close Overlap", "Same Zone Buffer", "Clear Quiet Zone", "Invalid"],
            "area_name": ["Core", "Core East", "Quiet", "Bad"],
        },
        geometry=[
            Point(77.2052, 28.6050),  # ~20 m from S_OWN1 -> High
            Point(77.2130, 28.6050),  # ~780 m from S_OWN1, same Z1 -> Medium
            Point(77.2550, 28.6050),  # inside Z2 (~4.9 km from S_OWN1, 0 traffic) -> Low
            None,                     # invalid null geometry dropped safely
        ],
        crs=CRS_GEOGRAPHIC,
    )

    res = compute_store_overlap_proxy(
        candidates_gdf,
        stores_gdf=stores_gdf,
        zones_gdf=zones_gdf,
        zone_summary_df=zone_summary_df,
    ).set_index("candidate_id")

    assert list(res.index) == ["C_HIGH", "C_MED", "C_LOW"]

    assert res.loc["C_HIGH", "overlap_risk_proxy"] == "High"
    assert res.loc["C_HIGH", "nearest_own_store_id"] == "S_OWN1"
    assert res.loc["C_HIGH", "nearest_own_store_m"] < 50.0
    assert res.loc["C_HIGH", "own_buffer_overlap_pct"] > 90.0
    assert res.loc["C_HIGH", "same_zone_own_stores"] == 1

    assert res.loc["C_MED", "overlap_risk_proxy"] == "Medium"
    assert res.loc["C_MED", "same_zone_own_stores"] == 1

    assert res.loc["C_LOW", "overlap_risk_proxy"] == "Low"
    assert res.loc["C_LOW", "own_buffer_overlap_pct"] == 0.0
    assert res.loc["C_LOW", "same_zone_own_stores"] == 0
    assert res.loc["C_LOW", "zone_total_observations"] == 0
    assert "zero-traffic zone Z2" in res.loc["C_LOW", "overlap_explanation"]

    # Explicit proxy & non-cannibalization labelling across every row
    assert (res["overlap_metric_type"] == OVERLAP_PROXY_METRIC_LABEL).all()
    assert all("not proven sales cannibalization" in exp.lower() for exp in res["overlap_explanation"])


def test_overlap_proxy_handles_missing_stores_competitor_only_and_empty_inputs() -> None:
    zones_gdf = gpd.GeoDataFrame(
        {"zone_id": ["Z1"], "zone_name": ["Hub"], "zone_type": ["commercial"]},
        geometry=[Polygon([(77.20, 28.60), (77.21, 28.60), (77.21, 28.61), (77.20, 28.61), (77.20, 28.60)])],
        crs=CRS_GEOGRAPHIC,
    )
    candidates_gdf = gpd.GeoDataFrame(
        {"candidate_id": ["C1"], "candidate_name": ["Site 1"], "area_name": ["Hub"]},
        geometry=[Point(77.205, 28.605)],
        crs=CRS_GEOGRAPHIC,
    )

    # Empty candidates preserves schema
    empty_res = compute_store_overlap_proxy(candidates_gdf.iloc[0:0].copy(), stores_gdf=None)
    assert empty_res.empty
    assert "overlap_risk_proxy" in empty_res.columns
    assert "overlap_explanation" in empty_res.columns

    # Missing/empty stores marks overlap_risk_proxy Unavailable cleanly
    no_stores = compute_store_overlap_proxy(candidates_gdf, stores_gdf=None, zones_gdf=zones_gdf)
    assert no_stores.loc[0, "overlap_risk_proxy"] == "Unavailable"
    assert pd.isna(no_stores.loc[0, "nearest_own_store_m"])
    assert "unavailable" in no_stores.loc[0, "overlap_explanation"].lower()

    # Competitor-only stores: own overlap unavailable while competitor density works
    comp_only_stores = gpd.GeoDataFrame(
        {"store_id": ["SC1"], "store_type": ["competitor"]},
        geometry=[Point(77.2055, 28.605)],
        crs=CRS_GEOGRAPHIC,
    )
    comp_res = compute_store_overlap_proxy(candidates_gdf, stores_gdf=comp_only_stores, zones_gdf=zones_gdf)
    assert comp_res.loc[0, "overlap_risk_proxy"] == "Unavailable"
    assert comp_res.loc[0, "competitors_within_radius"] == 1
    assert comp_res.loc[0, "competitive_density_proxy"] == "Low"

    with pytest.raises(ValueError, match="catchment_radius_m"):
        compute_store_overlap_proxy(candidates_gdf, catchment_radius_m=0)


def test_delhi_sample_overlap_proxy_end_to_end() -> None:
    datasets = load_all_geospatial_data()
    join_res = assign_points_to_zones(datasets["mobility_points"], datasets["zones"])
    zone_summary = summarize_zones(
        aggregate_hourly_footfall(join_res.matched_points),
        zones_gdf=datasets["zones"],
    )

    overlap_df = compute_store_overlap_proxy(
        datasets["candidate_sites"],
        stores_gdf=datasets["stores"],
        zones_gdf=datasets["zones"],
        zone_summary_df=zone_summary,
    ).set_index("candidate_id")

    assert len(overlap_df) == 8
    assert set(overlap_df["overlap_risk_proxy"]).issubset({"High", "Medium", "Low"})
    # Hub candidates inside CP/Karol Bagh/Lajpat Nagar have high proximity overlap
    assert overlap_df.loc["C001", "overlap_risk_proxy"] == "High"
    assert overlap_df.loc["C003", "overlap_risk_proxy"] == "High"
    # C008 in quiet residential Z006 (~991 m from own stores) has Low overlap risk
    assert overlap_df.loc["C008", "overlap_risk_proxy"] == "Low"
    assert overlap_df.loc["C008", "zone_total_observations"] == 0
