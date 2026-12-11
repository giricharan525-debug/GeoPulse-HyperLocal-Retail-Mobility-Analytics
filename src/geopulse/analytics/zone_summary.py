"""Daily totals, peak hours, average traffic, and zone-type summaries (Day 12)."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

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


def build_hourly_traffic_series(
    hourly_df: pd.DataFrame,
    hours: Iterable[int] | None = None,
    hour_range: tuple[int, int] | None = None,
) -> pd.DataFrame:
    """Aggregate observations by hour of day and fill inactive hours in scope with 0."""
    if hours is not None:
        axis_hours = sorted({int(h) for h in hours if 0 <= int(h) <= 23})
    elif hour_range is not None:
        start_h, end_h = int(hour_range[0]), int(hour_range[1])
        if start_h > end_h:
            start_h, end_h = end_h, start_h
        axis_hours = list(range(max(0, start_h), min(23, end_h) + 1))
    else:
        axis_hours = list(range(24))

    if not axis_hours:
        return pd.DataFrame(columns=["hour", "hour_label", "total_observations"])

    base = pd.DataFrame({"hour": axis_hours})
    if not hourly_df.empty and {"hour", "observation_count"}.issubset(hourly_df.columns):
        agg = (
            hourly_df.groupby("hour", dropna=False)["observation_count"]
            .sum()
            .rename("total_observations")
            .reset_index()
        )
        merged = base.merge(agg, on="hour", how="left")
    else:
        merged = base.copy()
        merged["total_observations"] = 0

    merged["total_observations"] = merged["total_observations"].fillna(0).astype(int)
    merged["hour_label"] = merged["hour"].apply(lambda h: f"{int(h):02d}:00")
    return merged[["hour", "hour_label", "total_observations"]]


def _analyze_hourly_distribution(hourly_df: pd.DataFrame) -> dict[str, Any]:
    """Summarize peak hour, tie status, and flat/near-uniform behavior for an hourly table."""
    if not hourly_df.empty and {"hour", "observation_count"}.issubset(hourly_df.columns):
        hour_totals = (
            hourly_df.groupby("hour", dropna=False)["observation_count"]
            .sum()
            .reset_index()
            .sort_values("hour")
        )
        hour_totals = hour_totals.loc[hour_totals["observation_count"] > 0]
    else:
        hour_totals = pd.DataFrame(columns=["hour", "observation_count"])

    if hour_totals.empty:
        return {
            "peak_hour": None,
            "peak_hour_label": "No traffic",
            "peak_hour_observations": 0,
            "peak_hour_tied": False,
            "peak_hour_tied_hours": [],
            "hourly_is_flat": False,
            "hourly_is_near_uniform": False,
            "hourly_cv_pct": 0.0,
            "hourly_peak_lift_pct": 0.0,
            "hourly_mean_observations": 0.0,
        }

    counts = hour_totals["observation_count"].astype(float)
    max_h_obs = int(counts.max())
    min_h_obs = int(counts.min())
    mean_h_obs = float(counts.mean())
    tied_hours = sorted(
        int(h) for h in hour_totals.loc[hour_totals["observation_count"] == max_h_obs, "hour"]
    )
    n_active_hours = len(hour_totals)
    hourly_is_flat = n_active_hours > 1 and min_h_obs == max_h_obs
    hourly_peak_lift_pct = (
        round(((max_h_obs - mean_h_obs) / mean_h_obs * 100.0), 1) if mean_h_obs > 0 else 0.0
    )
    hourly_cv_pct = (
        round(float(counts.std(ddof=0) / mean_h_obs * 100.0), 1)
        if n_active_hours > 1 and mean_h_obs > 0
        else 0.0
    )
    hourly_is_near_uniform = (not hourly_is_flat) and (n_active_hours > 1) and (hourly_peak_lift_pct < 5.0)
    peak_hour_tied = len(tied_hours) > 1
    if hourly_is_flat:
        peak_hour_label = "Flat (tied)"
    elif peak_hour_tied:
        peak_hour_label = f"{tied_hours[0]:02d}:00 (+{len(tied_hours) - 1} tie)"
    else:
        peak_hour_label = f"{tied_hours[0]:02d}:00"

    return {
        "peak_hour": tied_hours[0],
        "peak_hour_label": peak_hour_label,
        "peak_hour_observations": max_h_obs,
        "peak_hour_tied": peak_hour_tied,
        "peak_hour_tied_hours": tied_hours,
        "hourly_is_flat": hourly_is_flat,
        "hourly_is_near_uniform": hourly_is_near_uniform,
        "hourly_cv_pct": hourly_cv_pct,
        "hourly_peak_lift_pct": hourly_peak_lift_pct,
        "hourly_mean_observations": round(mean_h_obs, 1),
    }


def compute_dashboard_kpis(
    hourly_df: pd.DataFrame,
    zones_gdf: gpd.GeoDataFrame | None = None,
    zone_summary_df: pd.DataFrame | None = None,
    matched_points_df: pd.DataFrame | None = None,
    unmatched_points: int = 0,
) -> dict[str, Any]:
    """Compute Day 18 KPI metrics cleanly handling ties, flat hours, and empty states."""
    summary = (
        zone_summary_df
        if zone_summary_df is not None
        else summarize_zones(hourly_df, zones_gdf=zones_gdf)
    )

    total_observations = (
        int(hourly_df["observation_count"].sum())
        if not hourly_df.empty and "observation_count" in hourly_df.columns
        else 0
    )

    unique_devices: int | None = None
    if matched_points_df is not None and "device_id" in matched_points_df.columns:
        unique_devices = int(matched_points_df["device_id"].dropna().nunique())

    if (
        not hourly_df.empty
        and "unique_device_count" in hourly_df.columns
        and hourly_df["unique_device_count"].notna().any()
    ):
        avg_hourly_unique_devices = round(float(hourly_df["unique_device_count"].mean()), 1)
    else:
        avg_hourly_unique_devices = 0.0

    zones_in_scope = int(len(summary)) if not summary.empty else 0
    zones_with_traffic = (
        int((summary["total_observations"] > 0).sum()) if not summary.empty else 0
    )
    zero_traffic_zones = max(zones_in_scope - zones_with_traffic, 0)
    coverage_pct = round((zones_with_traffic / zones_in_scope * 100.0), 1) if zones_in_scope else 0.0

    # Busiest zone with explicit tie detection
    positive_zones = (
        summary.loc[summary["total_observations"] > 0] if not summary.empty else pd.DataFrame()
    )
    if positive_zones.empty:
        busiest_zone_name = "No traffic"
        busiest_zone_id = None
        busiest_zone_type = ""
        busiest_zone_observations = 0
        busiest_zone_share_pct = 0.0
        busiest_zone_tied = False
        busiest_zone_tied_names: list[str] = []
    else:
        max_zone_obs = int(positive_zones["total_observations"].max())
        tied_zones = positive_zones.loc[
            positive_zones["total_observations"] == max_zone_obs
        ].sort_values("zone_id")
        first_zone = tied_zones.iloc[0]
        busiest_zone_tied = len(tied_zones) > 1
        busiest_zone_tied_names = [str(name) for name in tied_zones["zone_name"]]
        busiest_zone_name = (
            f"{first_zone['zone_name']} (+{len(tied_zones) - 1} tie)"
            if busiest_zone_tied
            else str(first_zone["zone_name"])
        )
        busiest_zone_id = str(first_zone["zone_id"])
        busiest_zone_type = str(first_zone.get("zone_type", ""))
        busiest_zone_observations = max_zone_obs
        busiest_zone_share_pct = (
            round((max_zone_obs / total_observations * 100.0), 1) if total_observations else 0.0
        )

    hour_stats = _analyze_hourly_distribution(hourly_df)

    return {
        "total_observations": total_observations,
        "unique_devices": unique_devices,
        "avg_hourly_unique_devices": avg_hourly_unique_devices,
        "unmatched_points": int(unmatched_points),
        "zones_in_scope": zones_in_scope,
        "zones_with_traffic": zones_with_traffic,
        "zero_traffic_zones": zero_traffic_zones,
        "coverage_pct": coverage_pct,
        "busiest_zone_name": busiest_zone_name,
        "busiest_zone_id": busiest_zone_id,
        "busiest_zone_type": busiest_zone_type,
        "busiest_zone_observations": busiest_zone_observations,
        "busiest_zone_share_pct": busiest_zone_share_pct,
        "busiest_zone_tied": busiest_zone_tied,
        "busiest_zone_tied_names": busiest_zone_tied_names,
        **hour_stats,
    }


def compare_zones(
    hourly_df: pd.DataFrame,
    zones_gdf: gpd.GeoDataFrame,
    zone_ids: Iterable[str],
    matched_points_df: pd.DataFrame | None = None,
    hours: Iterable[int] | None = None,
    hour_range: tuple[int, int] | None = None,
) -> dict[str, Any]:
    """Compare two or more selected zones across hourly traffic, daily totals, and peak times."""
    selected_ids = list(dict.fromkeys(str(zid).strip() for zid in zone_ids if str(zid).strip()))
    empty_table_cols = [
        "zone_id",
        "zone_name",
        "zone_type",
        "area_km2",
        "total_observations",
        "unique_devices",
        "active_days",
        "avg_daily_observations",
        "avg_hourly_observations",
        "observations_per_km2",
        "peak_hour_label",
        "peak_hour_observations",
        "peak_pattern",
    ]
    if zones_gdf.empty or not selected_ids:
        return {
            "selected_zone_ids": selected_ids,
            "has_enough_zones": False,
            "comparison_table": pd.DataFrame(columns=empty_table_cols),
            "hourly_comparison": pd.DataFrame(
                columns=["zone_id", "zone_name", "zone_type", "hour", "hour_label", "total_observations"]
            ),
            "daily_comparison": pd.DataFrame(
                columns=["zone_id", "zone_name", "zone_type", "date", "daily_observations"]
            ),
        }

    sub_zones = zones_gdf.loc[zones_gdf["zone_id"].astype(str).isin(selected_ids)].copy()
    ordered_ids = [zid for zid in selected_ids if zid in set(sub_zones["zone_id"].astype(str))]
    if sub_zones.empty:
        return {
            "selected_zone_ids": [],
            "has_enough_zones": False,
            "comparison_table": pd.DataFrame(columns=empty_table_cols),
            "hourly_comparison": pd.DataFrame(
                columns=["zone_id", "zone_name", "zone_type", "hour", "hour_label", "total_observations"]
            ),
            "daily_comparison": pd.DataFrame(
                columns=["zone_id", "zone_name", "zone_type", "date", "daily_observations"]
            ),
        }

    sub_hourly = (
        hourly_df.loc[hourly_df["zone_id"].astype(str).isin(ordered_ids)].copy()
        if not hourly_df.empty and "zone_id" in hourly_df.columns
        else pd.DataFrame(columns=hourly_df.columns)
    )
    summary_df = summarize_zones(sub_hourly, zones_gdf=sub_zones)

    has_device_points = (
        matched_points_df is not None
        and not matched_points_df.empty
        and {"zone_id", "device_id"}.issubset(matched_points_df.columns)
    )
    if has_device_points:
        dev_counts = (
            matched_points_df.loc[matched_points_df["zone_id"].astype(str).isin(ordered_ids)]
            .groupby("zone_id", dropna=False)["device_id"]
            .nunique()
            .to_dict()
        )
    else:
        dev_counts = {}

    table_rows: list[dict[str, Any]] = []
    hourly_parts: list[pd.DataFrame] = []

    for zid in ordered_ids:
        z_row = summary_df.loc[summary_df["zone_id"].astype(str) == zid].iloc[0]
        z_name = str(z_row["zone_name"])
        z_type = str(z_row["zone_type"])
        z_hourly = (
            sub_hourly.loc[sub_hourly["zone_id"].astype(str) == zid]
            if not sub_hourly.empty
            else pd.DataFrame()
        )

        series_df = build_hourly_traffic_series(z_hourly, hours=hours, hour_range=hour_range)
        series_df["zone_id"] = zid
        series_df["zone_name"] = z_name
        series_df["zone_type"] = z_type
        hourly_parts.append(
            series_df[["zone_id", "zone_name", "zone_type", "hour", "hour_label", "total_observations"]]
        )

        z_stats = _analyze_hourly_distribution(z_hourly)
        if int(z_row["total_observations"]) == 0:
            peak_pattern = "No traffic"
        elif z_stats["hourly_is_flat"]:
            peak_pattern = "Flat (all active hours tied)"
        elif z_stats["hourly_is_near_uniform"]:
            peak_pattern = f"Nearly uniform (+{z_stats['hourly_peak_lift_pct']:.1f}%)"
        elif z_stats["peak_hour_tied"]:
            peak_pattern = f"Tied peak ({len(z_stats['peak_hour_tied_hours'])} hours)"
        else:
            peak_pattern = f"Clear peak (+{z_stats['hourly_peak_lift_pct']:.1f}%)"

        unique_devs: int | object = int(dev_counts.get(zid, 0)) if matched_points_df is not None else pd.NA
        table_rows.append(
            {
                "zone_id": zid,
                "zone_name": z_name,
                "zone_type": z_type,
                "area_km2": float(z_row.get("area_km2", 0.0)),
                "total_observations": int(z_row["total_observations"]),
                "unique_devices": unique_devs,
                "active_days": int(z_row["active_days"]),
                "avg_daily_observations": float(z_row["avg_daily_observations"]),
                "avg_hourly_observations": float(z_row["avg_hourly_observations"]),
                "observations_per_km2": float(z_row.get("observations_per_km2", 0.0)),
                "peak_hour_label": z_stats["peak_hour_label"],
                "peak_hour_observations": int(z_stats["peak_hour_observations"]),
                "peak_pattern": peak_pattern,
            }
        )

    hourly_comparison = (
        pd.concat(hourly_parts, ignore_index=True)
        if hourly_parts
        else pd.DataFrame(
            columns=["zone_id", "zone_name", "zone_type", "hour", "hour_label", "total_observations"]
        )
    )

    daily_raw = summarize_daily_footfall(sub_hourly)
    if not daily_raw.empty:
        all_dates = sorted(daily_raw["date"].astype(str).unique().tolist())
        daily_parts: list[pd.DataFrame] = []
        for zid in ordered_ids:
            z_row = summary_df.loc[summary_df["zone_id"].astype(str) == zid].iloc[0]
            base_d = pd.DataFrame({"date": all_dates})
            z_d = daily_raw.loc[daily_raw["zone_id"].astype(str) == zid, ["date", "daily_observations"]]
            merged_d = base_d.merge(z_d, on="date", how="left").fillna({"daily_observations": 0})
            merged_d["daily_observations"] = merged_d["daily_observations"].astype(int)
            merged_d["zone_id"] = zid
            merged_d["zone_name"] = str(z_row["zone_name"])
            merged_d["zone_type"] = str(z_row["zone_type"])
            daily_parts.append(
                merged_d[["zone_id", "zone_name", "zone_type", "date", "daily_observations"]]
            )
        daily_comparison = pd.concat(daily_parts, ignore_index=True)
    else:
        daily_comparison = pd.DataFrame(
            columns=["zone_id", "zone_name", "zone_type", "date", "daily_observations"]
        )

    return {
        "selected_zone_ids": ordered_ids,
        "has_enough_zones": len(ordered_ids) >= 2,
        "comparison_table": pd.DataFrame(table_rows),
        "hourly_comparison": hourly_comparison,
        "daily_comparison": daily_comparison,
    }
