"""Candidate site suitability scoring and overlap indicator package."""

from geopulse.recommendation.overlap import (
    DEFAULT_CATCHMENT_RADIUS_M,
    DEFAULT_HIGH_OVERLAP_DISTANCE_M,
    DEFAULT_MEDIUM_OVERLAP_DISTANCE_M,
    OVERLAP_PROXY_DISCLAIMER,
    OVERLAP_PROXY_METRIC_LABEL,
    compute_store_overlap_proxy,
)
from geopulse.recommendation.ranking import (
    FACTOR_LABELS,
    HIGH_PRIORITY_SCORE_THRESHOLD,
    RECOMMENDATION_THRESHOLD_RULES,
    WATCHLIST_SCORE_THRESHOLD,
    build_recommendation_rationale,
    classify_recommendation_label,
    rank_and_explain_candidates,
)
from geopulse.recommendation.scoring import (
    DEFAULT_COMPETITOR_RADIUS_M,
    DEFAULT_COMPETITOR_SATURATION_CAP,
    DEFAULT_MIN_WEIGHT_COVERAGE,
    DEFAULT_OWN_HIGH_CLEARANCE_M,
    DEFAULT_OWN_LOW_OVERLAP_M,
    DEFAULT_ZONE_TYPE_SCORES,
    FACTOR_KEYS,
    normalize_scoring_weights,
    score_candidate_sites,
    score_competitor_density,
    score_own_store_distance,
)

__all__ = [
    "DEFAULT_CATCHMENT_RADIUS_M",
    "DEFAULT_COMPETITOR_RADIUS_M",
    "DEFAULT_COMPETITOR_SATURATION_CAP",
    "DEFAULT_HIGH_OVERLAP_DISTANCE_M",
    "DEFAULT_MEDIUM_OVERLAP_DISTANCE_M",
    "DEFAULT_MIN_WEIGHT_COVERAGE",
    "DEFAULT_OWN_HIGH_CLEARANCE_M",
    "DEFAULT_OWN_LOW_OVERLAP_M",
    "DEFAULT_ZONE_TYPE_SCORES",
    "FACTOR_KEYS",
    "FACTOR_LABELS",
    "HIGH_PRIORITY_SCORE_THRESHOLD",
    "OVERLAP_PROXY_DISCLAIMER",
    "OVERLAP_PROXY_METRIC_LABEL",
    "RECOMMENDATION_THRESHOLD_RULES",
    "WATCHLIST_SCORE_THRESHOLD",
    "build_recommendation_rationale",
    "classify_recommendation_label",
    "compute_store_overlap_proxy",
    "normalize_scoring_weights",
    "rank_and_explain_candidates",
    "score_candidate_sites",
    "score_competitor_density",
    "score_own_store_distance",
]
