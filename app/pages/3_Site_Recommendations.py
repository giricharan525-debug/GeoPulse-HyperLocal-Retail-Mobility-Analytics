"""Page 3: Site Recommendations skeleton (scoring & overlap added in Days 22-25)."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from ui_shared import configure_page, get_dataset_status, render_synthetic_banner

configure_page("Site Recommendations", page_icon="🏬")

st.title("Candidate Site Recommendations")
render_synthetic_banner()

status = get_dataset_status()
if not status["candidate_sites"]["available"] or not status["stores"]["available"]:
    st.warning("Candidate site or existing store data is unavailable.")
else:
    st.info(
        f"Loaded {status['candidate_sites']['rows']} candidate sites and "
        f"{status['stores']['rows']} existing stores. Suitability scoring and overlap risk "
        "indicators will be implemented in Days 22–25."
    )
