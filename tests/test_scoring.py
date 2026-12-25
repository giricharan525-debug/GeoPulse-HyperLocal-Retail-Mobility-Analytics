"""Tests for Day 23 0-100 candidate site suitability scoring and missing-factor handling."""

from __future__ import annotations

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Point, Polygon

from geopulse.analytics.footfall import aggregate_hourly_footfall
from geopulse.analytics.zone_summary import summarize_zones
from geopulse.config import CRS_GEOGRAPHIC
from geopulse.data.load_data import load_all_geospatial_data
from geopulse.recommendation.ranking import (
    classify_recommendation_label,
    rank_and_explain_candidates,
)
from geopulse.recommendation.scoring import (
    normalize_scoring_weights,
    score_candidate_sites,
    score_competitor_density,
    score_own_store_distance,
)
from geopulse.spatial.spatial_join import assign_points_to_zones


def test_normalize_scoring_weights_and_factor_helpers() -> None:
    defaults = normalize_scoring_weights()
    assert pytest.approx(sum(defaults.values()), abs=1e-5) == 1.0

    custom = normalize_scoring_weights(
        {
            "zone_suitability": 2.0,
            "footfall_level": 2.0,
            "own_store_distance": 1.0,
            "competitor_context": 0.0,
            "rent_cost": 0.0,
        }
    )
    assert custom["zone_suitability"] == pytest.approx(0.4)
    assert custom["footfall_level"] == pytest.approx(0.4)
    assert custom["own_store_distance"] == pytest.approx(0.2)

    with pytest.raises(ValueError, match="Unknown scoring weight keys"):
        normalize_scoring_weights({"invalid_factor": 1.0})

    with pytest.raises(ValueError, match="non-negative"):
        normalize_scoring_weights({"zone_suitability": -0.1})

    with pytest.raises(ValueError, match="must be positive"):
        normalize_scoring_weights(
            {
                "zone_suitability": 0.0,
                "footfall_level": 0.0,
                "own_store_distance": 0.0,
                "competitor_context": 0.0,
                "rent_cost": 0.0,
            }
        )

    assert score_own_store_distance(0.0) == 0.0
    assert score_own_store_distance(150.0) == 15.0
    assert score_own_store_distance(300.0) == 30.0
    assert score_own_store_distance(650.0) == 65.0
    assert score_own_store_distance(1200.0) == 100.0
    assert score_own_store_distance(None) is None

    assert score_competitor_density(0) == 100.0
    assert score_competitor_density(10) == 50.0
    assert score_competitor_density(25) == 0.0
    assert score_competitor_density(None) is None


def test_score_candidate_sites_normalizes_and_handles_missing_and_strict_mode() -> None:
    zones_gdf = gpd.GeoDataFrame(
        {
            "zone_id": ["Z1", "Z2"],
            "zone_name": ["Hub Commercial", "Quiet Residential"],
            "zone_type": ["commercial", "residential"],
        },
        geometry=[
            Polygon([(77.20, 28.60), (77.21, 28.60), (77.21, 28.61), (77.20, 28.61), (77.20, 28.60)]),
            Polygon([(77.22, 28.60), (77.23, 28.60), (77.23, 28.61), (77.22, 28.61), (77.22, 28.60)]),
        ],
        crs=CRS_GEOGRAPHIC,
    )
    zone_summary_df = pd.DataFrame(
        {
            "zone_id": ["Z1", "Z2"],
            "total_observations": [500, 0],
            "avg_daily_observations": [50.0, 0.0],
        }
    )
    stores_gdf = gpd.GeoDataFrame(
        {
            "store_id": ["S_OWN", "S_COMP"],
            "store_type": ["own", "competitor"],
        },
        geometry=[
            Point(77.2050, 28.6050),  # right at C1
            Point(77.2055, 28.6050),  # ~49m from C1
        ],
        crs=CRS_GEOGRAPHIC,
    )
    candidates_gdf = gpd.GeoDataFrame(
        {
            "candidate_id": ["C1", "C2", "C3"],
            "candidate_name": ["Commercial Complete", "Residential Missing Rent", "Outside Low Coverage"],
            "area_name": ["Hub", "Quiet", "Exterior"],
            "estimated_monthly_rent_inr": [200_000, None, 150_000],
        },
        geometry=[
            Point(77.2050, 28.6050),  # inside Z1, 0m from own store, 1 competitor within 500m
            Point(77.2250, 28.6050),  # inside Z2 (0 traffic), missing rent
            Point(77.3000, 28.7000),  # outside zones -> zone & footfall missing (only 40% weight)
        ],
        crs=CRS_GEOGRAPHIC,
    )

    renorm = score_candidate_sites(
        candidates_gdf,
        zones_gdf=zones_gdf,
        zone_summary_df=zone_summary_df,
        stores_gdf=stores_gdf,
        missing_mode="renormalize",
    ).set_index("candidate_id")

    assert renorm.loc["C1", "score_status"] == "Complete"
    assert renorm.loc["C1", "available_weight_pct"] == 100.0
    assert renorm.loc["C1", "missing_factor_count"] == 0
    assert renorm.loc["C1", "zone_suitability_score"] == 95.0
    assert renorm.loc["C1", "footfall_level_score"] == 100.0
    assert renorm.loc["C1", "own_store_distance_score"] == 0.0  # 0m from S_OWN
    assert renorm.loc["C1", "competitor_context_score"] == 95.0  # 1/20 saturated -> 95
    assert renorm.loc["C1", "rent_cost_score"] == 0.0  # higher rent than C3

    assert renorm.loc["C2", "score_status"] == "Partial (Renormalized)"
    assert renorm.loc["C2", "available_weight_pct"] == 90.0
    assert renorm.loc["C2", "missing_factors"] == ["rent_cost"]
    assert renorm.loc["C2", "footfall_level_score"] == 0.0  # explicit zero-traffic zone
    assert pd.isna(renorm.loc["C2", "rent_cost_score"])

    assert renorm.loc["C3", "score_status"] == "Low Coverage"
    assert renorm.loc["C3", "available_weight_pct"] == 40.0
    assert set(renorm.loc["C3", "missing_factors"]) == {"zone_suitability", "footfall_level"}
    assert isinstance(renorm.loc["C1", "factor_breakdown"], dict)

    # Strict mode marks any candidate with missing factors Incomplete
    strict = score_candidate_sites(
        candidates_gdf,
        zones_gdf=zones_gdf,
        zone_summary_df=zone_summary_df,
        stores_gdf=stores_gdf,
        missing_mode="strict",
    ).set_index("candidate_id")
    assert strict.loc["C1", "score_status"] == "Complete"
    assert pd.notna(strict.loc["C1", "total_score"])
    assert strict.loc["C2", "score_status"] == "Incomplete"
    assert pd.isna(strict.loc["C2", "total_score"])
    assert strict.loc["C3", "score_status"] == "Incomplete"
    assert pd.isna(strict.loc["C3", "total_score"])

    # Empty candidates DataFrame preserves schema
    empty_res = score_candidate_sites(candidates_gdf.iloc[0:0].copy(), zones_gdf=zones_gdf)
    assert empty_res.empty
    assert "total_score" in empty_res.columns
    assert "factor_breakdown" in empty_res.columns


def test_scoring_handles_invalid_inputs_constant_footfall_and_all_missing() -> None:
    zones_gdf = gpd.GeoDataFrame(
        {
            "zone_id": ["Z1", "Z2"],
            "zone_name": ["Zone 1", "Zone 2"],
            "zone_type": ["commercial", "commercial"],
        },
        geometry=[
            Polygon([(77.20, 28.60), (77.21, 28.60), (77.21, 28.61), (77.20, 28.61), (77.20, 28.60)]),
            Polygon([(77.21, 28.60), (77.22, 28.60), (77.22, 28.61), (77.21, 28.61), (77.21, 28.60)]),
        ],
        crs=CRS_GEOGRAPHIC,
    )
    const_summary = pd.DataFrame({"zone_id": ["Z1", "Z2"], "total_observations": [250, 250]})
    candidates = gpd.GeoDataFrame(
        {
            "candidate_id": ["C_OK1", "C_OK2", "C_BAD_GEOM"],
            "candidate_name": ["Site 1", "Site 2", "Bad Geom"],
            "estimated_monthly_rent_inr": [0, -5000, 100_000],  # <= 0 treated as missing
        },
        geometry=[Point(77.205, 28.605), Point(77.215, 28.605), None],
        crs=CRS_GEOGRAPHIC,
    )

    res = score_candidate_sites(
        candidates,
        zones_gdf=zones_gdf,
        zone_summary_df=const_summary,
        stores_gdf=None,
    ).set_index("candidate_id")
    assert list(res.index) == ["C_OK1", "C_OK2"]
    assert (res["footfall_level_score"] == 50.0).all()
    assert res["rent_cost_score"].isna().all()
    assert all("rent_cost" in mf for mf in res["missing_factors"])

    # All factors missing -> Incomplete with NA total_score
    all_missing = score_candidate_sites(
        candidates.iloc[[0]].drop(columns=["estimated_monthly_rent_inr"]),
        zones_gdf=None,
        zone_summary_df=None,
        stores_gdf=None,
    )
    assert all_missing.loc[0, "score_status"] == "Incomplete"
    assert pd.isna(all_missing.loc[0, "total_score"])

    with pytest.raises(ValueError, match="Unsupported missing_mode"):
        score_candidate_sites(candidates.iloc[[0]], missing_mode="drop")

    with pytest.raises(ValueError, match="high_clearance_m"):
        score_own_store_distance(100.0, low_overlap_m=500.0, high_clearance_m=500.0)

    with pytest.raises(ValueError, match="saturation_cap"):
        score_competitor_density(3, saturation_cap=0)


def test_delhi_sample_candidates_score_end_to_end() -> None:
    datasets = load_all_geospatial_data()
    join_res = assign_points_to_zones(datasets["mobility_points"], datasets["zones"])
    hourly = aggregate_hourly_footfall(join_res.matched_points)
    zone_summary = summarize_zones(hourly, zones_gdf=datasets["zones"])

    scored = score_candidate_sites(
        datasets["candidate_sites"],
        zones_gdf=datasets["zones"],
        zone_summary_df=zone_summary,
        stores_gdf=datasets["stores"],
    ).set_index("candidate_id")

    assert len(scored) == 8
    assert (scored["score_status"] == "Complete").all()
    assert (scored["available_weight_pct"] == 100.0).all()
    assert ((scored["total_score"] >= 0.0) & (scored["total_score"] <= 100.0)).all()
    # Zone-catalog footfall scaling: Z001 is busiest (100.0), Z004 & Z006 scale relative to Z008 min
    assert scored.loc["C001", "footfall_level_score"] == 100.0
    assert scored.loc["C002", "footfall_level_score"] == 100.0
    assert 0.0 < float(scored.loc["C008", "footfall_level_score"]) < float(scored.loc["C007", "footfall_level_score"])
    assert scored.loc["C001", "competitor_context_score"] == 0.0  # 40 >= 20 hard saturation cap
    assert scored.loc["C007", "competitor_context_score"] == 100.0  # 0 competitors
    assert (scored["nearest_own_store_m"] > 0).all()


def test_footfall_scale_scope_zones_vs_candidates_and_competitor_cap() -> None:
    zones_gdf = gpd.GeoDataFrame(
        {
            "zone_id": ["Z_HI", "Z_MID", "Z_LO"],
            "zone_name": ["High", "Mid", "Low"],
            "zone_type": ["commercial", "mixed-use", "industrial"],
        },
        geometry=[
            Polygon([(77.20, 28.60), (77.21, 28.60), (77.21, 28.61), (77.20, 28.61), (77.20, 28.60)]),
            Polygon([(77.22, 28.60), (77.23, 28.60), (77.23, 28.61), (77.22, 28.61), (77.22, 28.60)]),
            Polygon([(77.24, 28.60), (77.25, 28.60), (77.25, 28.61), (77.24, 28.61), (77.24, 28.60)]),
        ],
        crs=CRS_GEOGRAPHIC,
    )
    zone_summary_df = pd.DataFrame(
        {"zone_id": ["Z_HI", "Z_MID", "Z_LO"], "total_observations": [10_000, 6_000, 0]}
    )
    # Candidates sit only in Z_HI and Z_MID (none in Z_LO)
    cands = gpd.GeoDataFrame(
        {
            "candidate_id": ["C_HI", "C_MID"],
            "candidate_name": ["High Site", "Mid Site"],
            "estimated_monthly_rent_inr": [200_000, 200_000],
        },
        geometry=[Point(77.205, 28.605), Point(77.225, 28.605)],
        crs=CRS_GEOGRAPHIC,
    )

    zones_scope = score_candidate_sites(
        cands,
        zones_gdf=zones_gdf,
        zone_summary_df=zone_summary_df,
        footfall_scale_scope="zones",
    ).set_index("candidate_id")
    assert zones_scope.loc["C_HI", "footfall_level_score"] == 100.0
    assert zones_scope.loc["C_MID", "footfall_level_score"] == 60.0

    cand_scope = score_candidate_sites(
        cands,
        zones_gdf=zones_gdf,
        zone_summary_df=zone_summary_df,
        footfall_scale_scope="candidates",
    ).set_index("candidate_id")
    assert cand_scope.loc["C_HI", "footfall_level_score"] == 100.0
    assert cand_scope.loc["C_MID", "footfall_level_score"] == 0.0

    # Hard competitor saturation cap of 20 clamps counts >= 20 identically to 0.0
    many_comps = gpd.GeoDataFrame(
        {"store_id": [f"SC{i}" for i in range(30)], "store_type": ["competitor"] * 30},
        geometry=[Point(77.205 + i * 1e-5, 28.605) for i in range(30)],
        crs=CRS_GEOGRAPHIC,
    )
    capped = score_candidate_sites(
        cands.iloc[[0]],
        zones_gdf=zones_gdf,
        zone_summary_df=zone_summary_df,
        stores_gdf=many_comps,
    )
    assert int(capped.loc[0, "competitors_within_500m"]) == 30
    assert capped.loc[0, "competitor_context_score"] == 0.0

    with pytest.raises(ValueError, match="footfall_scale_scope"):
        score_candidate_sites(cands, footfall_scale_scope="country")


def test_classify_recommendation_label_and_rank_explain_candidates() -> None:
    assert classify_recommendation_label(72.0, "Low", "Complete") == "High Priority Candidate"
    assert classify_recommendation_label(72.0, "High", "Complete") == "Review with Overlap Caution"
    assert classify_recommendation_label(58.0, "Medium", "Complete") == "Watchlist / Secondary Option"
    assert classify_recommendation_label(42.0, "Low", "Complete") == "Deprioritize (Low Score)"
    assert classify_recommendation_label(68.0, "Unavailable", "Low Coverage") == "Low Coverage (Review Inputs)"
    assert classify_recommendation_label(pd.NA, "Low", "Incomplete") == "Incomplete / Needs Data"

    datasets = load_all_geospatial_data()
    join_res = assign_points_to_zones(datasets["mobility_points"], datasets["zones"])
    zone_summary = summarize_zones(
        aggregate_hourly_footfall(join_res.matched_points),
        zones_gdf=datasets["zones"],
    )

    ranked = rank_and_explain_candidates(
        datasets["candidate_sites"],
        zones_gdf=datasets["zones"],
        zone_summary_df=zone_summary,
        stores_gdf=datasets["stores"],
    ).set_index("candidate_id")

    assert list(ranked["rank"]) == list(range(1, 9))
    assert ranked.loc["C004", "recommendation_label"] == "Review with Overlap Caution"
    assert ranked.loc["C007", "overlap_risk_proxy"] == "Low"
    assert ranked.loc["C008", "recommendation_label"] == "Watchlist / Secondary Option"
    assert "Footfall Level" in ranked.loc["C008", "recommendation_rationale"]
    assert all("not proven sales cannibalization" in r.lower() for r in ranked["recommendation_rationale"])

    empty_ranked = rank_and_explain_candidates(datasets["candidate_sites"].iloc[0:0].copy())
    assert empty_ranked.empty
    assert "recommendation_label" in empty_ranked.columns
    assert "recommendation_rationale" in empty_ranked.columns


def test_weight_sensitivity_ten_percentage_points_renormalized() -> None:
    from geopulse.config import DEFAULT_SCORING_WEIGHTS

    datasets = load_all_geospatial_data()
    join_res = assign_points_to_zones(datasets["mobility_points"], datasets["zones"])
    zone_summary = summarize_zones(
        aggregate_hourly_footfall(join_res.matched_points),
        zones_gdf=datasets["zones"],
    )

    baseline = rank_and_explain_candidates(
        datasets["candidate_sites"],
        zones_gdf=datasets["zones"],
        zone_summary_df=zone_summary,
        stores_gdf=datasets["stores"],
    )
    baseline_top3 = list(baseline["candidate_id"].head(3))
    assert baseline_top3 == ["C004", "C002", "C007"]

    exact_order_matches = 0
    same_set_matches = 0
    c004_in_top3 = 0
    for key in DEFAULT_SCORING_WEIGHTS:
        for delta in (0.10, -0.10):
            perturbed = dict(DEFAULT_SCORING_WEIGHTS)
            perturbed[key] = round(max(0.0, perturbed[key] + delta), 4)
            res = rank_and_explain_candidates(
                datasets["candidate_sites"],
                zones_gdf=datasets["zones"],
                zone_summary_df=zone_summary,
                stores_gdf=datasets["stores"],
                weights=perturbed,
            )
            top3 = list(res["candidate_id"].head(3))
            if top3 == baseline_top3:
                exact_order_matches += 1
            if set(top3) == set(baseline_top3):
                same_set_matches += 1
            if "C004" in top3:
                c004_in_top3 += 1

    assert exact_order_matches == 1
    assert same_set_matches == 2
    assert c004_in_top3 == 9
