"""Candidate site suitability scoring and overlap indicator package."""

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
    "DEFAULT_COMPETITOR_RADIUS_M",
    "DEFAULT_COMPETITOR_SATURATION_CAP",
    "DEFAULT_MIN_WEIGHT_COVERAGE",
    "DEFAULT_OWN_HIGH_CLEARANCE_M",
    "DEFAULT_OWN_LOW_OVERLAP_M",
    "DEFAULT_ZONE_TYPE_SCORES",
    "FACTOR_KEYS",
    "normalize_scoring_weights",
    "score_candidate_sites",
    "score_competitor_density",
    "score_own_store_distance",
]
