"""Logging configuration for GeoPulse."""

from __future__ import annotations

import logging
import os


def get_logger(name: str = "geopulse") -> logging.Logger:
    """Return a configured logger instance."""
    level_name = os.getenv("GEOPULSE_LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)

    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    logger.setLevel(level)
    return logger

