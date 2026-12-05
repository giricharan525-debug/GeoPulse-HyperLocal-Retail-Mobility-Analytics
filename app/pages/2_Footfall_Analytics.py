"""Page 2: Footfall Analytics skeleton (KPIs & charts added in Days 17-19)."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from ui_shared import configure_page, get_dataset_status, render_synthetic_banner

configure_page("Footfall Analytics", page_icon="📈")

st.title("Hourly Footfall Analytics")
render_synthetic_banner()

status = get_dataset_status()
if not status["mobility_points"]["available"]:
    st.warning(f"Mobility dataset is unavailable ({status['mobility_points']['message']}).")
else:
    st.info(
        f"Mobility dataset ready ({status['mobility_points']['rows']:,} GPS observations). "
        "Zone/date/hour filters, KPI cards, hourly charts, and zone comparisons "
        "will be implemented in Days 17–19."
    )
