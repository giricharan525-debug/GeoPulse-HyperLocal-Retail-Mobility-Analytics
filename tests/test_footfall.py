"""Tests for Day 11 hourly footfall aggregation and Day 12 zone summaries."""

from __future__ import annotations

import pandas as pd

from geopulse.analytics.footfall import aggregate_hourly_footfall, filter_hourly_footfall
from geopulse.analytics.pipeline import run_spatial_footfall_pipeline
from geopulse.analytics.zone_summary import (
    build_hourly_traffic_series,
    compare_zones,
    compute_dashboard_kpis,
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
    assert res["join_summary"]["total_points"] == 59_765
    assert res["join_summary"]["matched_points"] == 59_765
    assert res["join_summary"]["unmatched_points"] == 0
    assert int(res["hourly"]["observation_count"].sum()) == 59_765
    assert len(res["zone_summary"]) == 8  # all 8 zones anchored
    by_id = res["zone_summary"].set_index("zone_id")
    assert (by_id.loc[[f"Z00{i}" for i in range(1, 8)], "total_observations"] > 1_000).all()
    assert 0 < int(by_id.loc["Z008", "total_observations"]) < 500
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


def test_compute_dashboard_kpis_handles_ties_flat_hours_unique_devices_and_empty() -> None:
    import geopandas as gpd
    from shapely.geometry import Polygon
    from geopulse.config import CRS_GEOGRAPHIC

    zones_gdf = gpd.GeoDataFrame(
        {
            "zone_id": ["Z1", "Z2", "Z3"],
            "zone_name": ["Alpha", "Beta", "Gamma"],
            "zone_type": ["commercial", "mixed-use", "residential"],
        },
        geometry=[
            Polygon([(77.20, 28.60), (77.21, 28.60), (77.21, 28.61), (77.20, 28.61), (77.20, 28.60)]),
            Polygon([(77.21, 28.60), (77.22, 28.60), (77.22, 28.61), (77.21, 28.61), (77.21, 28.60)]),
            Polygon([(77.22, 28.60), (77.23, 28.60), (77.23, 28.61), (77.22, 28.61), (77.22, 28.60)]),
        ],
        crs=CRS_GEOGRAPHIC,
    )

    # Flat hourly distribution across 2 active hours AND tied busiest zones (Z1 & Z2 both have 20)
    hourly_flat = pd.DataFrame(
        {
            "zone_id": ["Z1", "Z1", "Z2", "Z2"],
            "zone_name": ["Alpha", "Alpha", "Beta", "Beta"],
            "zone_type": ["commercial", "commercial", "mixed-use", "mixed-use"],
            "date": ["2025-01-01"] * 4,
            "hour": [10, 11, 10, 11],
            "observation_count": [10, 10, 10, 10],
            "unique_device_count": [2, 2, 2, 2],
        }
    )
    # Same 3 devices pinged repeatedly across hours -> unique_devices must be 3, not 8
    matched_pts = pd.DataFrame({"device_id": ["D1", "D2", "D1", "D3"] * 10})

    kpis_flat = compute_dashboard_kpis(
        hourly_flat,
        zones_gdf=zones_gdf,
        matched_points_df=matched_pts,
        unmatched_points=0,
    )
    assert kpis_flat["total_observations"] == 40
    assert kpis_flat["unique_devices"] == 3
    assert kpis_flat["zones_with_traffic"] == 2
    assert kpis_flat["zones_in_scope"] == 3
    assert kpis_flat["busiest_zone_tied"] is True
    assert kpis_flat["busiest_zone_tied_names"] == ["Alpha", "Beta"]
    assert kpis_flat["hourly_is_flat"] is True
    assert kpis_flat["peak_hour_label"] == "Flat (tied)"

    # Subset peak tie (10:00 and 12:00 tied at 30, 11:00 at 10)
    hourly_tie = pd.DataFrame(
        {
            "zone_id": ["Z1", "Z1", "Z1"],
            "zone_name": ["Alpha", "Alpha", "Alpha"],
            "zone_type": ["commercial", "commercial", "commercial"],
            "date": ["2025-01-01"] * 3,
            "hour": [10, 11, 12],
            "observation_count": [30, 10, 30],
            "unique_device_count": [5, 3, 4],
        }
    )
    kpis_tie = compute_dashboard_kpis(hourly_tie, zones_gdf=zones_gdf)
    assert kpis_tie["hourly_is_flat"] is False
    assert kpis_tie["peak_hour_tied"] is True
    assert kpis_tie["peak_hour_tied_hours"] == [10, 12]
    assert kpis_tie["peak_hour_label"] == "10:00 (+1 tie)"

    # Empty hourly state preserves zones_in_scope with zero traffic cleanly
    kpis_empty = compute_dashboard_kpis(pd.DataFrame(), zones_gdf=zones_gdf)
    assert kpis_empty["total_observations"] == 0
    assert kpis_empty["zones_with_traffic"] == 0
    assert kpis_empty["zones_in_scope"] == 3
    assert kpis_empty["busiest_zone_name"] == "No traffic"
    assert kpis_empty["peak_hour_label"] == "No traffic"

    series_24 = build_hourly_traffic_series(hourly_tie)
    assert len(series_24) == 24
    assert int(series_24.loc[series_24["hour"] == 10, "total_observations"].iloc[0]) == 30
    assert int(series_24.loc[series_24["hour"] == 3, "total_observations"].iloc[0]) == 0
    series_window = build_hourly_traffic_series(hourly_tie, hour_range=(10, 12))
    assert list(series_window["hour"]) == [10, 11, 12]


def test_compare_zones_hourly_daily_peak_and_zero_traffic() -> None:
    import geopandas as gpd
    from shapely.geometry import Polygon
    from geopulse.config import CRS_GEOGRAPHIC

    zones_gdf = gpd.GeoDataFrame(
        {
            "zone_id": ["Z1", "Z2", "Z3"],
            "zone_name": ["Alpha Commercial", "Beta Flat", "Gamma Quiet"],
            "zone_type": ["commercial", "mixed-use", "residential"],
        },
        geometry=[
            Polygon([(77.20, 28.60), (77.21, 28.60), (77.21, 28.61), (77.20, 28.61), (77.20, 28.60)]),
            Polygon([(77.21, 28.60), (77.22, 28.60), (77.22, 28.61), (77.21, 28.61), (77.21, 28.60)]),
            Polygon([(77.22, 28.60), (77.23, 28.60), (77.23, 28.61), (77.22, 28.61), (77.22, 28.60)]),
        ],
        crs=CRS_GEOGRAPHIC,
    )
    hourly_df = pd.DataFrame(
        {
            "zone_id": ["Z1", "Z1", "Z1", "Z2", "Z2"],
            "zone_name": ["Alpha Commercial", "Alpha Commercial", "Alpha Commercial", "Beta Flat", "Beta Flat"],
            "zone_type": ["commercial", "commercial", "commercial", "mixed-use", "mixed-use"],
            "date": ["2025-01-01", "2025-01-01", "2025-01-02", "2025-01-01", "2025-01-02"],
            "hour": [10, 14, 14, 10, 11],
            "observation_count": [5, 25, 10, 8, 8],
            "unique_device_count": [2, 6, 4, 3, 3],
        }
    )
    matched_pts = pd.DataFrame(
        {
            "zone_id": ["Z1", "Z1", "Z1", "Z2", "Z2"],
            "device_id": ["D1", "D1", "D2", "D3", "D4"],
        }
    )

    single = compare_zones(hourly_df, zones_gdf, ["Z1"])
    assert single["has_enough_zones"] is False

    comp = compare_zones(hourly_df, zones_gdf, ["Z1", "Z2", "Z3"], matched_points_df=matched_pts)
    assert comp["has_enough_zones"] is True
    tbl = comp["comparison_table"].set_index("zone_id")
    assert list(tbl.index) == ["Z1", "Z2", "Z3"]

    assert tbl.loc["Z1", "total_observations"] == 40
    assert tbl.loc["Z1", "unique_devices"] == 2
    assert tbl.loc["Z1", "peak_hour_label"] == "14:00"

    assert tbl.loc["Z2", "total_observations"] == 16
    assert tbl.loc["Z2", "peak_hour_label"] == "Flat (tied)"

    assert tbl.loc["Z3", "total_observations"] == 0
    assert tbl.loc["Z3", "unique_devices"] == 0
    assert tbl.loc["Z3", "peak_hour_label"] == "No traffic"
    assert tbl.loc["Z3", "peak_pattern"] == "No traffic"

    # Hourly aligned across 3 zones * 24 hours = 72 rows; daily aligned across 3 zones * 2 dates = 6 rows
    assert len(comp["hourly_comparison"]) == 72
    assert len(comp["daily_comparison"]) == 6
    z3_daily = comp["daily_comparison"].loc[comp["daily_comparison"]["zone_id"] == "Z3", "daily_observations"]
    assert (z3_daily == 0).all()



