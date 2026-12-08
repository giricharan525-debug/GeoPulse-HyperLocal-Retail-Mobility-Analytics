"""Tests for Day 11 hourly footfall aggregation and Day 12 zone summaries."""

from __future__ import annotations

import pandas as pd

from geopulse.analytics.footfall import aggregate_hourly_footfall, filter_hourly_footfall
from geopulse.analytics.pipeline import run_spatial_footfall_pipeline
from geopulse.analytics.zone_summary import (
    compute_hourly_profile,
    summarize_by_zone_type,
    summarize_daily_footfall,
    summarize_zones,
)


def test_hourly_footfall_aggregation_counts_and_unmatched_exclusion() -> None:
    df = pd.DataFrame(
        {
            "point_id": ["P1", "P2", "P3", "P4", "P5", "P6"],
            "device_id": ["D1", "D1", "D2", "D3", "D4", "D5"],
            "zone_id": ["Z1", "Z1", "Z1", "Z2", "Z2", None],
            "zone_name": ["Zone 1", "Zone 1", "Zone 1", "Zone 2", "Zone 2", None],
            "zone_type": ["commercial", "commercial", "commercial", "mixed-use", "mixed-use", None],
            "timestamp": [
                "2025-01-01 10:05:00",
                "2025-01-01 10:45:00",
                "2025-01-01 10:50:00",
                "2025-01-01 18:10:00",
                "2025-01-02 18:20:00",
                "2025-01-01 10:00:00",  # unmatched should be excluded
            ],
        }
    )

    hourly = aggregate_hourly_footfall(df)
    assert len(hourly) == 3
    assert int(hourly["observation_count"].sum()) == 5

    z1_h10 = hourly.loc[(hourly["zone_id"] == "Z1") & (hourly["hour"] == 10)].iloc[0]
    assert z1_h10["observation_count"] == 3
    assert z1_h10["unique_device_count"] == 2  # D1 appeared twice, D2 once


def test_zone_and_zone_type_summaries_and_empty_states() -> None:
    df = pd.DataFrame(
        {
            "zone_id": ["Z1", "Z1", "Z1", "Z2"],
            "zone_name": ["Zone 1", "Zone 1", "Zone 1", "Zone 2"],
            "zone_type": ["commercial", "commercial", "commercial", "mixed-use"],
            "date": ["2025-01-01", "2025-01-01", "2025-01-02", "2025-01-01"],
            "hour": [10, 17, 17, 12],
            "observation_count": [4, 10, 8, 6],
        }
    )

    daily = summarize_daily_footfall(df)
    assert len(daily) == 3

    profile = compute_hourly_profile(df)
    assert len(profile) == 3

    zone_summary = summarize_zones(df)
    z1_row = zone_summary.loc[zone_summary["zone_id"] == "Z1"].iloc[0]
    assert z1_row["total_observations"] == 22
    assert z1_row["peak_hour"] == 17
    assert z1_row["peak_hour_observations"] == 18

    type_summary = summarize_by_zone_type(df)
    assert len(type_summary) == 2
    assert round(float(type_summary["share_of_observations_pct"].sum()), 1) == 100.0

    # Empty state resilience
    empty_hourly = aggregate_hourly_footfall(pd.DataFrame())
    assert empty_hourly.empty
    assert summarize_daily_footfall(empty_hourly).empty
    assert summarize_zones(empty_hourly).empty
    assert summarize_by_zone_type(empty_hourly).empty


def test_delhi_week2_pipeline_end_to_end() -> None:
    res = run_spatial_footfall_pipeline(save_outputs=False)
    assert res["join_summary"]["total_points"] == 60_000
    assert res["join_summary"]["matched_points"] == 60_000
    assert res["join_summary"]["unmatched_points"] == 0
    assert int(res["hourly"]["observation_count"].sum()) == 60_000
    assert len(res["zone_summary"]) == 8  # all 8 zones anchored, including 5 zero-traffic zones
    zero_zones = res["zone_summary"].loc[res["zone_summary"]["total_observations"] == 0]
    assert len(zero_zones) == 5
    assert zero_zones["peak_hour"].isna().all()
    assert len(res["zone_type_summary"]) == 4  # all 4 zone types from catalog represented


def test_summarize_zones_preserves_zero_traffic_zones_and_handles_empty_hourly() -> None:
    import geopandas as gpd
    from shapely.geometry import Polygon
    from geopulse.config import CRS_GEOGRAPHIC

    zones_gdf = gpd.GeoDataFrame(
        {
            "zone_id": ["Z1", "Z2"],
            "zone_name": ["Active Zone", "Quiet Zone"],
            "zone_type": ["commercial", "residential"],
        },
        geometry=[
            Polygon([(77.20, 28.60), (77.21, 28.60), (77.21, 28.61), (77.20, 28.61), (77.20, 28.60)]),
            Polygon([(77.22, 28.60), (77.23, 28.60), (77.23, 28.61), (77.22, 28.61), (77.22, 28.60)]),
        ],
        crs=CRS_GEOGRAPHIC,
    )
    hourly_df = pd.DataFrame(
        {
            "zone_id": ["Z1"],
            "zone_name": ["Active Zone"],
            "zone_type": ["commercial"],
            "date": ["2025-01-01"],
            "hour": [11],
            "observation_count": [12],
            "unique_device_count": [5],
        }
    )

    summary = summarize_zones(hourly_df, zones_gdf=zones_gdf).set_index("zone_id")
    assert list(summary.index) == ["Z1", "Z2"]
    assert summary.loc["Z2", "total_observations"] == 0
    assert summary.loc["Z2", "avg_daily_observations"] == 0.0
    assert summary.loc["Z2", "avg_hourly_observations"] == 0.0
    assert summary.loc["Z2", "avg_hourly_unique_devices"] == 0.0
    assert pd.isna(summary.loc["Z2", "peak_hour"])

    empty_summary = summarize_zones(pd.DataFrame(), zones_gdf=zones_gdf)
    assert len(empty_summary) == 2
    assert (empty_summary["total_observations"] == 0).all()
    assert empty_summary["peak_hour"].isna().all()


def test_filter_hourly_footfall_by_zone_type_date_and_hour() -> None:
    hourly = pd.DataFrame(
        {
            "zone_id": ["Z1", "Z1", "Z2", "Z2"],
            "zone_name": ["Zone 1", "Zone 1", "Zone 2", "Zone 2"],
            "zone_type": ["commercial", "commercial", "mixed-use", "mixed-use"],
            "date": ["2025-01-01", "2025-01-02", "2025-01-02", "2025-01-03"],
            "hour": [9, 14, 14, 20],
            "observation_count": [10, 25, 15, 30],
            "unique_device_count": [4, 10, 7, 12],
        }
    )

    assert len(filter_hourly_footfall(hourly)) == 4
    assert filter_hourly_footfall(hourly, zone_types=[]).empty

    res_only = filter_hourly_footfall(hourly, zone_types=["residential"])
    assert res_only.empty
    assert list(res_only.columns) == list(hourly.columns)

    comm_jan2 = filter_hourly_footfall(
        hourly,
        zone_types=["Commercial"],
        dates=["2025-01-02"],
        hour_range=(12, 16),
    )
    assert len(comm_jan2) == 1
    assert int(comm_jan2.iloc[0]["observation_count"]) == 25

    range_filtered = filter_hourly_footfall(
        hourly,
        date_range=("2025-01-03", "2025-01-02"),  # handles reversed bounds cleanly
        hours=[14, 20],
    )
    assert int(range_filtered["observation_count"].sum()) == 70

