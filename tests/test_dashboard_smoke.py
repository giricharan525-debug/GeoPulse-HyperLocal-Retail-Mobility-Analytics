"""Smoke tests for Day 15 Streamlit dashboard skeleton and empty-data resilience."""

from __future__ import annotations

import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_DIR = Path(__file__).resolve().parents[1] / "app"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from ui_shared import (
    apply_geopulse_filters,
    get_dataset_status,
    load_base_geospatial_bundle,
    load_overview_analytics,
    load_zone_map_geodata,
)


def test_get_dataset_status_handles_missing_and_empty_files(tmp_path: Path) -> None:
    missing_dir = tmp_path / "missing"
    missing_dir.mkdir()
    get_dataset_status.clear()
    missing_status = get_dataset_status(missing_dir)
    assert set(missing_status.keys()) == {"zones", "mobility_points", "stores", "candidate_sites"}
    assert all(not item["available"] for item in missing_status.values())

    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()
    (empty_dir / "stores.csv").write_text("store_id,store_name,latitude,longitude,store_type\n", encoding="utf-8")
    get_dataset_status.clear()
    empty_status = get_dataset_status(empty_dir)
    assert not empty_status["stores"]["available"]
    assert "empty" in str(empty_status["stores"]["message"]).lower()


def test_streamlit_skeleton_pages_render_without_exceptions() -> None:
    pages = [
        APP_DIR / "streamlit_app.py",
        APP_DIR / "pages" / "1_Zone_Map.py",
        APP_DIR / "pages" / "2_Footfall_Analytics.py",
        APP_DIR / "pages" / "3_Site_Recommendations.py",
    ]
    for page_path in pages:
        at = AppTest.from_file(str(page_path), default_timeout=15)
        at.run()
        assert not at.exception, f"{page_path.name} raised exception: {at.exception}"
        assert len(at.title) >= 1
        assert len(at.warning) >= 1  # synthetic-data banner rendered


def test_load_zone_map_geodata_handles_missing_and_partial_files(tmp_path: Path) -> None:
    import json
    from shapely.geometry import Polygon, mapping

    missing_dir = tmp_path / "no_zones"
    missing_dir.mkdir()
    load_zone_map_geodata.clear()
    empty_gdf, meta = load_zone_map_geodata(missing_dir)
    assert empty_gdf.empty
    assert not meta["ok"]

    zones_only_dir = tmp_path / "zones_only"
    zones_only_dir.mkdir()
    poly = Polygon([(77.20, 28.60), (77.21, 28.60), (77.21, 28.61), (77.20, 28.61), (77.20, 28.60)])
    geojson = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"zone_id": "Z1", "zone_name": "Test Zone", "zone_type": "commercial"},
                "geometry": mapping(poly),
            }
        ],
    }
    (zones_only_dir / "zones.geojson").write_text(json.dumps(geojson), encoding="utf-8")
    load_zone_map_geodata.clear()
    gdf, meta_ok = load_zone_map_geodata(zones_only_dir)
    assert meta_ok["ok"]
    assert len(gdf) == 1
    assert gdf.iloc[0]["total_observations"] == 0
    assert gdf.iloc[0]["peak_hour_label"] == "No traffic"


def test_zone_map_page_renders_details_table() -> None:
    at = AppTest.from_file(str(APP_DIR / "pages" / "1_Zone_Map.py"), default_timeout=20)
    at.run()
    assert not at.exception
    assert len(at.dataframe) == 1
    assert len(at.dataframe[0].value) == 8


def test_load_overview_analytics_handles_missing_and_partial_files(tmp_path: Path) -> None:
    import json
    from shapely.geometry import Polygon, mapping

    missing_dir = tmp_path / "missing_overview"
    missing_dir.mkdir()
    get_dataset_status.clear()
    load_overview_analytics.clear()
    missing_res = load_overview_analytics(missing_dir)
    assert not missing_res["ok"]

    zones_only = tmp_path / "zones_only_overview"
    zones_only.mkdir()
    poly = Polygon([(77.20, 28.60), (77.21, 28.60), (77.21, 28.61), (77.20, 28.61), (77.20, 28.60)])
    geojson = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"zone_id": "Z1", "zone_name": "Test Zone", "zone_type": "commercial"},
                "geometry": mapping(poly),
            }
        ],
    }
    (zones_only / "zones.geojson").write_text(json.dumps(geojson), encoding="utf-8")
    get_dataset_status.clear()
    load_overview_analytics.clear()
    partial_res = load_overview_analytics(zones_only)
    assert partial_res["ok"]
    assert not partial_res["has_mobility"]
    assert partial_res["zone_count"] == 1
    assert partial_res["total_pings"] == 0


def test_day17_filters_apply_to_zero_traffic_zone_types_dates_and_hours() -> None:
    load_base_geospatial_bundle.clear()
    bundle = load_base_geospatial_bundle()
    assert bundle["ok"]
    assert len(bundle["available_dates"]) >= 1

    # Residential zones (Z005-Z006) are zero-traffic and must stay visible cleanly
    res_filtered = apply_geopulse_filters(bundle, zone_types=["residential"])
    assert res_filtered["zone_count"] == 2
    assert res_filtered["matched_pings"] == 0
    assert res_filtered["peak_hour_label"] == "No traffic"
    assert len(res_filtered["zone_map_gdf"]) == 2
    assert (res_filtered["zone_map_gdf"]["total_observations"] == 0).all()

    # Mixed-use has 1 active zone (Z003) and 1 zero-traffic zone (Z004)
    mixed_filtered = apply_geopulse_filters(bundle, zone_types=["mixed-use"])
    assert mixed_filtered["zone_count"] == 2
    assert mixed_filtered["active_zone_count"] == 1
    assert set(mixed_filtered["zone_map_gdf"]["zone_id"]) == {"Z003", "Z004"}

    # Empty zone type selection returns empty geometry cleanly without crashing
    none_selected = apply_geopulse_filters(bundle, zone_types=[])
    assert none_selected["zone_count"] == 0
    assert none_selected["zone_map_gdf"].empty

    # Narrow to commercial + single date + single hour
    first_date = bundle["available_dates"][0]
    narrow = apply_geopulse_filters(
        bundle,
        zone_types=["commercial"],
        dates=[first_date],
        hours=[14],
    )
    assert narrow["zone_count"] == 2
    assert narrow["matched_pings"] > 0
    assert narrow["peak_hour_label"] == "14:00"
    assert set(narrow["zone_map_gdf"]["zone_type"]) == {"commercial"}


def test_zone_map_sidebar_filters_update_table_and_handle_zero_traffic() -> None:
    at = AppTest.from_file(str(APP_DIR / "pages" / "1_Zone_Map.py"), default_timeout=20)
    at.run()
    assert not at.exception
    assert len(at.dataframe[0].value) == 8

    # Filter to residential only (zero-traffic zones Z005-Z006 preserved cleanly)
    at.sidebar.multiselect[0].set_value(["residential"]).run()
    assert not at.exception
    assert len(at.dataframe) == 1
    df_res = at.dataframe[0].value
    assert len(df_res) == 2
    assert set(df_res["Zone ID"]) == {"Z005", "Z006"}
    assert int(df_res["Total Observations"].sum()) == 0

    # Clear all zone types -> graceful info state, no exception, no details table crash
    at.sidebar.multiselect[0].set_value([]).run()
    assert not at.exception
    assert len(at.dataframe) == 0
    assert len(at.info) >= 1


def test_overview_and_footfall_pages_accept_date_and_hour_filters() -> None:
    for page_name in ("streamlit_app.py", "pages/2_Footfall_Analytics.py"):
        page_path = APP_DIR / page_name
        at = AppTest.from_file(str(page_path), default_timeout=20)
        at.run()
        assert not at.exception

        # Switch Date Filter -> Single Date and Hour Filter -> Single Hour
        at.sidebar.selectbox[0].set_value("Single Date").run()
        assert not at.exception
        at.sidebar.selectbox[2].set_value("Single Hour").run()
        assert not at.exception


def test_day18_overview_kpis_distinguish_pings_and_devices_and_uniform_hours() -> None:
    load_base_geospatial_bundle.clear()
    bundle = load_base_geospatial_bundle()
    filtered = apply_geopulse_filters(bundle)
    kpis = filtered["kpis"]

    assert kpis["total_observations"] == 60_000
    assert kpis["unique_devices"] == 100
    assert kpis["zones_with_traffic"] == 3
    assert kpis["zones_in_scope"] == 8
    assert kpis["hourly_is_near_uniform"] is True
    assert len(filtered["hourly_series_df"]) == 24

    # Overview handles zero-traffic residential filter without crashing
    at = AppTest.from_file(str(APP_DIR / "streamlit_app.py"), default_timeout=20)
    at.run()
    assert not at.exception
    at.sidebar.multiselect[0].set_value(["residential"]).run()
    assert not at.exception
    assert len(at.info) >= 1





