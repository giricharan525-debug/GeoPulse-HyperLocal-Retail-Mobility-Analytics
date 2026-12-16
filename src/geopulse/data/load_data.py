"""Reusable geospatial data loading utilities for GeoPulse (Day 8)."""

from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import pandas as pd

from geopulse.config import CRS_GEOGRAPHIC, CRS_PROJECTED, SAMPLE_DATA_DIR
from geopulse.utils.logging_config import get_logger

logger = get_logger(__name__)


def points_from_dataframe(
    df: pd.DataFrame,
    lat_col: str = "latitude",
    lon_col: str = "longitude",
    crs: str = CRS_GEOGRAPHIC,
) -> gpd.GeoDataFrame:
    """Convert a DataFrame with latitude/longitude columns into a Point GeoDataFrame."""
    missing = [col for col in (lat_col, lon_col) if col not in df.columns]
    if missing:
        raise ValueError(f"Missing coordinate columns: {missing}")

    clean_df = df.copy()
    clean_df[lat_col] = pd.to_numeric(clean_df[lat_col], errors="coerce")
    clean_df[lon_col] = pd.to_numeric(clean_df[lon_col], errors="coerce")

    valid_mask = (
        clean_df[lat_col].between(-90.0, 90.0)
        & clean_df[lon_col].between(-180.0, 180.0)
    )
    dropped = int((~valid_mask).sum())
    if dropped > 0:
        logger.warning("Dropping %d rows with invalid or missing coordinates.", dropped)
        clean_df = clean_df.loc[valid_mask].copy()

    geometry = gpd.points_from_xy(clean_df[lon_col], clean_df[lat_col], crs=crs)
    return gpd.GeoDataFrame(clean_df, geometry=geometry, crs=crs)


def load_zones(
    path: Path | None = None,
    crs: str = CRS_GEOGRAPHIC,
) -> gpd.GeoDataFrame:
    """Load zone polygons from GeoJSON and ensure target geographic CRS."""
    target_path = path or (SAMPLE_DATA_DIR / "zones.geojson")
    gdf = gpd.read_file(target_path)
    if gdf.crs is None:
        gdf = gdf.set_crs(crs)
    elif gdf.crs.to_string() != crs:
        gdf = gdf.to_crs(crs)
    return gdf


def load_mobility_points(
    path: Path | None = None,
    as_gdf: bool = True,
    crs: str = CRS_GEOGRAPHIC,
) -> gpd.GeoDataFrame | pd.DataFrame:
    """Load GPS mobility points, parse timestamps, and optionally build Point geometries."""
    target_path = path or (SAMPLE_DATA_DIR / "mobility_points.csv")
    df = pd.read_csv(target_path)
    if "timestamp" not in df.columns:
        raise ValueError("Missing required column 'timestamp' in mobility points dataset.")
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", format="mixed")

    invalid_ts = int(df["timestamp"].isna().sum())
    if invalid_ts > 0:
        logger.warning("Found %d rows with unparseable timestamps; dropping them.", invalid_ts)
        df = df.dropna(subset=["timestamp"]).copy()

    if "date" not in df.columns:
        df["date"] = df["timestamp"].dt.strftime("%Y-%m-%d")
    if "hour" not in df.columns:
        df["hour"] = df["timestamp"].dt.hour

    if as_gdf:
        return points_from_dataframe(df, crs=crs)
    return df


def load_stores(
    path: Path | None = None,
    as_gdf: bool = True,
    crs: str = CRS_GEOGRAPHIC,
) -> gpd.GeoDataFrame | pd.DataFrame:
    """Load existing store locations and optionally convert to a GeoDataFrame."""
    target_path = path or (SAMPLE_DATA_DIR / "stores.csv")
    df = pd.read_csv(target_path)
    return points_from_dataframe(df, crs=crs) if as_gdf else df


def load_candidate_sites(
    path: Path | None = None,
    as_gdf: bool = True,
    crs: str = CRS_GEOGRAPHIC,
) -> gpd.GeoDataFrame | pd.DataFrame:
    """Load candidate store sites and optionally convert to a GeoDataFrame."""
    target_path = path or (SAMPLE_DATA_DIR / "candidate_sites.csv")
    df = pd.read_csv(target_path)
    return points_from_dataframe(df, crs=crs) if as_gdf else df


def load_all_geospatial_data(
    data_dir: Path = SAMPLE_DATA_DIR,
    crs: str = CRS_GEOGRAPHIC,
) -> dict[str, gpd.GeoDataFrame]:
    """Load zones, mobility points, stores, and candidate sites as GeoDataFrames."""
    return {
        "zones": load_zones(data_dir / "zones.geojson", crs=crs),
        "mobility_points": load_mobility_points(data_dir / "mobility_points.csv", as_gdf=True, crs=crs),
        "stores": load_stores(data_dir / "stores.csv", as_gdf=True, crs=crs),
        "candidate_sites": load_candidate_sites(data_dir / "candidate_sites.csv", as_gdf=True, crs=crs),
    }


def main() -> None:
    datasets = load_all_geospatial_data()
    for name, gdf in datasets.items():
        area_note = ""
        if name == "zones":
            total_km2 = float(gdf.to_crs(CRS_PROJECTED).area.sum() / 1e6)
            area_note = f" | total_area_km2={total_km2:.3f}"
        print(
            f"{name}: rows={len(gdf)} | crs={gdf.crs} | "
            f"geom_types={gdf.geom_type.unique().tolist()}{area_note}"
        )


if __name__ == "__main__":
    main()
