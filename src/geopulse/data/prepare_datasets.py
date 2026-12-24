"""Reproducible dataset preparation script for GeoPulse Days 4-6 (Delhi demo).

Adapts the synthetic Delhi store and GPS mobility generation logic from
notebooks/GeoPulse_Store_Dataset.ipynb and adds:
- Day 4: data/sample/zones.geojson (8 Delhi polygons across 4 zone types)
- Day 5: data/sample/mobility_points.csv (+ data/raw/delhi_gps_data.csv)
- Day 6: data/sample/stores.csv & data/sample/candidate_sites.csv
         (+ data/raw/delhi_store_data.csv)
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from shapely.geometry import Polygon, mapping

from geopulse.config import (
    CRS_GEOGRAPHIC,
    RAW_DATA_DIR,
    SAMPLE_DATA_DIR,
    STUDY_AREAS,
)

RANDOM_SEED = 42
START_DATE = "2025-01-01"
DAYS = 30
TOTAL_DEVICES = 100
RECORDS_PER_DEVICE_PER_DAY = 20
STORES_PER_AREA = 50


_ZONE_SPECS: list[dict[str, object]] = [
    {
        "zone_id": "Z001",
        "zone_name": "Connaught Place Commercial Core",
        "zone_type": "commercial",
        "area_name": "Connaught Place",
        "center": STUDY_AREAS["Connaught Place"],
        "d_lat": 0.0035,
        "d_lon": 0.0035,
    },
    {
        "zone_id": "Z002",
        "zone_name": "Karol Bagh Retail Market",
        "zone_type": "commercial",
        "area_name": "Karol Bagh",
        "center": STUDY_AREAS["Karol Bagh"],
        "d_lat": 0.0035,
        "d_lon": 0.0035,
    },
    {
        "zone_id": "Z003",
        "zone_name": "Lajpat Nagar Central Market",
        "zone_type": "mixed-use",
        "area_name": "Lajpat Nagar",
        "center": STUDY_AREAS["Lajpat Nagar"],
        "d_lat": 0.0035,
        "d_lon": 0.0035,
    },
    {
        "zone_id": "Z004",
        "zone_name": "Janpath Mixed Corridor",
        "zone_type": "mixed-use",
        "area_name": "Janpath",
        "center": (28.6245, 77.2190),
        "d_lat": 0.0025,
        "d_lon": 0.0040,
    },
    {
        "zone_id": "Z005",
        "zone_name": "Rajendra Nagar Residential",
        "zone_type": "residential",
        "area_name": "Rajendra Nagar",
        "center": (28.6435, 77.1845),
        "d_lat": 0.0030,
        "d_lon": 0.0035,
    },
    {
        "zone_id": "Z006",
        "zone_name": "Defence Colony Residential",
        "zone_type": "residential",
        "area_name": "Defence Colony",
        "center": (28.5735, 77.2335),
        "d_lat": 0.0030,
        "d_lon": 0.0035,
    },
    {
        "zone_id": "Z007",
        "zone_name": "Okhla Industrial Phase I",
        "zone_type": "industrial",
        "area_name": "Okhla",
        "center": (28.5275, 77.2775),
        "d_lat": 0.0040,
        "d_lon": 0.0045,
    },
    {
        "zone_id": "Z008",
        "zone_name": "Naraina Industrial Area",
        "zone_type": "industrial",
        "area_name": "Naraina",
        "center": (28.6280, 77.1410),
        "d_lat": 0.0035,
        "d_lon": 0.0040,
    },
]


def _rect_polygon(center_lat: float, center_lon: float, d_lat: float, d_lon: float) -> Polygon:
    """Create a closed WGS84 polygon (lon, lat order) around a center point."""
    min_lon, max_lon = round(center_lon - d_lon, 6), round(center_lon + d_lon, 6)
    min_lat, max_lat = round(center_lat - d_lat, 6), round(center_lat + d_lat, 6)
    return Polygon(
        [
            (min_lon, min_lat),
            (max_lon, min_lat),
            (max_lon, max_lat),
            (min_lon, max_lat),
            (min_lon, min_lat),
        ]
    )


def build_zones_geojson(output_path: Path) -> list[dict]:
    """Create Day 4 Delhi zoning polygons covering 4 zone types."""
    features = []
    for spec in _ZONE_SPECS:
        center_lat, center_lon = spec["center"]  # type: ignore[misc]
        geom = _rect_polygon(
            float(center_lat),
            float(center_lon),
            float(spec["d_lat"]),  # type: ignore[arg-type]
            float(spec["d_lon"]),  # type: ignore[arg-type]
        )
        if not geom.is_valid:
            raise ValueError(f"Invalid polygon geometry for {spec['zone_id']}")
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "zone_id": spec["zone_id"],
                    "zone_name": spec["zone_name"],
                    "zone_type": spec["zone_type"],
                    "area_name": spec["area_name"],
                    "source_type": "synthetic",
                },
                "geometry": mapping(geom),
            }
        )

    geojson = {
        "type": "FeatureCollection",
        "name": "geopulse_delhi_zones",
        "crs": {"type": "name", "properties": {"name": CRS_GEOGRAPHIC}},
        "features": features,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(geojson, indent=2), encoding="utf-8")
    return features


def build_stores_datasets(raw_path: Path, sample_path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Create Day 6 raw and roadmap-aligned Delhi store datasets."""
    rng = np.random.default_rng(RANDOM_SEED)
    raw_rows = []
    sample_rows = []
    store_num = 1

    for area, (lat, lon) in STUDY_AREAS.items():
        for i in range(1, STORES_PER_AREA + 1):
            store_id = f"S{store_num:03d}"
            store_name = f"Store_{area.replace(' ', '_')}_{i}"
            store_lat = round(float(lat + rng.uniform(-0.0015, 0.0015)), 6)
            store_lon = round(float(lon + rng.uniform(-0.0015, 0.0015)), 6)
            # Label every 5th store per area as 'own' (30 own, 120 competitor) for overlap scoring
            store_type = "own" if i % 5 == 0 else "competitor"

            raw_rows.append(
                {
                    "Store_ID": store_id,
                    "Store_Name": store_name,
                    "Store_Latitude": store_lat,
                    "Store_Longitude": store_lon,
                    "Store_Area": area,
                }
            )
            sample_rows.append(
                {
                    "store_id": store_id,
                    "store_name": store_name,
                    "latitude": store_lat,
                    "longitude": store_lon,
                    "store_area": area,
                    "store_type": store_type,
                    "source_type": "synthetic",
                }
            )
            store_num += 1

    raw_df = pd.DataFrame(raw_rows)
    sample_df = pd.DataFrame(sample_rows)

    raw_path.parent.mkdir(parents=True, exist_ok=True)
    sample_path.parent.mkdir(parents=True, exist_ok=True)
    raw_df.to_csv(raw_path, index=False)
    sample_df.to_csv(sample_path, index=False)
    return raw_df, sample_df


def build_mobility_datasets(raw_path: Path, sample_path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Create deterministic synthetic GPS mobility datasets with realistic temporal/spatial patterns.

    Uses a fixed seed (`RANDOM_SEED = 42`) to simulate:
    - Bimodal lunch (12:00-13:59) and evening (17:00-19:59) footfall peaks.
    - Weekday vs. weekend differences in both overall volume and zone shares.
    - Active traffic across 7 Delhi zones (Z001-Z007) while keeping Z008 as one low-traffic zone.
    """
    rng = np.random.default_rng(RANDOM_SEED)
    start_date = datetime.strptime(START_DATE, "%Y-%m-%d")

    hours_axis = np.arange(9, 21)
    weekday_hour_weights = np.array(
        [0.04, 0.05, 0.07, 0.13, 0.15, 0.08, 0.05, 0.05, 0.10, 0.13, 0.10, 0.05],
        dtype=float,
    )
    weekend_hour_weights = np.array(
        [0.02, 0.04, 0.07, 0.10, 0.13, 0.10, 0.07, 0.08, 0.11, 0.14, 0.10, 0.04],
        dtype=float,
    )

    zone_indices = np.arange(len(_ZONE_SPECS))
    # Z001..Z007 carry regular simulated activity; Z008 stays one low-traffic industrial zone.
    weekday_zone_weights = np.array(
        [0.24, 0.22, 0.20, 0.12, 0.07, 0.07, 0.075, 0.005],
        dtype=float,
    )
    weekend_zone_weights = np.array(
        [0.28, 0.26, 0.24, 0.11, 0.05, 0.05, 0.008, 0.002],
        dtype=float,
    )

    gps_records = []
    for device in range(1, TOTAL_DEVICES + 1):
        for day in range(DAYS):
            day_dt = start_date + timedelta(days=day)
            is_weekend = day_dt.weekday() >= 5
            if is_weekend:
                n_records = int(rng.integers(25, 32))  # ~28 pings/device on weekends
                zone_probs = weekend_zone_weights
                hour_probs = weekend_hour_weights
            else:
                n_records = int(rng.integers(15, 20))  # ~17 pings/device on weekdays
                zone_probs = weekday_zone_weights
                hour_probs = weekday_hour_weights

            spec = _ZONE_SPECS[int(rng.choice(zone_indices, p=zone_probs))]
            center_lat, center_lon = spec["center"]  # type: ignore[misc]
            d_lat = float(spec["d_lat"])  # type: ignore[arg-type]
            d_lon = float(spec["d_lon"])  # type: ignore[arg-type]

            hours = np.sort(rng.choice(hours_axis, size=n_records, p=hour_probs))
            current_lat = float(center_lat) + float(rng.uniform(-0.55 * d_lat, 0.55 * d_lat))
            current_lon = float(center_lon) + float(rng.uniform(-0.55 * d_lon, 0.55 * d_lon))

            min_lat = float(center_lat) - 0.90 * d_lat
            max_lat = float(center_lat) + 0.90 * d_lat
            min_lon = float(center_lon) - 0.90 * d_lon
            max_lon = float(center_lon) + 0.90 * d_lon

            for hour in hours:
                current_lat = float(np.clip(current_lat + rng.normal(0.0, 0.00008), min_lat, max_lat))
                current_lon = float(np.clip(current_lon + rng.normal(0.0, 0.00008), min_lon, max_lon))
                timestamp = day_dt + timedelta(
                    hours=int(hour),
                    minutes=int(rng.integers(0, 60)),
                    seconds=int(rng.integers(0, 60)),
                )
                gps_records.append(
                    {
                        "DeviceID": f"D{device:03d}",
                        "Latitude": round(current_lat, 6),
                        "Longitude": round(current_lon, 6),
                        "Timestamp": timestamp,
                        "Date": timestamp.strftime("%Y-%m-%d"),
                        "Hour": int(timestamp.hour),
                    }
                )

    raw_df = (
        pd.DataFrame(gps_records)
        .sort_values(["DeviceID", "Timestamp"])
        .reset_index(drop=True)
    )

    sample_df = pd.DataFrame(
        {
            "point_id": [f"P{idx:05d}" for idx in range(1, len(raw_df) + 1)],
            "device_id": raw_df["DeviceID"],
            "timestamp": raw_df["Timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S"),
            "date": raw_df["Date"],
            "hour": raw_df["Hour"],
            "latitude": raw_df["Latitude"],
            "longitude": raw_df["Longitude"],
            "source_type": "synthetic",
        }
    )

    raw_path.parent.mkdir(parents=True, exist_ok=True)
    sample_path.parent.mkdir(parents=True, exist_ok=True)
    raw_df.to_csv(raw_path, index=False)
    sample_df.to_csv(sample_path, index=False)
    return raw_df, sample_df


def build_candidate_sites(sample_path: Path) -> pd.DataFrame:
    """Create Day 6 synthetic candidate store sites across Delhi zones."""
    candidates = [
        {
            "candidate_id": "C001",
            "candidate_name": "CP Inner Circle Block B",
            "latitude": 28.6324,
            "longitude": 77.2179,
            "area_name": "Connaught Place",
            "estimated_monthly_rent_inr": 420000,
            "source_type": "synthetic",
        },
        {
            "candidate_id": "C002",
            "candidate_name": "CP Outer Ring Radial",
            "latitude": 28.6292,
            "longitude": 77.2145,
            "area_name": "Connaught Place",
            "estimated_monthly_rent_inr": 310000,
            "source_type": "synthetic",
        },
        {
            "candidate_id": "C003",
            "candidate_name": "Karol Bagh Ajmal Khan North",
            "latitude": 28.6528,
            "longitude": 77.1918,
            "area_name": "Karol Bagh",
            "estimated_monthly_rent_inr": 265000,
            "source_type": "synthetic",
        },
        {
            "candidate_id": "C004",
            "candidate_name": "Karol Bagh Metro Plaza",
            "latitude": 28.6498,
            "longitude": 77.1889,
            "area_name": "Karol Bagh",
            "estimated_monthly_rent_inr": 225000,
            "source_type": "synthetic",
        },
        {
            "candidate_id": "C005",
            "candidate_name": "Lajpat Nagar Central Plaza",
            "latitude": 28.5684,
            "longitude": 77.2442,
            "area_name": "Lajpat Nagar",
            "estimated_monthly_rent_inr": 240000,
            "source_type": "synthetic",
        },
        {
            "candidate_id": "C006",
            "candidate_name": "Lajpat Nagar Ring Road Edge",
            "latitude": 28.5656,
            "longitude": 77.2411,
            "area_name": "Lajpat Nagar",
            "estimated_monthly_rent_inr": 195000,
            "source_type": "synthetic",
        },
        {
            "candidate_id": "C007",
            "candidate_name": "Janpath Corner Arcade",
            "latitude": 28.6248,
            "longitude": 77.2192,
            "area_name": "Janpath",
            "estimated_monthly_rent_inr": 290000,
            "source_type": "synthetic",
        },
        {
            "candidate_id": "C008",
            "candidate_name": "Defence Colony Market Block",
            "latitude": 28.5732,
            "longitude": 77.2338,
            "area_name": "Defence Colony",
            "estimated_monthly_rent_inr": 175000,
            "source_type": "synthetic",
        },
    ]
    df = pd.DataFrame(candidates)
    sample_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(sample_path, index=False)
    return df


def main() -> None:
    zones = build_zones_geojson(SAMPLE_DATA_DIR / "zones.geojson")
    raw_gps, sample_gps = build_mobility_datasets(
        RAW_DATA_DIR / "delhi_gps_data.csv",
        SAMPLE_DATA_DIR / "mobility_points.csv",
    )
    raw_stores, sample_stores = build_stores_datasets(
        RAW_DATA_DIR / "delhi_store_data.csv",
        SAMPLE_DATA_DIR / "stores.csv",
    )
    candidates = build_candidate_sites(SAMPLE_DATA_DIR / "candidate_sites.csv")

    print(f"Day 4 -> zones.geojson: {len(zones)} polygons")
    print(f"Day 5 -> mobility_points.csv: {len(sample_gps)} rows (raw: {len(raw_gps)})")
    print(f"Day 6 -> stores.csv: {len(sample_stores)} rows (raw: {len(raw_stores)})")
    print(f"Day 6 -> candidate_sites.csv: {len(candidates)} rows")


if __name__ == "__main__":
    main()
