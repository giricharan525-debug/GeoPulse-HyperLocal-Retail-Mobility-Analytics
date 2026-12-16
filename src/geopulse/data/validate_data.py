"""Data quality checks for GeoPulse input datasets (Day 7)."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

import geopandas as gpd
import pandas as pd

from geopulse.config import CRS_GEOGRAPHIC, SAMPLE_DATA_DIR
from geopulse.utils.logging_config import get_logger

logger = get_logger(__name__)

VALID_ZONE_TYPES = {"commercial", "residential", "industrial", "mixed-use"}
VALID_STORE_TYPES = {"own", "competitor"}


@dataclass
class ValidationResult:
    """Structured QA summary for a single dataset."""

    dataset_name: str
    row_count: int
    passed: bool
    checks: dict[str, int | bool | str] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _missing_columns(columns: Iterable[str], required: Iterable[str]) -> list[str]:
    col_set = set(columns)
    return [col for col in required if col not in col_set]


def _validate_point_table(
    df: pd.DataFrame,
    dataset_name: str,
    id_col: str,
    required_cols: list[str],
    lat_col: str = "latitude",
    lon_col: str = "longitude",
) -> ValidationResult:
    """Run shared schema, null, duplicate-ID, and WGS84 coordinate checks."""
    errors: list[str] = []
    warnings: list[str] = []
    checks: dict[str, int | bool | str] = {}

    missing_cols = _missing_columns(df.columns, required_cols)
    if missing_cols:
        errors.append(f"Missing required columns: {missing_cols}")
        return ValidationResult(dataset_name, len(df), False, checks, errors, warnings)

    if df.empty:
        errors.append("Dataset is empty.")
        return ValidationResult(dataset_name, 0, False, checks, errors, warnings)

    null_count = int(df[required_cols].isnull().sum().sum())
    dup_id_count = int(df[id_col].duplicated().sum())
    dup_row_count = int(df.duplicated().sum())

    lat_num = pd.to_numeric(df[lat_col], errors="coerce")
    lon_num = pd.to_numeric(df[lon_col], errors="coerce")
    invalid_lat = int((lat_num.isna() | ~lat_num.between(-90.0, 90.0)).sum())
    invalid_lon = int((lon_num.isna() | ~lon_num.between(-180.0, 180.0)).sum())

    checks.update(
        {
            "missing_required_values": null_count,
            "duplicate_ids": dup_id_count,
            "duplicate_rows": dup_row_count,
            "invalid_latitudes": invalid_lat,
            "invalid_longitudes": invalid_lon,
        }
    )

    if null_count > 0:
        errors.append(f"Found {null_count} missing values in required columns.")
    if dup_id_count > 0:
        errors.append(f"Found {dup_id_count} duplicate values in '{id_col}'.")
    if dup_row_count > 0:
        warnings.append(f"Found {dup_row_count} exact duplicate rows.")
    if invalid_lat > 0:
        errors.append(f"Found {invalid_lat} out-of-range or non-numeric latitudes.")
    if invalid_lon > 0:
        errors.append(f"Found {invalid_lon} out-of-range or non-numeric longitudes.")

    return ValidationResult(
        dataset_name=dataset_name,
        row_count=len(df),
        passed=len(errors) == 0,
        checks=checks,
        errors=errors,
        warnings=warnings,
    )


def _has_interior_overlap(geom_a, geom_b) -> bool:
    """Return True when two valid geometries overlap in interior area (touching borders allowed)."""
    if geom_a is None or geom_b is None:
        return False
    if geom_a.is_empty or geom_b.is_empty or not geom_a.is_valid or not geom_b.is_valid:
        return False
    if not geom_a.intersects(geom_b) or geom_a.touches(geom_b):
        return False
    return geom_a.intersection(geom_b).area > 0


def validate_zones(zones_gdf: gpd.GeoDataFrame) -> ValidationResult:
    """Validate zone polygons, required attributes, CRS, and overlaps."""
    required = ["zone_id", "zone_name", "zone_type", "geometry"]
    errors: list[str] = []
    warnings: list[str] = []
    checks: dict[str, int | bool | str] = {}

    missing_cols = _missing_columns(zones_gdf.columns, required)
    if missing_cols:
        errors.append(f"Missing required columns: {missing_cols}")
        return ValidationResult("zones", len(zones_gdf), False, checks, errors, warnings)

    if zones_gdf.empty:
        errors.append("Zones dataset is empty.")
        return ValidationResult("zones", 0, False, checks, errors, warnings)

    null_attrs = int(zones_gdf[["zone_id", "zone_name", "zone_type"]].isnull().sum().sum())
    dup_ids = int(zones_gdf["zone_id"].duplicated().sum())
    empty_geoms = int(zones_gdf.geometry.isna().sum() + zones_gdf.geometry.is_empty.sum())
    invalid_geoms = int((~zones_gdf.geometry.is_valid).sum())
    unknown_types = sorted(set(zones_gdf["zone_type"].dropna().unique()) - VALID_ZONE_TYPES)
    zone_type_count = int(zones_gdf["zone_type"].nunique())

    geoms = zones_gdf.geometry.tolist()
    overlap_pairs = sum(
        1
        for i in range(len(geoms))
        for j in range(i + 1, len(geoms))
        if _has_interior_overlap(geoms[i], geoms[j])
    )

    crs_str = str(zones_gdf.crs) if zones_gdf.crs is not None else "None"
    checks.update(
        {
            "missing_required_values": null_attrs,
            "duplicate_ids": dup_ids,
            "empty_geometries": empty_geoms,
            "invalid_geometries": invalid_geoms,
            "zone_types_present": zone_type_count,
            "overlapping_zone_pairs": overlap_pairs,
            "crs": crs_str,
        }
    )

    if null_attrs > 0:
        errors.append(f"Found {null_attrs} missing zone attribute values.")
    if dup_ids > 0:
        errors.append(f"Found {dup_ids} duplicate zone_id values.")
    if empty_geoms > 0:
        errors.append(f"Found {empty_geoms} missing or empty zone geometries.")
    if invalid_geoms > 0:
        errors.append(f"Found {invalid_geoms} invalid polygon geometries.")
    if zone_type_count < 3:
        errors.append(f"Expected at least 3 zone types, found {zone_type_count}.")
    if unknown_types:
        warnings.append(f"Unrecognized zone_type values: {unknown_types}")
    if overlap_pairs > 0:
        warnings.append(f"Found {overlap_pairs} intersecting/overlapping zone pairs.")
    if zones_gdf.crs is None or zones_gdf.crs.to_string() != CRS_GEOGRAPHIC:
        warnings.append(f"Expected CRS {CRS_GEOGRAPHIC}, got {crs_str}.")

    return ValidationResult("zones", len(zones_gdf), len(errors) == 0, checks, errors, warnings)


def validate_mobility_points(df: pd.DataFrame) -> ValidationResult:
    """Validate mobility GPS points, timestamps, hours, and coordinates."""
    required = ["point_id", "timestamp", "latitude", "longitude", "source_type"]
    result = _validate_point_table(df, "mobility_points", "point_id", required)
    if not result.passed and _missing_columns(df.columns, required):
        return result

    parsed_ts = pd.to_datetime(df["timestamp"], errors="coerce", format="mixed")
    invalid_ts = int(parsed_ts.isna().sum())
    result.checks["invalid_timestamps"] = invalid_ts
    if invalid_ts > 0:
        result.errors.append(f"Found {invalid_ts} unparseable timestamps.")

    if "hour" in df.columns:
        hour_num = pd.to_numeric(df["hour"], errors="coerce")
        invalid_hours = int((hour_num.isna() | ~hour_num.between(0, 23)).sum())
        result.checks["invalid_hours"] = invalid_hours
        if invalid_hours > 0:
            result.errors.append(f"Found {invalid_hours} invalid hour values outside 0..23.")

    if "device_id" in df.columns:
        result.checks["unique_devices"] = int(df["device_id"].nunique())

    result.passed = len(result.errors) == 0
    return result


def validate_stores(df: pd.DataFrame) -> ValidationResult:
    """Validate existing stores dataset and store_type labels."""
    required = ["store_id", "store_name", "latitude", "longitude", "store_type"]
    result = _validate_point_table(df, "stores", "store_id", required)
    if not result.passed and _missing_columns(df.columns, required):
        return result

    unknown_types = sorted(set(df["store_type"].dropna().unique()) - VALID_STORE_TYPES)
    result.checks["unknown_store_types"] = len(unknown_types)
    if unknown_types:
        result.warnings.append(f"Unexpected store_type values: {unknown_types}")
    result.passed = len(result.errors) == 0
    return result


def validate_candidate_sites(df: pd.DataFrame) -> ValidationResult:
    """Validate candidate store sites dataset."""
    required = ["candidate_id", "candidate_name", "latitude", "longitude"]
    result = _validate_point_table(df, "candidate_sites", "candidate_id", required)
    if not result.passed and _missing_columns(df.columns, required):
        return result

    if "estimated_monthly_rent_inr" in df.columns:
        rent_num = pd.to_numeric(df["estimated_monthly_rent_inr"], errors="coerce")
        invalid_rent = int((rent_num.isna() | (rent_num <= 0)).sum())
        result.checks["invalid_rent_values"] = invalid_rent
        if invalid_rent > 0:
            result.errors.append(f"Found {invalid_rent} non-positive or invalid rent values.")

    result.passed = len(result.errors) == 0
    return result


def validate_all_sample_datasets(data_dir: Path = SAMPLE_DATA_DIR) -> dict[str, ValidationResult]:
    """Load raw files from data_dir and return validation reports for all datasets."""
    zones_gdf = gpd.read_file(data_dir / "zones.geojson")
    mobility_df = pd.read_csv(data_dir / "mobility_points.csv")
    stores_df = pd.read_csv(data_dir / "stores.csv")
    candidates_df = pd.read_csv(data_dir / "candidate_sites.csv")

    results = {
        "zones": validate_zones(zones_gdf),
        "mobility_points": validate_mobility_points(mobility_df),
        "stores": validate_stores(stores_df),
        "candidate_sites": validate_candidate_sites(candidates_df),
    }
    for name, res in results.items():
        status = "PASSED" if res.passed else "FAILED"
        logger.info("%s (%s rows): %s | checks=%s", name, res.row_count, status, res.checks)
        for warning in res.warnings:
            logger.warning("%s warning: %s", name, warning)
        for error in res.errors:
            logger.error("%s error: %s", name, error)
    return results


def main() -> None:
    results = validate_all_sample_datasets()
    failed = [name for name, res in results.items() if not res.passed]
    for name, res in results.items():
        status = "PASSED" if res.passed else "FAILED"
        print(f"[{status}] {name}: rows={res.row_count} checks={res.checks}")
        if res.warnings:
            print(f"  warnings: {res.warnings}")
        if res.errors:
            print(f"  errors: {res.errors}")
    if failed:
        raise SystemExit(f"Validation failed for: {failed}")


if __name__ == "__main__":
    main()
