"""Smoke tests for Day 15 Streamlit dashboard skeleton and empty-data resilience."""

from __future__ import annotations

import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_DIR = Path(__file__).resolve().parents[1] / "app"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from ui_shared import get_dataset_status, load_overview_analytics, load_zone_map_geodata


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
