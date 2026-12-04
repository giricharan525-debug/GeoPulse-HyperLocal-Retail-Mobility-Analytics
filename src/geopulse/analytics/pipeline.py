"""End-to-end Week 2 spatial + footfall analytics pipeline runner."""

from __future__ import annotations

from pathlib import Path

from geopulse.analytics.footfall import aggregate_hourly_footfall
from geopulse.analytics.zone_summary import summarize_by_zone_type, summarize_zones
from geopulse.config import PROCESSED_DATA_DIR, SAMPLE_DATA_DIR
from geopulse.data.load_data import load_mobility_points, load_zones
from geopulse.spatial.spatial_join import assign_points_to_zones
from geopulse.utils.logging_config import get_logger

logger = get_logger(__name__)


def run_spatial_footfall_pipeline(
    sample_dir: Path = SAMPLE_DATA_DIR,
    output_dir: Path = PROCESSED_DATA_DIR,
    save_outputs: bool = True,
) -> dict:
    """Load sample data, run point-in-polygon join, compute hourly & zone summaries."""
    zones = load_zones(sample_dir / "zones.geojson")
    mobility = load_mobility_points(sample_dir / "mobility_points.csv", as_gdf=True)

    join_result = assign_points_to_zones(mobility, zones, predicate="intersects")
    hourly = aggregate_hourly_footfall(join_result.matched_points)
    zone_summary = summarize_zones(hourly, zones_gdf=zones)
    zone_type_summary = summarize_by_zone_type(hourly, zones_gdf=zones)

    if save_outputs:
        output_dir.mkdir(parents=True, exist_ok=True)
        join_result.all_points.drop(columns=["geometry"]).to_csv(
            output_dir / "points_with_zones.csv", index=False
        )
        join_result.unmatched_points.drop(columns=["geometry"]).to_csv(
            output_dir / "unmatched_points.csv", index=False
        )
        hourly.to_csv(output_dir / "zone_footfall_hourly.csv", index=False)
        zone_summary.to_csv(output_dir / "zone_summary.csv", index=False)
        zone_type_summary.to_csv(output_dir / "zone_type_summary.csv", index=False)
        logger.info("Saved processed Week 2 outputs to %s", output_dir)

    return {
        "join_summary": join_result.summary,
        "hourly": hourly,
        "zone_summary": zone_summary,
        "zone_type_summary": zone_type_summary,
    }


def main() -> None:
    res = run_spatial_footfall_pipeline(save_outputs=True)
    print("Join QA Summary:", res["join_summary"])
    print("Hourly rows:", len(res["hourly"]))
    print("\nZone Summary:")
    print(res["zone_summary"].to_string(index=False))
    print("\nZone-Type Summary:")
    print(res["zone_type_summary"].to_string(index=False))


if __name__ == "__main__":
    main()
