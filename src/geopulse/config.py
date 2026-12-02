"""Central configuration for GeoPulse paths, CRS, and study geography."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / os.getenv("GEOPULSE_DATA_DIR", "data")
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
SAMPLE_DATA_DIR = DATA_DIR / "sample"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"

CRS_GEOGRAPHIC = os.getenv("GEOPULSE_CRS_GEO", "EPSG:4326")
CRS_PROJECTED = os.getenv("GEOPULSE_CRS_PROJECTED", "EPSG:32643")

# Delhi study-area centers matching notebooks/GeoPulse_Store_Dataset.ipynb
STUDY_AREAS: dict[str, tuple[float, float]] = {
    "Connaught Place": (28.6315, 77.2167),
    "Karol Bagh": (28.6519, 77.1909),
    "Lajpat Nagar": (28.5677, 77.2433),
}

DEFAULT_SCORING_WEIGHTS: dict[str, float] = {
    "zone_suitability": 0.30,
    "footfall_level": 0.30,
    "own_store_distance": 0.20,
    "competitor_context": 0.10,
    "rent_cost": 0.10,
}

