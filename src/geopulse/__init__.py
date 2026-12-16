"""GeoPulse — Hyper-Local Retail Mobility Analytics."""

from __future__ import annotations

from typing import Any

__version__ = "0.1.0"

__all__ = ["__version__", "run_geopulse_pipeline"]


def __getattr__(name: str) -> Any:
    """Lazily expose run_geopulse_pipeline without breaking `python -m geopulse.pipeline`."""
    if name == "run_geopulse_pipeline":
        from geopulse.pipeline import run_geopulse_pipeline

        return run_geopulse_pipeline
    raise AttributeError(f"module 'geopulse' has no attribute {name!r}")
