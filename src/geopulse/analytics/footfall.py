"""Hourly footfall aggregation for zone-assigned mobility observations (Day 11).

Metric definition:
- observation_count: Total GPS observation pings falling inside a zone during a
  given date and hour. This measures observation density, not verified store visits.
- unique_device_count: Count of distinct anonymized device_id values observed in
  that zone/date/hour (present when device_id exists in the input).
"""

from __future__ import annotations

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
        matched["date"] = matched["date"].astype(str)
        matched["hour"] = pd.to_numeric(matched["hour"], errors="coerce").astype(int)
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
