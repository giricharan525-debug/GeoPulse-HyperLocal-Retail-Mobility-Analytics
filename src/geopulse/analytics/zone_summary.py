"""Daily totals, peak hours, average traffic, and zone-type summaries (Day 12)."""

from __future__ import annotations

import geopandas as gpd
import pandas as pd

from geopulse.spatial.zone_detection import compute_zone_areas_km2


def summarize_daily_footfall(hourly_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate hourly footfall into daily totals per zone."""
    cols = [
        "zone_id",
        "zone_name",
        "zone_type",
        "date",
        "daily_observations",
        "active_hours",
        "avg_hourly_observations",
    ]
    if hourly_df.empty:
        return pd.DataFrame(columns=cols)

    group_cols = [c for c in ("zone_id", "zone_name", "zone_type", "date") if c in hourly_df.columns]
    daily = (
        hourly_df.groupby(group_cols, dropna=False)
        .agg(
            daily_observations=("observation_count", "sum"),
            active_hours=("hour", "nunique"),
            avg_hourly_observations=("observation_count", "mean"),
        )
        .reset_index()
        .sort_values(["zone_id", "date"])
        .reset_index(drop=True)
    )
    daily["avg_hourly_observations"] = daily["avg_hourly_observations"].round(2)
    return daily


def compute_hourly_profile(hourly_df: pd.DataFrame) -> pd.DataFrame:
    """Compute total and average observations by zone and hour of day."""
    cols = [
        "zone_id",
        "zone_name",
        "zone_type",
        "hour",
        "total_observations",
        "avg_observations_per_day",
    ]
    if hourly_df.empty:
        return pd.DataFrame(columns=cols)

    group_cols = [c for c in ("zone_id", "zone_name", "zone_type", "hour") if c in hourly_df.columns]
    profile = (
        hourly_df.groupby(group_cols, dropna=False)
        .agg(
            total_observations=("observation_count", "sum"),
            avg_observations_per_day=("observation_count", "mean"),
        )
        .reset_index()
        .sort_values(["zone_id", "hour"])
        .reset_index(drop=True)
    )
    profile["avg_observations_per_day"] = profile["avg_observations_per_day"].round(2)
    return profile


def summarize_zones(
    hourly_df: pd.DataFrame,
    zones_gdf: gpd.GeoDataFrame | None = None,
) -> pd.DataFrame:
    """Compute total traffic, daily/hourly averages, peak hour, and optional density per zone.

    When zones_gdf is provided, anchors on the full zone catalog so zero-traffic zones
    are retained with 0 observations, 0 averages, and NA peak_hour.
    """
    cols = [
        "zone_id",
        "zone_name",
        "zone_type",
        "total_observations",
        "active_days",
        "avg_daily_observations",
        "avg_hourly_observations",
        "peak_hour",
        "peak_hour_observations",
    ]
    has_zones_catalog = zones_gdf is not None and not zones_gdf.empty

    if hourly_df.empty and not has_zones_catalog:
        return pd.DataFrame(columns=cols)

    has_unique_devices = (
        not hourly_df.empty
        and "unique_device_count" in hourly_df.columns
        and hourly_df["unique_device_count"].notna().any()
    )

    if not hourly_df.empty:
        daily = summarize_daily_footfall(hourly_df)
        profile = compute_hourly_profile(hourly_df)

        group_cols = [c for c in ("zone_id", "zone_name", "zone_type") if c in hourly_df.columns]
        agg_spec: dict[str, tuple[str, str]] = {
            "total_observations": ("observation_count", "sum"),
            "active_days": ("date", "nunique"),
            "avg_hourly_observations": ("observation_count", "mean"),
        }
        if has_unique_devices:
            agg_spec["avg_hourly_unique_devices"] = ("unique_device_count", "mean")

        base = hourly_df.groupby(group_cols, dropna=False).agg(**agg_spec).reset_index()

        daily_avg = (
            daily.groupby("zone_id", dropna=False)["daily_observations"]
            .mean()
            .rename("avg_daily_observations")
            .reset_index()
        )

        peak_idx = profile.groupby("zone_id")["total_observations"].idxmax()
        peaks = profile.loc[peak_idx, ["zone_id", "hour", "total_observations"]].rename(
            columns={"hour": "peak_hour", "total_observations": "peak_hour_observations"}
        )

        summary = base.merge(daily_avg, on="zone_id", how="left").merge(peaks, on="zone_id", how="left")
    else:
        summary = pd.DataFrame(columns=cols)

    if has_zones_catalog:
        zones_with_area = compute_zone_areas_km2(zones_gdf)
        catalog_cols = [c for c in ("zone_id", "zone_name", "zone_type", "area_km2") if c in zones_with_area.columns]
        anchor = zones_with_area[catalog_cols].copy()

        metric_cols = [
            "zone_id",
            "total_observations",
            "active_days",
            "avg_daily_observations",
            "avg_hourly_observations",
            "peak_hour",
            "peak_hour_observations",
        ]
        if has_unique_devices:
            metric_cols.append("avg_hourly_unique_devices")

        existing_metric_cols = [c for c in metric_cols if c in summary.columns]
        summary = anchor.merge(summary[existing_metric_cols], on="zone_id", how="left")

        fill_defaults: dict[str, int | float] = {
            "total_observations": 0,
            "active_days": 0,
            "avg_daily_observations": 0.0,
            "avg_hourly_observations": 0.0,
            "peak_hour_observations": 0,
        }
        if has_unique_devices:
            fill_defaults["avg_hourly_unique_devices"] = 0.0

        for col_name, default_val in fill_defaults.items():
            if col_name not in summary.columns:
                summary[col_name] = default_val
        summary = summary.fillna(fill_defaults)

        for int_col in ("total_observations", "active_days", "peak_hour_observations"):
            summary[int_col] = summary[int_col].astype(int)
        if "peak_hour" not in summary.columns:
            summary["peak_hour"] = pd.Series(pd.NA, index=summary.index, dtype="Int64")
        else:
            summary["peak_hour"] = pd.to_numeric(summary["peak_hour"], errors="coerce").astype("Int64")

        summary["observations_per_km2"] = (
            (summary["total_observations"] / summary["area_km2"].replace(0, pd.NA))
            .fillna(0.0)
            .round(1)
        )
    else:
        summary["peak_hour"] = pd.to_numeric(summary["peak_hour"], errors="coerce").astype("Int64")

    summary["avg_daily_observations"] = summary["avg_daily_observations"].round(2)
    summary["avg_hourly_observations"] = summary["avg_hourly_observations"].round(2)
    if "avg_hourly_unique_devices" in summary.columns:
        summary["avg_hourly_unique_devices"] = summary["avg_hourly_unique_devices"].round(2)

    return (
        summary.sort_values(["total_observations", "zone_id"], ascending=[False, True])
        .reset_index(drop=True)
    )


def summarize_by_zone_type(
    hourly_df: pd.DataFrame,
    zones_gdf: gpd.GeoDataFrame | None = None,
) -> pd.DataFrame:
    """Summarize footfall observations and share of traffic by zone_type."""
    cols = [
        "zone_type",
        "zones_in_catalog",
        "zones_with_traffic",
        "total_observations",
        "share_of_observations_pct",
        "avg_hourly_observations",
        "peak_hour",
    ]
    if hourly_df.empty or "zone_type" not in hourly_df.columns:
        return pd.DataFrame(columns=cols)

    total_all = float(hourly_df["observation_count"].sum())
    by_type = (
        hourly_df.groupby("zone_type", dropna=False)
        .agg(
            zones_with_traffic=("zone_id", "nunique"),
            total_observations=("observation_count", "sum"),
            avg_hourly_observations=("observation_count", "mean"),
        )
        .reset_index()
    )
    by_type["share_of_observations_pct"] = (
        ((by_type["total_observations"] / total_all) * 100.0).round(2) if total_all > 0 else 0.0
    )
    by_type["avg_hourly_observations"] = by_type["avg_hourly_observations"].round(2)

    type_hour = (
        hourly_df.groupby(["zone_type", "hour"], dropna=False)["observation_count"]
        .sum()
        .reset_index()
    )
    peak_idx = type_hour.groupby("zone_type")["observation_count"].idxmax()
    type_peaks = type_hour.loc[peak_idx, ["zone_type", "hour"]].rename(columns={"hour": "peak_hour"})
    by_type = by_type.merge(type_peaks, on="zone_type", how="left")

    if zones_gdf is not None and not zones_gdf.empty and "zone_type" in zones_gdf.columns:
        catalog_counts = (
            zones_gdf.groupby("zone_type", dropna=False)["zone_id"]
            .nunique()
            .rename("zones_in_catalog")
            .reset_index()
        )
        by_type = catalog_counts.merge(by_type, on="zone_type", how="left").fillna(
            {
                "zones_with_traffic": 0,
                "total_observations": 0,
                "share_of_observations_pct": 0.0,
                "avg_hourly_observations": 0.0,
            }
        )
        for int_col in ("zones_with_traffic", "total_observations"):
            by_type[int_col] = by_type[int_col].astype(int)

    return by_type.sort_values("total_observations", ascending=False).reset_index(drop=True)
