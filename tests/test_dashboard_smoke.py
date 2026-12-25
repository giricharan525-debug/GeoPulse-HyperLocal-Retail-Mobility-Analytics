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
    load_cached_recommendations,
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

    # Residential zones (Z005-Z006) carry neighborhood synthetic traffic
    res_filtered = apply_geopulse_filters(bundle, zone_types=["residential"])
    assert res_filtered["zone_count"] == 2
    assert res_filtered["matched_pings"] > 0
    assert len(res_filtered["zone_map_gdf"]) == 2

    # Industrial on weekend 2025-01-05 is a zero-traffic slice and stays preserved cleanly
    ind_zero = apply_geopulse_filters(bundle, zone_types=["industrial"], dates=["2025-01-05"])
    assert ind_zero["zone_count"] == 2
    assert ind_zero["matched_pings"] == 0
    assert ind_zero["peak_hour_label"] == "No traffic"
    assert set(ind_zero["zone_map_gdf"]["zone_id"]) == {"Z007", "Z008"}
    assert (ind_zero["zone_map_gdf"]["total_observations"] == 0).all()

    # Mixed-use has both Z003 and Z004 active
    mixed_filtered = apply_geopulse_filters(bundle, zone_types=["mixed-use"])
    assert mixed_filtered["zone_count"] == 2
    assert mixed_filtered["active_zone_count"] == 2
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

    # Filter to residential only (Z005-Z006 active)
    at.sidebar.multiselect[0].set_value(["residential"]).run()
    assert not at.exception
    assert len(at.dataframe) == 1
    df_res = at.dataframe[0].value
    assert len(df_res) == 2
    assert set(df_res["Zone ID"]) == {"Z005", "Z006"}
    assert int(df_res["Total Observations"].sum()) > 0

    # Switch to an off-hours slice (03:00) -> zero traffic preserved across selected zones
    at.sidebar.selectbox[1].set_value("Single Hour").run()
    at.sidebar.selectbox[2].set_value(3).run()
    assert not at.exception
    assert len(at.dataframe) == 1
    assert int(at.dataframe[0].value["Total Observations"].sum()) == 0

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

    assert kpis["total_observations"] == 59_765
    assert kpis["unique_devices"] == 100
    assert kpis["zones_with_traffic"] == 8
    assert kpis["zones_in_scope"] == 8
    assert kpis["hourly_is_near_uniform"] is False
    assert kpis["hourly_is_flat"] is False
    assert kpis["peak_hour"] == 13
    assert len(filtered["hourly_series_df"]) == 24

    # Overview handles empty off-hours filter (03:00) cleanly without crashing
    at = AppTest.from_file(str(APP_DIR / "streamlit_app.py"), default_timeout=20)
    at.run()
    assert not at.exception
    at.sidebar.selectbox[1].set_value("Single Hour").run()
    at.sidebar.selectbox[2].set_value(3).run()
    assert not at.exception
    assert len(at.info) >= 1


def test_day19_zone_comparison_renders_and_handles_edge_cases() -> None:
    at = AppTest.from_file(str(APP_DIR / "pages" / "2_Footfall_Analytics.py"), default_timeout=20)
    at.run()
    assert not at.exception
    assert len(at.dataframe) == 1
    assert len(at.dataframe[0].value) == 3  # Z001, Z002, Z003 default active comparison

    # Compare an active hub (Z001) with the low-traffic industrial zone (Z008)
    at.multiselect[0].set_value(["Z001", "Z008"]).run()
    assert not at.exception
    assert len(at.dataframe) == 1
    comp_df = at.dataframe[0].value.set_index("Zone ID")
    assert list(comp_df.index) == ["Z001", "Z008"]
    assert 0 < int(comp_df.loc["Z008", "Total Observations"]) < 500

    # Selecting fewer than 2 zones shows guidance prompt cleanly without crashing
    at.multiselect[0].set_value(["Z001"]).run()
    assert not at.exception
    assert len(at.dataframe) == 0
    assert len(at.info) >= 1


def test_day20_store_and_candidate_overlays_load_and_switch_cleanly(tmp_path: Path) -> None:
    import json
    from shapely.geometry import Polygon, mapping

    # Missing stores/candidates in a zones-only directory must produce helpful notes without crashing
    zones_only = tmp_path / "zones_only_overlay"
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
    load_base_geospatial_bundle.clear()
    partial_bundle = load_base_geospatial_bundle(zones_only)
    assert partial_bundle["ok"]
    assert partial_bundle["stores_overlay_gdf"].empty
    assert partial_bundle["candidates_overlay_gdf"].empty
    assert len(partial_bundle["overlay_notes"]) == 2

    # Full Delhi bundle exposes 150 stores (30 own, 120 competitor) and 8 candidate sites
    load_base_geospatial_bundle.clear()
    bundle = load_base_geospatial_bundle()
    assert len(bundle["stores_overlay_gdf"]) == 150
    assert len(bundle["candidates_overlay_gdf"]) == 8

    # Zone Map switches inspector table between Zone Details, Candidate Sites, and Existing Stores
    at = AppTest.from_file(str(APP_DIR / "pages" / "1_Zone_Map.py"), default_timeout=20)
    at.run()
    assert not at.exception
    assert len(at.dataframe) == 1
    assert len(at.dataframe[0].value) == 8

    at.radio[0].set_value("Candidate Sites").run()
    assert not at.exception
    assert len(at.dataframe) == 1
    assert len(at.dataframe[0].value) == 8
    assert "Candidate ID" in at.dataframe[0].value.columns

    # Filtering Zone Type to residential keeps all 8 candidates visible by default, or clips to C008 if opted in
    at.sidebar.multiselect[0].set_value(["residential"]).run()
    assert not at.exception
    assert len(at.dataframe[0].value) == 8
    at.checkbox[3].set_value(True).run()  # Clip stores & candidates to selected Zone Types
    assert not at.exception
    assert list(at.dataframe[0].value["Candidate ID"]) == ["C008"]

    # Switch to Existing Stores and filter to Own Only -> 30 own stores across Delhi
    at.checkbox[3].set_value(False).run()
    at.radio[0].set_value("Existing Stores").run()
    at.selectbox[0].set_value("Own Only").run()
    assert not at.exception
    assert len(at.dataframe[0].value) == 30
    assert set(at.dataframe[0].value["Store Type"]) == {"own"}


def test_day25_site_recommendations_page_and_missing_states(tmp_path: Path) -> None:
    from geopulse.config import DEFAULT_SCORING_WEIGHTS

    default_weights = tuple(DEFAULT_SCORING_WEIGHTS.items())

    # Missing candidate_sites.csv returns ok=False cleanly
    missing_dir = tmp_path / "missing_cands"
    missing_dir.mkdir()
    load_cached_recommendations.clear()
    missing_res = load_cached_recommendations(default_weights, data_dir=missing_dir)
    assert not missing_res["ok"]

    # Candidates-only directory still computes scores with Unavailable overlap & notes
    cands_only = tmp_path / "cands_only"
    cands_only.mkdir()
    (cands_only / "candidate_sites.csv").write_text(
        "candidate_id,candidate_name,latitude,longitude,area_name,estimated_monthly_rent_inr\n"
        "C1,Solo Site,28.63,77.21,CP,250000\n",
        encoding="utf-8",
    )
    load_cached_recommendations.clear()
    partial_res = load_cached_recommendations(default_weights, data_dir=cands_only)
    assert partial_res["ok"]
    assert len(partial_res["ranked_df"]) == 1
    assert partial_res["ranked_df"].iloc[0]["overlap_risk_proxy"] == "Unavailable"
    assert len(partial_res["notes"]) >= 2

    # Full Recommendation View renders ranked table, breakdown tables, and handles zero weights
    at = AppTest.from_file(str(APP_DIR / "pages" / "3_Site_Recommendations.py"), default_timeout=20)
    at.run()
    assert not at.exception
    assert len(at.dataframe) == 1
    assert len(at.dataframe[0].value) == 8
    assert "Recommendation" in at.dataframe[0].value.columns
    assert len(at.table) == 2

    # Selecting candidate C008 & switching missing mode works cleanly
    at.selectbox[0].set_value("C008").run()
    assert not at.exception
    at.sidebar.selectbox[0].set_value("strict").run()
    assert not at.exception

    # Setting all 5 sidebar weights to 0 shows clean warning without crashing
    for idx in range(5):
        at.sidebar.slider[idx].set_value(0)
    at.run()
    assert not at.exception
    assert len(at.dataframe) == 0
    assert len(at.warning) >= 2


def test_day29_deployment_readiness_and_import_safety() -> None:
    import ast
    import re

    repo_root = Path(__file__).resolve().parents[1]
    assert (repo_root / "requirements.txt").exists()
    assert (repo_root / ".streamlit" / "config.toml").exists()
    assert (repo_root / "docs" / "deployment.md").exists()

    gitignore_txt = (repo_root / ".gitignore").read_text(encoding="utf-8")
    for pattern in (".venv/", ".env", ".streamlit/secrets.toml", "data/raw/*", "data/processed/*"):
        assert pattern in gitignore_txt, f"Missing .gitignore rule: {pattern}"

    # No hardcoded local developer paths in src/ or app/
    for folder in (repo_root / "src", repo_root / "app"):
        for py_file in folder.rglob("*.py"):
            content = py_file.read_text(encoding="utf-8")
            assert not re.search(r"[A-Za-z]:\\\\|GIRI CHARAN|OneDrive", content), f"Hardcoded path in {py_file}"

    # Every Streamlit page must import ui_shared before geopulse so src/ resolves on Streamlit Cloud
    page_files = [
        APP_DIR / "streamlit_app.py",
        APP_DIR / "pages" / "1_Zone_Map.py",
        APP_DIR / "pages" / "2_Footfall_Analytics.py",
        APP_DIR / "pages" / "3_Site_Recommendations.py",
    ]
    for page_file in page_files:
        tree = ast.parse(page_file.read_text(encoding="utf-8"))
        mods = [node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module]
        ui_idx = mods.index("ui_shared")
        gp_indices = [i for i, m in enumerate(mods) if m == "geopulse" or m.startswith("geopulse.")]
        assert all(ui_idx < gi for gi in gp_indices), f"{page_file.name} imports geopulse before ui_shared"





