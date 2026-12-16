"""Hourly footfall aggregation for zone-assigned mobility observations (Day 11).

Metric definition:
- observation_count: Total GPS observation pings falling inside a zone during a
  given date and hour. This measures observation density, not verified store visits.
- unique_device_count: Count of distinct anonymized device_id values observed in
  that zone/date/hour (present when device_id exists in the input).
"""

from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

from geopulse.utils.logging_config import get_logger

logger = get_logger(__name__)

EMPTY_HOURLY_COLUMNS = [
    "zone_id",
    "zone_name",
    "zone_type",
    "date",
    "hour",
    "observation_count",
    "unique_device_count",
]


def aggregate_hourly_footfall(
    joined_points: pd.DataFrame,
    include_unique_devices: bool = True,
) -> pd.DataFrame:
    """Aggregate zone-matched mobility observations into zone_footfall_hourly."""
    if joined_points.empty or "zone_id" not in joined_points.columns:
        return pd.DataFrame(columns=EMPTY_HOURLY_COLUMNS)

    matched = joined_points.loc[joined_points["zone_id"].notna()].copy()
    if matched.empty:
        return pd.DataFrame(columns=EMPTY_HOURLY_COLUMNS)

    if "timestamp" in matched.columns:
        ts = pd.to_datetime(matched["timestamp"], errors="coerce")
        valid_ts = ts.notna()
        if not valid_ts.all():
            dropped = int((~valid_ts).sum())
            logger.warning("Dropping %d matched rows with invalid timestamps.", dropped)
            matched = matched.loc[valid_ts].copy()
            ts = ts.loc[valid_ts]
        if matched.empty:
            return pd.DataFrame(columns=EMPTY_HOURLY_COLUMNS)
        matched["date"] = ts.dt.strftime("%Y-%m-%d")
        matched["hour"] = ts.dt.hour.astype(int)
    elif {"date", "hour"}.issubset(matched.columns):
        matched["date"] = matched["date"].astype(str).str.strip()
        hour_num = pd.to_numeric(matched["hour"], errors="coerce")
        valid_rows = matched["date"].ne("") & matched["date"].ne("nan") & hour_num.notna() & hour_num.between(0, 23)
        if not valid_rows.all():
            dropped = int((~valid_rows).sum())
            logger.warning("Dropping %d matched rows with invalid date/hour values.", dropped)
            matched = matched.loc[valid_rows].copy()
            hour_num = hour_num.loc[valid_rows]
        if matched.empty:
            return pd.DataFrame(columns=EMPTY_HOURLY_COLUMNS)
        matched["hour"] = hour_num.astype(int)
    else:
        raise ValueError("Input must contain 'timestamp' or both 'date' and 'hour' columns.")

    group_cols = ["zone_id"]
    for optional_col in ("zone_name", "zone_type"):
        if optional_col in matched.columns:
            group_cols.append(optional_col)
    group_cols.extend(["date", "hour"])

    agg_spec: dict[str, tuple[str, str]] = {"observation_count": ("zone_id", "size")}
    has_device = include_unique_devices and ("device_id" in matched.columns)
    if has_device:
        agg_spec["unique_device_count"] = ("device_id", "nunique")

    hourly = (
        matched.groupby(group_cols, dropna=False)
        .agg(**agg_spec)
        .reset_index()
        .sort_values(["zone_id", "date", "hour"])
        .reset_index(drop=True)
    )
    if not has_device:
        hourly["unique_device_count"] = pd.NA

    return hourly


def filter_hourly_footfall(
    hourly_df: pd.DataFrame,
    zone_types: Iterable[str] | None = None,
    dates: Iterable[object] | None = None,
    date_range: tuple[object, object] | None = None,
    hours: Iterable[int] | None = None,
    hour_range: tuple[int, int] | None = None,
) -> pd.DataFrame:
    """Filter hourly footfall aggregates by zone type, date(s), and hour(s).

    Passing ``None`` for a filter leaves that dimension unfiltered, whereas an
    explicit empty collection (e.g. ``zone_types=[]``) returns an empty table
    with the same schema.
    """
    if hourly_df.empty:
        return hourly_df.copy()

    mask = pd.Series(True, index=hourly_df.index)

    if zone_types is not None:
        normalized_types = {str(zt).strip().lower() for zt in zone_types if str(zt).strip()}
        if not normalized_types or "zone_type" not in hourly_df.columns:
            return hourly_df.iloc[0:0].copy()
        zone_series = hourly_df["zone_type"].fillna("unknown").astype(str).str.strip().str.lower()
        mask &= zone_series.isin(normalized_types)

    if dates is not None:
        normalized_dates = {pd.Timestamp(d).strftime("%Y-%m-%d") for d in dates}
        if not normalized_dates or "date" not in hourly_df.columns:
            return hourly_df.iloc[0:0].copy()
        date_series = hourly_df["date"].astype(str).str.slice(0, 10)
        mask &= date_series.isin(normalized_dates)

    if date_range is not None:
        if "date" not in hourly_df.columns:
            return hourly_df.iloc[0:0].copy()
        start_str = pd.Timestamp(date_range[0]).strftime("%Y-%m-%d")
        end_str = pd.Timestamp(date_range[1]).strftime("%Y-%m-%d")
        if start_str > end_str:
            start_str, end_str = end_str, start_str
        date_series = hourly_df["date"].astype(str).str.slice(0, 10)
        mask &= (date_series >= start_str) & (date_series <= end_str)

    if hours is not None:
        normalized_hours = {int(h) for h in hours}
        if not normalized_hours or "hour" not in hourly_df.columns:
            return hourly_df.iloc[0:0].copy()
        hour_series = pd.to_numeric(hourly_df["hour"], errors="coerce")
        mask &= hour_series.isin(normalized_hours)

    if hour_range is not None:
        if "hour" not in hourly_df.columns:
            return hourly_df.iloc[0:0].copy()
        start_h, end_h = int(hour_range[0]), int(hour_range[1])
        if start_h > end_h:
            start_h, end_h = end_h, start_h
        hour_series = pd.to_numeric(hourly_df["hour"], errors="coerce")
        mask &= (hour_series >= start_h) & (hour_series <= end_h)

    return hourly_df.loc[mask].reset_index(drop=True)

