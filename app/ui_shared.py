"""Shared Streamlit SaaS UI/UX theme, layout components, and cached GeoPulse loaders."""

from __future__ import annotations

import html
import sys
from pathlib import Path
from typing import Any

import geopandas as gpd
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

APP_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = APP_DIR.parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from geopulse.analytics.footfall import (
    aggregate_hourly_footfall,
    filter_hourly_footfall,
)
from geopulse.analytics.zone_summary import (
    build_hourly_traffic_series,
    compute_dashboard_kpis,
    compute_hourly_profile,
    summarize_by_zone_type,
    summarize_daily_footfall,
    summarize_zones,
)
from geopulse.config import CRS_GEOGRAPHIC, CRS_PROJECTED, SAMPLE_DATA_DIR, STUDY_AREAS
from geopulse.data.load_data import (
    load_candidate_sites,
    load_mobility_points,
    load_stores,
    load_zones,
)
from geopulse.recommendation.ranking import (
    FACTOR_LABELS,
    rank_and_explain_candidates,
)
from geopulse.recommendation.scoring import FACTOR_KEYS
from geopulse.spatial.spatial_join import (
    assign_points_to_zones,
    prepare_candidate_overlay_data,
    prepare_store_overlay_data,
)
from geopulse.spatial.zone_detection import (
    CANDIDATE_SITE_COLOR,
    STORE_TYPE_COLORS,
    ZONE_TYPE_COLORS,
    filter_zones_by_type,
    get_store_color,
    inspect_and_fix_geometries,
    prepare_zone_map_data,
)

_GEOPULSE_THEME_CSS = """
<style>
:root {
  --gp-navy: #101828;
  --gp-navy-2: #1A2233;
  --gp-blue: #2563EB;
  --gp-blue-soft: #EFF4FF;
  --gp-teal: #14B8A6;
  --gp-teal-soft: #E6FAF7;
  --gp-bg: #F8FAFC;
  --gp-card: #FFFFFF;
  --gp-text: #1E293B;
  --gp-muted: #64748B;
  --gp-faint: #94A3B8;
  --gp-border: #E2E8F0;
  --gp-green: #16A34A;
  --gp-green-soft: #ECFDF3;
  --gp-amber: #D97706;
  --gp-amber-soft: #FFFBEB;
  --gp-red: #DC2626;
  --gp-red-soft: #FEF2F2;
  --gp-shadow: 0 1px 3px rgba(16, 24, 40, .06), 0 1px 2px rgba(16, 24, 40, .04);
}

[data-testid="stAppViewContainer"] {
  background-color: var(--gp-bg);
  color: var(--gp-text);
  font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}

.block-container {
  padding-top: 3.75rem;
  padding-bottom: 2.5rem;
  max-width: 1380px;
}

/* Dark Navy SaaS Sidebar */
[data-testid="stSidebar"] {
  background-color: var(--gp-navy);
  border-right: 1px solid rgba(255, 255, 255, 0.08);
}

[data-testid="stSidebar"] label,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
  color: #E7EBF3;
}

[data-testid="stSidebar"] [data-baseweb="select"] > div,
[data-testid="stSidebar"] [data-baseweb="input"] > div {
  background-color: #1A2233 !important;
  border-color: rgba(255, 255, 255, 0.18) !important;
  color: #F8FAFC !important;
}

[data-testid="stSidebar"] [data-baseweb="select"] span,
[data-testid="stSidebar"] [data-baseweb="select"] input,
[data-testid="stSidebar"] [data-baseweb="input"] input {
  color: #F8FAFC !important;
}

[data-testid="stSidebar"] [data-baseweb="tag"] {
  background-color: #2563EB !important;
  color: #FFFFFF !important;
}

[data-testid="stSidebar"] [data-baseweb="tag"] span {
  color: #FFFFFF !important;
}

[data-testid="stSidebar"] .stButton > button {
  background-color: rgba(255, 255, 255, 0.08) !important;
  border: 1px solid rgba(255, 255, 255, 0.18) !important;
  color: #F8FAFC !important;
  border-radius: 8px !important;
  font-weight: 600 !important;
}

[data-testid="stSidebar"] .stButton > button:hover {
  background-color: rgba(37, 99, 235, 0.35) !important;
  border-color: #2563EB !important;
}

[data-testid="stSidebar"] code {
  background: rgba(255, 255, 255, 0.1);
  color: #93C5FD;
  padding: 1px 5px;
  border-radius: 4px;
}

[data-testid="stSidebarNav"] {
  padding-top: 0.25rem;
  padding-bottom: 0.5rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  margin-bottom: 0.75rem;
}

[data-testid="stSidebarNavLink"] {
  border-radius: 8px;
  margin: 2px 8px;
  padding: 6px 10px;
  transition: background 0.15s ease, color 0.15s ease;
}

[data-testid="stSidebarNavLink"]:hover {
  background: rgba(255, 255, 255, 0.07);
}

[data-testid="stSidebarNavLink"][aria-current="page"] {
  background: rgba(37, 99, 235, 0.24);
  border-left: 3px solid #2563EB;
}

[data-testid="stSidebarNavLink"] span {
  font-size: 13.5px;
  font-weight: 500;
  color: #E7EBF3 !important;
}

/* Brand Header inside Sidebar */
.gp-sb-brand {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 6px 4px 12px 4px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  margin-bottom: 12px;
}
.gp-sb-logo {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  flex: 0 0 36px;
  background: linear-gradient(135deg, #2563EB 0%, #14B8A6 100%);
  display: grid;
  place-items: center;
  box-shadow: 0 2px 8px rgba(37, 99, 235, 0.35);
}
.gp-sb-name {
  font-size: 16px;
  font-weight: 700;
  letter-spacing: -0.01em;
  color: #FFFFFF !important;
  line-height: 1.15;
}
.gp-sb-tag {
  font-size: 11px;
  color: #94A3B8 !important;
  margin-top: 2px;
}
.gp-sb-box {
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.09);
  border-radius: 10px;
  padding: 11px 12px;
  margin-top: 10px;
  font-size: 12px;
  line-height: 1.45;
  color: #CBD5E1 !important;
}
.gp-sb-box strong {
  color: #FFFFFF !important;
}
.gp-sb-label {
  font-size: 10px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: #64748B !important;
  margin-bottom: 4px;
}

/* Headings & Page Header */
[data-testid="stHeading"] h1 {
  font-size: 1.55rem !important;
  font-weight: 700 !important;
  letter-spacing: -0.02em !important;
  color: var(--gp-text) !important;
  margin-bottom: 0.15rem !important;
  padding-top: 0 !important;
}

.gp-ph-sub {
  font-size: 13.5px;
  color: var(--gp-muted);
  margin-bottom: 0.75rem;
  line-height: 1.5;
}

.gp-ph-badge {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  font-size: 11.5px;
  font-weight: 600;
  color: var(--gp-text);
  background: var(--gp-card);
  border: 1px solid var(--gp-border);
  padding: 6px 12px;
  border-radius: 999px;
  box-shadow: 0 1px 2px rgba(16, 24, 40, .05);
  white-space: nowrap;
}
.gp-ph-badge .gp-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--gp-teal);
  display: inline-block;
}

/* KPI Cards */
.gp-kpi {
  background: var(--gp-card);
  border: 1px solid var(--gp-border);
  border-radius: 14px;
  padding: 15px 17px 14px;
  box-shadow: var(--gp-shadow);
  height: 100%;
}
.gp-kpi-label {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 12px;
  font-weight: 600;
  color: var(--gp-muted);
}
.gp-kpi-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  display: inline-block;
  flex-shrink: 0;
}
.gp-kpi-val {
  font-size: 25px;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--gp-text);
  margin-top: 7px;
  line-height: 1.15;
  font-variant-numeric: tabular-nums;
}
.gp-kpi-foot {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 8px;
  font-size: 11.5px;
  color: var(--gp-muted);
}

/* Pills */
.gp-pill {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 999px;
  letter-spacing: 0.01em;
  white-space: nowrap;
  flex-shrink: 0;
}
.gp-pill-blue { background: var(--gp-blue-soft); color: var(--gp-blue); }
.gp-pill-teal { background: var(--gp-teal-soft); color: #0F766E; }
.gp-pill-green { background: var(--gp-green-soft); color: var(--gp-green); }
.gp-pill-amber { background: var(--gp-amber-soft); color: var(--gp-amber); }
.gp-pill-red { background: var(--gp-red-soft); color: var(--gp-red); }
.gp-pill-gray { background: #F1F5F9; color: var(--gp-muted); }

/* Section Cards & Insight Feed */
.gp-card {
  background: var(--gp-card);
  border: 1px solid var(--gp-border);
  border-radius: 14px;
  box-shadow: var(--gp-shadow);
  padding: 16px 18px;
  margin-bottom: 12px;
}
.gp-card-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 10px;
}
.gp-card-title {
  font-size: 14.5px;
  font-weight: 700;
  letter-spacing: -0.01em;
  color: var(--gp-text);
}
.gp-card-sub {
  font-size: 12px;
  color: var(--gp-muted);
  margin-top: 2px;
}

.gp-ins-item {
  display: flex;
  gap: 11px;
  padding: 10px 2px;
  border-bottom: 1px solid var(--gp-border);
}
.gp-ins-item:last-child {
  border-bottom: none;
  padding-bottom: 2px;
}
.gp-ins-ic {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  display: grid;
  place-items: center;
  flex: 0 0 28px;
  font-size: 13px;
  font-weight: 700;
}
.gp-ins-text {
  font-size: 12.8px;
  color: var(--gp-text);
  line-height: 1.45;
}
.gp-ins-meta {
  font-size: 11px;
  color: var(--gp-faint);
  margin-top: 2px;
}

/* Styled Dataframes & Alerts */
[data-testid="stDataFrame"] {
  border: 1px solid var(--gp-border);
  border-radius: 12px;
  overflow: hidden;
  background: var(--gp-card);
}

[data-testid="stAlert"] {
  border-radius: 10px;
  border: 1px solid var(--gp-border);
}
</style>
"""

_BRAND_SVG = """
<svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
  <path d="M12 21c-4.2-4.6-6.3-7.9-6.3-10.6C5.7 6.8 8.5 4 12 4s6.3 2.8 6.3 6.4C18.3 13.1 16.2 16.4 12 21Z" stroke="#FFFFFF" stroke-width="1.9"/>
  <path d="M7.8 11.8h2.1l1.1-2.5 1.6 4.2 1.1-1.7h2.5" stroke="#FFFFFF" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""


def _clean_html_block(markup: str) -> str:
    """Strip leading indentation so Markdown never treats nested HTML as a code block."""
    return "\n".join(line.lstrip() for line in markup.splitlines() if line.strip())


def render_html_block(markup: str) -> None:
    """Safely render multi-line HTML via st.markdown without 4-space code-block wrapping."""
    st.markdown(_clean_html_block(markup), unsafe_allow_html=True)


def inject_geopulse_theme() -> None:
    """Inject the GeoPulse SaaS CSS design tokens into the active Streamlit page."""
    st.markdown(_GEOPULSE_THEME_CSS, unsafe_allow_html=True)


def configure_page(page_title: str, page_icon: str = "📍") -> None:
    """Configure Streamlit page metadata, inject SaaS theme, and render dark sidebar."""
    st.set_page_config(
        page_title=f"{page_title} | GeoPulse",
        page_icon=page_icon,
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_geopulse_theme()

    with st.sidebar:
        render_html_block(
            f"""
            <div class="gp-sb-brand">
              <div class="gp-sb-logo">{_BRAND_SVG}</div>
              <div>
                <div class="gp-sb-name">GeoPulse</div>
                <div class="gp-sb-tag">Retail Mobility Analytics</div>
              </div>
            </div>
            <div class="gp-sb-box">
              <div class="gp-sb-label">Dataset Scope</div>
              <strong>Delhi Pilot · Synthetic v1</strong><br/>
              Connaught Place, Karol Bagh &amp; Lajpat Nagar. Simulated GPS pings—not measured visits or sales.
            </div>
            <div class="gp-sb-box">
              <div class="gp-sb-label">Spatial Reference</div>
              <strong>Map:</strong> <code>{html.escape(CRS_GEOGRAPHIC)}</code><br/>
              <strong>Metrics:</strong> <code>{html.escape(CRS_PROJECTED)}</code><br/>
              <strong>Study Hubs:</strong> {len(STUDY_AREAS)}
            </div>
            """
        )


def render_page_header(
    title: str,
    subtitle: str,
    badge_text: str = "Delhi Pilot · Simulated Demo",
) -> None:
    """Render standardized SaaS page title, subtitle, and status pill."""
    title_col, badge_col = st.columns([3.5, 1.3], vertical_alignment="center")
    with title_col:
        st.title(title)
        st.markdown(
            f'<div class="gp-ph-sub">{html.escape(subtitle)}</div>',
            unsafe_allow_html=True,
        )
    with badge_col:
        st.markdown(
            f'<div style="display:flex;justify-content:flex-end;">'
            f'<span class="gp-ph-badge"><span class="gp-dot"></span>{html.escape(badge_text)}</span>'
            f"</div>",
            unsafe_allow_html=True,
        )


def render_kpi_cards(cards: list[dict[str, str]]) -> None:
    """Render a uniform row of styled SaaS KPI cards."""
    if not cards:
        return
    cols = st.columns(len(cards), gap="medium")
    for col, card in zip(cols, cards):
        label = html.escape(str(card.get("label", "")))
        value = html.escape(str(card.get("value", "")))
        pill_text = html.escape(str(card.get("pill_text", "")))
        pill_tone = html.escape(str(card.get("pill_tone", "blue")))
        caption = html.escape(str(card.get("caption", "")))
        dot_color = html.escape(str(card.get("dot_color", "#2563EB")))

        pill_html = (
            f'<span class="gp-pill gp-pill-{pill_tone}">{pill_text}</span>'
            if pill_text
            else ""
        )
        caption_html = f"<span>{caption}</span>" if caption else ""
        raw_val = str(card.get("value", ""))
        val_style = (
            "font-size:18px;line-height:1.25;padding-top:3px;"
            if len(raw_val) > 16
            else ""
        )

        with col:
            render_html_block(
                f"""
                <div class="gp-kpi">
                  <div class="gp-kpi-label">
                    <span class="gp-kpi-dot" style="background:{dot_color};"></span>
                    <span>{label}</span>
                  </div>
                  <div class="gp-kpi-val" style="{val_style}">{value}</div>
                  <div class="gp-kpi-foot">{pill_html}{caption_html}</div>
                </div>
                """
            )


def render_card_header(
    title: str,
    subtitle: str = "",
    pill_text: str = "",
    pill_tone: str = "gray",
) -> None:
    """Render a clean SaaS section card heading."""
    t_esc = html.escape(title)
    s_html = f'<div class="gp-card-sub">{html.escape(subtitle)}</div>' if subtitle else ""
    p_html = (
        f'<span class="gp-pill gp-pill-{html.escape(pill_tone)}">{html.escape(pill_text)}</span>'
        if pill_text
        else ""
    )
    render_html_block(
        f"""
        <div class="gp-card-header">
          <div>
            <div class="gp-card-title">{t_esc}</div>
            {s_html}
          </div>
          {p_html}
        </div>
        """
    )


def render_insight_list(items: list[dict[str, str]]) -> None:
    """Render an icon-badged list of computed insights or workspace updates."""
    rows_html: list[str] = []
    for item in items:
        badge = html.escape(str(item.get("badge", "•")))
        bg = html.escape(str(item.get("bg", "#EFF4FF")))
        fg = html.escape(str(item.get("fg", "#2563EB")))
        body = html.escape(str(item.get("text", "")))
        meta = html.escape(str(item.get("meta", "")))
        meta_html = f'<div class="gp-ins-meta">{meta}</div>' if meta else ""
        rows_html.append(
            _clean_html_block(
                f"""
                <div class="gp-ins-item">
                  <div class="gp-ins-ic" style="background:{bg};color:{fg};">{badge}</div>
                  <div>
                    <div class="gp-ins-text">{body}</div>
                    {meta_html}
                  </div>
                </div>
                """
            )
        )
    render_html_block(f'<div class="gp-card">{"".join(rows_html)}</div>')


def render_synthetic_banner() -> None:
    """Display an explicit synthetic-data banner at the top of a page."""
    st.warning(
        "Simulated Delhi retail & mobility demo data (`data/sample/`). "
        "Do not interpret observation counts as verified store visits or sales."
    )


@st.cache_data(show_spinner=False)
def get_dataset_status(data_dir: Path = SAMPLE_DATA_DIR) -> dict[str, dict[str, int | str | bool]]:
    """Safely inspect sample dataset availability and row counts without crashing."""
    loaders = {
        "zones": ("zones.geojson", lambda p: load_zones(p)),
        "mobility_points": ("mobility_points.csv", lambda p: load_mobility_points(p, as_gdf=False)),
        "stores": ("stores.csv", lambda p: load_stores(p, as_gdf=False)),
        "candidate_sites": ("candidate_sites.csv", lambda p: load_candidate_sites(p, as_gdf=False)),
    }
    status: dict[str, dict[str, int | str | bool]] = {}
    for key, (filename, loader) in loaders.items():
        file_path = data_dir / filename
        if not file_path.exists():
            status[key] = {"available": False, "rows": 0, "message": f"Missing {filename}"}
            continue
        try:
            df = loader(file_path)
            if df.empty:
                status[key] = {"available": False, "rows": 0, "message": f"{filename} is empty"}
            else:
                status[key] = {"available": True, "rows": int(len(df)), "message": "Ready"}
        except Exception as exc:  # pragma: no cover - defensive UI fallback
            status[key] = {"available": False, "rows": 0, "message": f"Error: {exc}"}
    return status


@st.cache_data(show_spinner=False)
def load_zone_map_geodata(data_dir: Path = SAMPLE_DATA_DIR) -> tuple[gpd.GeoDataFrame, dict[str, str | bool]]:
    """Safely load EPSG:4326 zones enriched with area and footfall summary metrics."""
    zones_path = data_dir / "zones.geojson"
    if not zones_path.exists():
        return gpd.GeoDataFrame(), {"ok": False, "message": "Missing zones.geojson in data directory."}

    try:
        zones_gdf = load_zones(zones_path, crs=CRS_GEOGRAPHIC)
    except Exception as exc:
        return gpd.GeoDataFrame(), {"ok": False, "message": f"Failed to load zones.geojson: {exc}"}

    if zones_gdf.empty:
        return gpd.GeoDataFrame(), {"ok": False, "message": "zones.geojson contains no zone polygons."}

    zone_summary_df = None
    mobility_note = ""
    mobility_path = data_dir / "mobility_points.csv"
    if mobility_path.exists():
        try:
            mobility_gdf = load_mobility_points(mobility_path, as_gdf=True, crs=CRS_GEOGRAPHIC)
            if not mobility_gdf.empty:
                join_res = assign_points_to_zones(mobility_gdf, zones_gdf, predicate="intersects")
                hourly_df = aggregate_hourly_footfall(join_res.matched_points)
                zone_summary_df = summarize_zones(hourly_df, zones_gdf=zones_gdf)
            else:
                mobility_note = "mobility_points.csv is empty; showing zone geometry and zero traffic."
        except Exception as exc:
            mobility_note = f"Could not load mobility_points.csv ({exc}); showing zone polygons only."
    else:
        mobility_note = "mobility_points.csv not found; showing zone geometry and zero traffic."

    prepared = prepare_zone_map_data(zones_gdf, zone_summary_df=zone_summary_df)
    if prepared.empty:
        return gpd.GeoDataFrame(), {"ok": False, "message": "No valid zone geometries remain after validation."}

    return prepared, {"ok": True, "message": mobility_note}


def _safe_load_overlay_layer(
    file_path: Path,
    loader_fn: Any,
    preparer_fn: Any,
    zones_gdf: gpd.GeoDataFrame,
    label: str,
) -> tuple[gpd.GeoDataFrame, str]:
    """Safely load and clean a store or candidate overlay layer without raising UI exceptions."""
    if not file_path.exists():
        return preparer_fn(gpd.GeoDataFrame(), zones_gdf=zones_gdf), f"{label} file ({file_path.name}) not found."
    try:
        raw_gdf = loader_fn(file_path, as_gdf=True, crs=CRS_GEOGRAPHIC)
    except Exception as exc:
        return preparer_fn(gpd.GeoDataFrame(), zones_gdf=zones_gdf), f"Could not load {file_path.name}: {exc}"

    if raw_gdf.empty:
        return preparer_fn(raw_gdf, zones_gdf=zones_gdf), f"{file_path.name} is empty or contains no valid coordinates."

    prepared = preparer_fn(raw_gdf, zones_gdf=zones_gdf)
    if prepared.empty:
        return prepared, f"{file_path.name} has no valid point geometries."
    return prepared, ""


@st.cache_data(show_spinner=False)
def load_base_geospatial_bundle(data_dir: Path = SAMPLE_DATA_DIR) -> dict[str, Any]:
    """Load and cache cleaned EPSG:4326 zones and hourly footfall aggregates."""
    status = get_dataset_status(data_dir)
    if not status["zones"]["available"]:
        return {"ok": False, "message": str(status["zones"]["message"]), "status": status}

    try:
        zones_gdf = load_zones(data_dir / "zones.geojson", crs=CRS_GEOGRAPHIC)
    except Exception as exc:
        return {"ok": False, "message": f"Failed to load zones.geojson: {exc}", "status": status}

    if zones_gdf.empty:
        return {"ok": False, "message": "zones.geojson contains no zone polygons.", "status": status}

    clean_zones, _ = inspect_and_fix_geometries(zones_gdf, repair=True)
    clean_zones = clean_zones.loc[~(clean_zones.geometry.isna() | clean_zones.geometry.is_empty)].copy()
    if clean_zones.empty:
        return {"ok": False, "message": "No valid zone geometries remain after validation.", "status": status}

    clean_zones["zone_type"] = (
        clean_zones["zone_type"]
        .fillna("unknown")
        .astype(str)
        .str.strip()
        .replace("", "unknown")
        .str.lower()
    )

    present_types = set(clean_zones["zone_type"].unique().tolist())
    available_zone_types = [zt for zt in ZONE_TYPE_COLORS if zt in present_types] + sorted(
        zt for zt in present_types if zt not in ZONE_TYPE_COLORS
    )

    stores_count = int(status["stores"]["rows"]) if status["stores"]["available"] else 0
    candidate_count = int(status["candidate_sites"]["rows"]) if status["candidate_sites"]["available"] else 0

    hourly_df = pd.DataFrame()
    matched_points_meta = pd.DataFrame(columns=["zone_id", "zone_type", "date", "hour", "device_id"])
    join_summary: dict[str, int] = {"total_points": 0, "matched_points": 0, "unmatched_points": 0}
    has_mobility = False
    mobility_note = ""

    mobility_path = data_dir / "mobility_points.csv"
    if not mobility_path.exists():
        mobility_note = "mobility_points.csv not found; showing zone geometry and zero traffic."
    else:
        try:
            mobility_gdf = load_mobility_points(mobility_path, as_gdf=True, crs=CRS_GEOGRAPHIC)
            if mobility_gdf.empty:
                mobility_note = "mobility_points.csv is empty; showing zone geometry and zero traffic."
            else:
                join_res = assign_points_to_zones(mobility_gdf, clean_zones, predicate="intersects")
                hourly_df = aggregate_hourly_footfall(join_res.matched_points)
                matched = join_res.matched_points
                if not matched.empty:
                    meta = pd.DataFrame(index=matched.index)
                    meta["zone_id"] = (
                        matched["zone_id"].astype(str)
                        if "zone_id" in matched.columns
                        else ""
                    )
                    meta["zone_type"] = (
                        matched["zone_type"].fillna("unknown").astype(str).str.strip().str.lower()
                        if "zone_type" in matched.columns
                        else "unknown"
                    )
                    if "timestamp" in matched.columns:
                        ts = pd.to_datetime(matched["timestamp"], errors="coerce")
                        meta["date"] = ts.dt.strftime("%Y-%m-%d")
                        meta["hour"] = ts.dt.hour
                    elif {"date", "hour"}.issubset(matched.columns):
                        meta["date"] = matched["date"].astype(str)
                        meta["hour"] = pd.to_numeric(matched["hour"], errors="coerce")
                    else:
                        meta["date"] = ""
                        meta["hour"] = pd.NA
                    meta["device_id"] = (
                        matched["device_id"] if "device_id" in matched.columns else pd.NA
                    )
                    matched_points_meta = (
                        meta.loc[meta["date"].notna() & meta["hour"].notna()]
                        .drop_duplicates()
                        .reset_index(drop=True)
                    )
                join_summary = {
                    "total_points": int(join_res.summary.get("total_points", len(mobility_gdf))),
                    "matched_points": int(join_res.summary.get("matched_points", len(join_res.matched_points))),
                    "unmatched_points": int(
                        join_res.summary.get("unmatched_points", len(join_res.unmatched_points))
                    ),
                }
                has_mobility = not hourly_df.empty
        except Exception as exc:
            mobility_note = f"Could not load mobility_points.csv ({exc}); showing zone polygons only."

    available_dates = (
        sorted(hourly_df["date"].astype(str).unique().tolist()) if not hourly_df.empty else []
    )

    stores_overlay_gdf, stores_note = _safe_load_overlay_layer(
        data_dir / "stores.csv",
        load_stores,
        prepare_store_overlay_data,
        clean_zones,
        "Existing stores",
    )
    candidates_overlay_gdf, candidates_note = _safe_load_overlay_layer(
        data_dir / "candidate_sites.csv",
        load_candidate_sites,
        prepare_candidate_overlay_data,
        clean_zones,
        "Candidate sites",
    )
    overlay_notes = [note for note in (stores_note, candidates_note) if note]

    return {
        "ok": True,
        "message": mobility_note,
        "status": status,
        "zones_gdf": clean_zones,
        "hourly_df": hourly_df,
        "matched_points_meta": matched_points_meta,
        "join_summary": join_summary,
        "has_mobility": has_mobility,
        "store_count": int(len(stores_overlay_gdf)) if not stores_overlay_gdf.empty else stores_count,
        "candidate_count": int(len(candidates_overlay_gdf)) if not candidates_overlay_gdf.empty else candidate_count,
        "stores_overlay_gdf": stores_overlay_gdf,
        "candidates_overlay_gdf": candidates_overlay_gdf,
        "overlay_notes": overlay_notes,
        "available_zone_types": available_zone_types,
        "available_dates": available_dates,
    }


def apply_geopulse_filters(
    bundle: dict[str, Any],
    zone_types: list[str] | None = None,
    dates: list[str] | None = None,
    date_range: tuple[str, str] | None = None,
    hours: list[int] | None = None,
    hour_range: tuple[int, int] | None = None,
) -> dict[str, Any]:
    """Apply zone type, date, and hour filters to a cached GeoPulse dataset bundle."""
    if not bundle.get("ok"):
        return bundle

    zones_gdf: gpd.GeoDataFrame = bundle["zones_gdf"]
    hourly_df: pd.DataFrame = bundle["hourly_df"]

    if zone_types is None:
        filtered_zones_gdf = zones_gdf.copy()
    elif len(zone_types) == 0:
        filtered_zones_gdf = zones_gdf.iloc[0:0].copy()
    else:
        filtered_zones_gdf = filter_zones_by_type(zones_gdf, zone_types)

    filtered_hourly_df = filter_hourly_footfall(
        hourly_df,
        zone_types=zone_types,
        dates=dates,
        date_range=date_range,
        hours=hours,
        hour_range=hour_range,
    )

    zone_summary_df = summarize_zones(filtered_hourly_df, zones_gdf=filtered_zones_gdf)
    zone_map_gdf = prepare_zone_map_data(filtered_zones_gdf, zone_summary_df=zone_summary_df)
    daily_zone_df = summarize_daily_footfall(filtered_hourly_df)
    hourly_profile_df = compute_hourly_profile(filtered_hourly_df)
    hourly_series_df = build_hourly_traffic_series(
        filtered_hourly_df, hours=hours, hour_range=hour_range
    )
    zone_type_df = summarize_by_zone_type(filtered_hourly_df, zones_gdf=filtered_zones_gdf)

    matched_meta: pd.DataFrame | None = bundle.get("matched_points_meta")
    filtered_meta = (
        filter_hourly_footfall(
            matched_meta,
            zone_types=zone_types,
            dates=dates,
            date_range=date_range,
            hours=hours,
            hour_range=hour_range,
        )
        if matched_meta is not None
        else None
    )

    if not daily_zone_df.empty:
        daily_df = (
            daily_zone_df.groupby("date", as_index=False)["daily_observations"]
            .sum()
            .sort_values("date")
            .reset_index(drop=True)
        )
    else:
        daily_df = pd.DataFrame(columns=["date", "daily_observations"])

    if not hourly_profile_df.empty:
        hourly_agg_df = (
            hourly_profile_df.groupby("hour", as_index=False)["total_observations"]
            .sum()
            .sort_values("hour")
            .reset_index(drop=True)
        )
    else:
        hourly_agg_df = pd.DataFrame(columns=["hour", "total_observations"])

    join_summary = bundle["join_summary"]
    total_pings = int(join_summary["total_points"])
    unmatched_pings = int(join_summary["unmatched_points"])

    kpis = compute_dashboard_kpis(
        filtered_hourly_df,
        zones_gdf=filtered_zones_gdf,
        zone_summary_df=zone_summary_df,
        matched_points_df=filtered_meta,
        unmatched_points=unmatched_pings,
    )

    matched_pings = kpis["total_observations"]
    zone_count = kpis["zones_in_scope"]
    active_zone_count = kpis["zones_with_traffic"]
    avg_daily_pings = int(round(daily_df["daily_observations"].mean())) if not daily_df.empty else 0
    peak_hour_label = kpis["peak_hour_label"]
    peak_hour_pings = kpis["peak_hour_observations"]
    top_zone_name = kpis["busiest_zone_name"] if matched_pings > 0 else "N/A"
    top_zone_type = kpis["busiest_zone_type"] or "unknown"
    top_zone_pings = kpis["busiest_zone_observations"]

    if not daily_df.empty:
        min_date = pd.to_datetime(daily_df["date"]).min().strftime("%b %d")
        max_date = pd.to_datetime(daily_df["date"]).max().strftime("%b %d, %Y")
        date_window_label = f"{min_date} – {max_date} ({len(daily_df)} days)"
    else:
        date_window_label = "No traffic dates"

    total_matched_unfiltered = int(join_summary["matched_points"])
    share_of_total = (
        (matched_pings / total_matched_unfiltered * 100.0) if total_matched_unfiltered else 0.0
    )
    top_share = (top_zone_pings / matched_pings * 100.0) if matched_pings else 0.0
    zero_zones = zone_count - active_zone_count

    insights: list[dict[str, str]] = []
    if zone_count == 0:
        insights.append(
            {
                "badge": "0Z",
                "bg": "#FFFBEB",
                "fg": "#D97706",
                "text": "No zone polygons match the active Zone Type filter. Select one or more zone types or reset filters.",
                "meta": "Zone filter",
            }
        )
    elif matched_pings == 0:
        insights.append(
            {
                "badge": "0T",
                "bg": "#E6FAF7",
                "fg": "#0F766E",
                "text": (
                    f"{zone_count} matching zone(s) recorded 0 synthetic GPS pings in the selected "
                    f"date/hour slice and remain preserved with zero traffic."
                ),
                "meta": "Zero-traffic preservation",
            }
        )
    else:
        insights = [
            {
                "badge": "Z1",
                "bg": "#EFF4FF",
                "fg": "#2563EB",
                "text": (
                    f"{top_zone_name} ({top_zone_type}) leads the filtered slice with {top_zone_pings:,} "
                    f"synthetic pings ({top_share:.1f}% of selected traffic)."
                ),
                "meta": "Spatial join · Zone summary",
            },
            {
                "badge": "HR",
                "bg": "#FFFBEB",
                "fg": "#D97706",
                "text": (
                    f"Filtered hourly demand peaks at {peak_hour_label} with {peak_hour_pings:,} "
                    f"observations across {date_window_label}."
                ),
                "meta": "Hourly footfall aggregation",
            },
            {
                "badge": "0T",
                "bg": "#E6FAF7",
                "fg": "#0F766E",
                "text": (
                    f"{active_zone_count} of {zone_count} selected polygons recorded traffic while "
                    f"{zero_zones} zero-traffic zones remain preserved."
                ),
                "meta": "summarize_zones() coverage check",
            },
            {
                "badge": "OK",
                "bg": "#ECFDF3",
                "fg": "#16A34A",
                "text": (
                    f"Filtered selection represents {share_of_total:.1f}% of all matched pings "
                    f"({matched_pings:,}/{total_matched_unfiltered:,}); {unmatched_pings:,} raw unmatched pings excluded from zones."
                ),
                "meta": f"CRS {CRS_GEOGRAPHIC} -> {CRS_PROJECTED}",
            },
        ]

    filter_sig = (
        f"{sorted(zone_types) if zone_types is not None else 'all'}|"
        f"{dates}|{date_range}|{hours}|{hour_range}"
    )

    return {
        "ok": True,
        "has_mobility": bundle["has_mobility"],
        "has_filtered_traffic": matched_pings > 0,
        "message": bundle["message"],
        "status": bundle["status"],
        "total_pings": total_pings,
        "matched_pings": matched_pings,
        "unmatched_pings": unmatched_pings,
        "zone_count": zone_count,
        "active_zone_count": active_zone_count,
        "store_count": bundle["store_count"],
        "candidate_count": bundle["candidate_count"],
        "avg_daily_pings": avg_daily_pings,
        "peak_hour_label": peak_hour_label,
        "peak_hour_pings": peak_hour_pings,
        "top_zone_name": top_zone_name,
        "top_zone_type": top_zone_type,
        "top_zone_pings": top_zone_pings,
        "date_window_label": date_window_label,
        "daily_df": daily_df,
        "hourly_agg_df": hourly_agg_df,
        "hourly_series_df": hourly_series_df,
        "hourly_profile_df": hourly_profile_df,
        "zone_summary_df": zone_summary_df,
        "zone_type_df": zone_type_df,
        "zone_map_gdf": zone_map_gdf,
        "filtered_zones_gdf": filtered_zones_gdf,
        "filtered_hourly_df": filtered_hourly_df,
        "filtered_points_meta": filtered_meta,
        "kpis": kpis,
        "insights": insights,
        "filter_signature": filter_sig,
    }


def _default_filter_state(bundle: dict[str, Any]) -> dict[str, Any]:
    """Return canonical default filter state covering all zone types, dates, and hours."""
    all_types = list(bundle.get("available_zone_types", []))
    all_dates = list(bundle.get("available_dates", []))
    first_date = all_dates[0] if all_dates else ""
    last_date = all_dates[-1] if all_dates else ""
    return {
        "zone_types": all_types,
        "date_mode": "All Dates",
        "single_date": first_date,
        "date_range": (first_date, last_date),
        "hour_mode": "All Hours (00:00–23:00)",
        "single_hour": 12,
        "hour_range": (0, 23),
    }


def render_sidebar_filters(bundle: dict[str, Any], page_key: str) -> dict[str, Any]:
    """Render synced Day 17 sidebar filters (zone type, date, hour) and return filter args."""
    all_types = list(bundle.get("available_zone_types", []))
    all_dates = list(bundle.get("available_dates", []))
    defaults = _default_filter_state(bundle)

    if "gp_filters" not in st.session_state:
        st.session_state["gp_filters"] = defaults.copy()
    state = st.session_state["gp_filters"]

    # Normalize stored values against current dataset options.
    state["zone_types"] = [zt for zt in state.get("zone_types", all_types) if zt in all_types]
    if all_dates:
        if state.get("single_date") not in all_dates:
            state["single_date"] = all_dates[0]
        dr = state.get("date_range", (all_dates[0], all_dates[-1]))
        if not isinstance(dr, (tuple, list)) or len(dr) != 2 or dr[0] not in all_dates or dr[1] not in all_dates:
            state["date_range"] = (all_dates[0], all_dates[-1])

    with st.sidebar:
        st.markdown(
            '<div class="gp-sb-box"><div class="gp-sb-label">Day 17 · Filters</div>'
            "Filter zone polygons, daily trends, and hourly demand charts below.</div>",
            unsafe_allow_html=True,
        )

        selected_types = st.multiselect(
            "Zone Type",
            options=all_types,
            default=state["zone_types"],
            format_func=lambda zt: zt.title(),
            key=f"gp_w_{page_key}_zone_types",
            help="Select one or more zoning classes. Clear all or click Reset to adjust.",
        )
        state["zone_types"] = list(selected_types)

        date_modes = ["All Dates", "Single Date", "Date Range"]
        if not all_dates:
            st.caption("Date Filter: No mobility dates available")
            state["date_mode"] = "All Dates"
        else:
            current_date_mode = state.get("date_mode", "All Dates")
            date_mode_idx = date_modes.index(current_date_mode) if current_date_mode in date_modes else 0
            date_mode = st.selectbox(
                "Date Filter",
                options=date_modes,
                index=date_mode_idx,
                key=f"gp_w_{page_key}_date_mode",
            )
            state["date_mode"] = date_mode
            if date_mode == "Single Date":
                s_idx = all_dates.index(state["single_date"]) if state["single_date"] in all_dates else 0
                state["single_date"] = st.selectbox(
                    "Select Date",
                    options=all_dates,
                    index=s_idx,
                    key=f"gp_w_{page_key}_single_date",
                )
            elif date_mode == "Date Range":
                if len(all_dates) >= 2:
                    state["date_range"] = st.select_slider(
                        "Select Date Range",
                        options=all_dates,
                        value=tuple(state["date_range"]),
                        key=f"gp_w_{page_key}_date_range",
                    )
                else:
                    st.caption(f"Only 1 date available: {all_dates[0]}")
                    state["date_range"] = (all_dates[0], all_dates[0])

        hour_modes = ["All Hours (00:00–23:00)", "Hour Range", "Single Hour"]
        current_hour_mode = state.get("hour_mode", "All Hours (00:00–23:00)")
        hour_mode_idx = hour_modes.index(current_hour_mode) if current_hour_mode in hour_modes else 0
        hour_mode = st.selectbox(
            "Hour Filter",
            options=hour_modes,
            index=hour_mode_idx,
            key=f"gp_w_{page_key}_hour_mode",
        )
        state["hour_mode"] = hour_mode

        if hour_mode == "Hour Range":
            hr_val = state.get("hour_range", (0, 23))
            state["hour_range"] = st.slider(
                "Select Hour Range",
                min_value=0,
                max_value=23,
                value=(int(hr_val[0]), int(hr_val[1])),
                format="%02d:00",
                key=f"gp_w_{page_key}_hour_range",
            )
        elif hour_mode == "Single Hour":
            sh_val = int(state.get("single_hour", 12))
            state["single_hour"] = st.selectbox(
                "Select Hour",
                options=list(range(24)),
                index=sh_val if 0 <= sh_val <= 23 else 12,
                format_func=lambda h: f"{h:02d}:00",
                key=f"gp_w_{page_key}_single_hour",
            )

        if st.button("Reset to All Data", key=f"gp_w_{page_key}_reset", width="stretch"):
            st.session_state["gp_filters"] = _default_filter_state(bundle)
            for k in [key for key in st.session_state if key.startswith("gp_w_")]:
                del st.session_state[k]
            st.rerun()

    # Build clean filter arguments + human-readable active labels
    if set(state["zone_types"]) == set(all_types) and len(all_types) > 0:
        zone_arg: list[str] | None = None
        zone_label = f"All ({len(all_types)} classes)"
    elif len(state["zone_types"]) == 0:
        zone_arg = []
        zone_label = "None selected"
    else:
        zone_arg = list(state["zone_types"])
        zone_label = ", ".join(zt.title() for zt in zone_arg)

    dates_arg: list[str] | None = None
    date_range_arg: tuple[str, str] | None = None
    if not all_dates or state["date_mode"] == "All Dates":
        date_label = "All Dates"
    elif state["date_mode"] == "Single Date":
        dates_arg = [state["single_date"]]
        date_label = state["single_date"]
    else:
        d_start, d_end = state["date_range"]
        if d_start == all_dates[0] and d_end == all_dates[-1]:
            date_label = "All Dates"
        else:
            date_range_arg = (d_start, d_end)
            date_label = f"{d_start} → {d_end}"

    hours_arg: list[int] | None = None
    hour_range_arg: tuple[int, int] | None = None
    if state["hour_mode"] == "All Hours (00:00–23:00)":
        hour_label = "All Hours (00:00–23:00)"
    elif state["hour_mode"] == "Single Hour":
        sh = int(state["single_hour"])
        hours_arg = [sh]
        hour_label = f"{sh:02d}:00"
    else:
        h_start, h_end = state["hour_range"]
        if h_start == 0 and h_end == 23:
            hour_label = "All Hours (00:00–23:00)"
        else:
            hour_range_arg = (int(h_start), int(h_end))
            hour_label = f"{int(h_start):02d}:00 – {int(h_end):02d}:00"

    return {
        "zone_types": zone_arg,
        "dates": dates_arg,
        "date_range": date_range_arg,
        "hours": hours_arg,
        "hour_range": hour_range_arg,
        "zone_label": zone_label,
        "date_label": date_label,
        "hour_label": hour_label,
        "is_filtered": any(x is not None for x in (zone_arg, dates_arg, date_range_arg, hours_arg, hour_range_arg)),
    }


def render_active_filter_bar(filter_state: dict[str, Any], filtered: dict[str, Any]) -> None:
    """Display a clean horizontal summary of active Day 17 filters and matched counts."""
    status_pill = (
        '<span class="gp-pill gp-pill-blue">Filtered View</span>'
        if filter_state.get("is_filtered")
        else '<span class="gp-pill gp-pill-teal">All Data</span>'
    )
    render_html_block(
        f"""
        <div class="gp-card" style="padding:10px 14px;margin-bottom:14px;display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px;">
          {status_pill}
          <span style="font-size:12px;color:#475569;"><strong>Zones:</strong> {html.escape(str(filter_state['zone_label']))}</span>
          <span style="font-size:12px;color:#CBD5E1;">|</span>
          <span style="font-size:12px;color:#475569;"><strong>Date:</strong> {html.escape(str(filter_state['date_label']))}</span>
          <span style="font-size:12px;color:#CBD5E1;">|</span>
          <span style="font-size:12px;color:#475569;"><strong>Hour:</strong> {html.escape(str(filter_state['hour_label']))}</span>
          <span style="margin-left:auto;font-size:12px;font-weight:700;color:#1E293B;">
            {filtered['zone_count']} zones · {filtered['matched_pings']:,} matched pings
          </span>
        </div>
        """
    )


@st.cache_data(show_spinner=False)
def load_overview_analytics(data_dir: Path = SAMPLE_DATA_DIR) -> dict[str, Any]:
    """Load real Delhi spatial + footfall aggregates for the Overview dashboard."""
    bundle = load_base_geospatial_bundle(data_dir)
    if not bundle.get("ok"):
        return bundle
    return apply_geopulse_filters(bundle)


def render_day18_kpi_row(kpis: dict[str, Any]) -> None:
    """Render the four Day 18 KPI cards (observations, zones covered, busiest zone, peak hour)."""
    total_obs = int(kpis.get("total_observations", 0))
    unique_devices = kpis.get("unique_devices")
    if total_obs == 0:
        obs_pill = "0 observations"
        obs_tone = "gray"
        obs_cap = f"{kpis.get('unmatched_points', 0):,} unmatched"
    elif unique_devices is not None:
        obs_pill = f"{unique_devices:,} unique devices"
        obs_tone = "blue"
        obs_cap = f"raw pings · {kpis.get('unmatched_points', 0):,} unmatched"
    else:
        obs_pill = f"{kpis.get('avg_hourly_unique_devices', 0.0)} avg devices/hr"
        obs_tone = "blue"
        obs_cap = "raw pings"

    zones_cov = int(kpis.get("zones_with_traffic", 0))
    zones_scope = int(kpis.get("zones_in_scope", 0))
    zero_zones = int(kpis.get("zero_traffic_zones", 0))
    cov_pct = float(kpis.get("coverage_pct", 0.0))

    busiest_name = str(kpis.get("busiest_zone_name", "No traffic"))
    busiest_obs = int(kpis.get("busiest_zone_observations", 0))
    busiest_share = float(kpis.get("busiest_zone_share_pct", 0.0))
    if busiest_obs == 0:
        busy_pill = "0 pings"
        busy_tone = "gray"
        busy_cap = "zero-traffic slice"
    elif kpis.get("busiest_zone_tied"):
        busy_pill = f"Tied · {busiest_obs:,} each"
        busy_tone = "amber"
        busy_cap = f"{len(kpis.get('busiest_zone_tied_names', []))} zones tied"
    else:
        busy_pill = f"{busiest_obs:,} pings ({busiest_share:.1f}%)"
        busy_tone = "teal"
        busy_cap = str(kpis.get("busiest_zone_type", ""))

    peak_label = str(kpis.get("peak_hour_label", "No traffic"))
    peak_obs = int(kpis.get("peak_hour_observations", 0))
    mean_obs = float(kpis.get("hourly_mean_observations", 0.0))
    if peak_obs == 0:
        peak_pill = "No traffic"
        peak_tone = "gray"
        peak_cap = "empty hour slice"
    elif kpis.get("hourly_is_flat"):
        peak_pill = f"Flat · {peak_obs:,}/hr"
        peak_tone = "blue"
        peak_cap = "all active hours equal"
    elif kpis.get("hourly_is_near_uniform"):
        lift = float(kpis.get("hourly_peak_lift_pct", 0.0))
        peak_pill = f"Nearly uniform (+{lift:.1f}%)"
        peak_tone = "amber"
        peak_cap = f"{peak_obs:,} vs {mean_obs:,.0f} mean/hr"
    elif kpis.get("peak_hour_tied"):
        peak_pill = f"Tied · {peak_obs:,} pings"
        peak_tone = "amber"
        peak_cap = f"{len(kpis.get('peak_hour_tied_hours', []))} hours tied"
    else:
        peak_pill = f"{peak_obs:,} pings"
        peak_tone = "green"
        peak_cap = f"mean {mean_obs:,.0f}/active hr"

    render_kpi_cards(
        [
            {
                "label": "Total Observations",
                "value": f"{total_obs:,}",
                "pill_text": obs_pill,
                "pill_tone": obs_tone,
                "caption": obs_cap,
                "dot_color": "#2563EB",
            },
            {
                "label": "Zones Covered",
                "value": f"{zones_cov} / {zones_scope}",
                "pill_text": f"{cov_pct:.0f}% active" if zones_scope else "0 zones",
                "pill_tone": "green" if zones_cov > 0 else "gray",
                "caption": f"{zero_zones} zero-traffic",
                "dot_color": "#16A34A",
            },
            {
                "label": "Busiest Zone",
                "value": busiest_name,
                "pill_text": busy_pill,
                "pill_tone": busy_tone,
                "caption": busy_cap,
                "dot_color": "#14B8A6",
            },
            {
                "label": "Peak Hour",
                "value": peak_label,
                "pill_text": peak_pill,
                "pill_tone": peak_tone,
                "caption": peak_cap,
                "dot_color": "#D97706",
            },
        ]
    )


def build_hourly_traffic_figure(
    hourly_series_df: pd.DataFrame,
    kpis: dict[str, Any],
) -> go.Figure:
    """Build an interactive Plotly hourly footfall bar chart highlighting peaks/flat states."""
    peak_hours = set(kpis.get("peak_hour_tied_hours", []))
    is_flat = bool(kpis.get("hourly_is_flat", False))
    bar_colors: list[str] = []
    for _, row in hourly_series_df.iterrows():
        obs = int(row["total_observations"])
        hr = int(row["hour"])
        if obs == 0:
            bar_colors.append("#E2E8F0")
        elif not is_flat and hr in peak_hours:
            bar_colors.append("#D97706")
        else:
            bar_colors.append("#2563EB")

    fig = go.Figure(
        go.Bar(
            x=hourly_series_df["hour_label"],
            y=hourly_series_df["total_observations"],
            marker=dict(color=bar_colors, line=dict(width=0)),
            hovertemplate="Hour <b>%{x}</b><br>Synthetic GPS pings: <b>%{y:,}</b><extra></extra>",
        )
    )

    mean_active = float(kpis.get("hourly_mean_observations", 0.0))
    if mean_active > 0 and len(hourly_series_df) > 1:
        fig.add_hline(
            y=mean_active,
            line_dash="dot",
            line_color="#64748B",
            annotation_text=f"Active-hour mean ({mean_active:,.0f})",
            annotation_position="top right",
            annotation_font=dict(size=10.5, color="#475569"),
        )

    fig.update_layout(
        height=310,
        margin=dict(l=8, r=12, t=12, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#64748B", size=11),
        xaxis=dict(showgrid=False, linecolor="#E2E8F0", type="category"),
        yaxis=dict(showgrid=True, gridcolor="#EEF2F7", zeroline=False, rangemode="tozero"),
        showlegend=False,
    )
    return fig


_COMPARISON_PALETTE = [
    "#2563EB",
    "#14B8A6",
    "#D97706",
    "#7C3AED",
    "#16A34A",
    "#DC2626",
    "#0EA5E9",
    "#64748B",
]


def build_zone_comparison_hourly_figure(hourly_comp_df: pd.DataFrame) -> go.Figure:
    """Build a multi-zone Plotly hourly comparison line chart across hours in scope."""
    fig = go.Figure()
    for idx, (zid, group) in enumerate(hourly_comp_df.groupby("zone_id", sort=False)):
        color = _COMPARISON_PALETTE[idx % len(_COMPARISON_PALETTE)]
        label = f"{zid} · {group.iloc[0]['zone_name']}"
        fig.add_trace(
            go.Scatter(
                x=group["hour_label"],
                y=group["total_observations"],
                mode="lines+markers",
                name=label,
                line=dict(color=color, width=2.4),
                marker=dict(size=6, color=color, line=dict(width=1, color="#FFFFFF")),
                hovertemplate=f"<b>{html.escape(label)}</b><br>%{{x}}: <b>%{{y:,}}</b> pings<extra></extra>",
            )
        )

    fig.update_layout(
        height=330,
        margin=dict(l=8, r=12, t=16, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#64748B", size=11),
        xaxis=dict(showgrid=False, linecolor="#E2E8F0", type="category"),
        yaxis=dict(showgrid=True, gridcolor="#EEF2F7", zeroline=False, rangemode="tozero"),
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    )
    return fig


@st.cache_data(show_spinner=False)
def load_cached_recommendations(
    weights_items: tuple[tuple[str, float], ...],
    missing_mode: str = "renormalize",
    data_dir: Path = SAMPLE_DATA_DIR,
) -> dict[str, Any]:
    """Load datasets safely and return Day 25 ranked candidates with scoring/overlap context."""
    cand_path = data_dir / "candidate_sites.csv"
    if not cand_path.exists():
        return {"ok": False, "message": "Missing candidate_sites.csv in data directory."}
    try:
        candidates_gdf = load_candidate_sites(cand_path, as_gdf=True, crs=CRS_GEOGRAPHIC)
    except Exception as exc:
        return {"ok": False, "message": f"Failed to load candidate_sites.csv: {exc}"}
    if candidates_gdf.empty:
        return {"ok": False, "message": "candidate_sites.csv is empty or contains no valid coordinates."}

    notes: list[str] = []
    zones_gdf = gpd.GeoDataFrame()
    zones_path = data_dir / "zones.geojson"
    if zones_path.exists():
        try:
            zones_gdf = load_zones(zones_path, crs=CRS_GEOGRAPHIC)
            if zones_gdf.empty:
                notes.append("zones.geojson is empty; zone suitability and footfall marked missing.")
        except Exception as exc:
            notes.append(f"Could not load zones.geojson ({exc}); zone factors marked missing.")
    else:
        notes.append("zones.geojson not found; zone suitability and footfall marked missing.")

    zone_summary_df = pd.DataFrame()
    mobility_path = data_dir / "mobility_points.csv"
    if not zones_gdf.empty and mobility_path.exists():
        try:
            mobility_gdf = load_mobility_points(mobility_path, as_gdf=True, crs=CRS_GEOGRAPHIC)
            if not mobility_gdf.empty:
                join_res = assign_points_to_zones(mobility_gdf, zones_gdf, predicate="intersects")
                hourly_df = aggregate_hourly_footfall(join_res.matched_points)
                zone_summary_df = summarize_zones(hourly_df, zones_gdf=zones_gdf)
            else:
                notes.append("mobility_points.csv is empty; footfall factor marked missing or zero.")
        except Exception as exc:
            notes.append(f"Could not load mobility_points.csv ({exc}); footfall factor unavailable.")
    elif not zones_gdf.empty:
        notes.append("mobility_points.csv not found; footfall factor unavailable.")

    stores_gdf = gpd.GeoDataFrame()
    stores_path = data_dir / "stores.csv"
    if stores_path.exists():
        try:
            stores_gdf = load_stores(stores_path, as_gdf=True, crs=CRS_GEOGRAPHIC)
            if stores_gdf.empty:
                notes.append("stores.csv is empty; distance and overlap proxies marked unavailable.")
        except Exception as exc:
            notes.append(f"Could not load stores.csv ({exc}); store proximity factors unavailable.")
    else:
        notes.append("stores.csv not found; store proximity and overlap proxies marked unavailable.")

    ranked_df = rank_and_explain_candidates(
        candidates_gdf,
        zones_gdf=zones_gdf if not zones_gdf.empty else None,
        zone_summary_df=zone_summary_df if not zone_summary_df.empty else None,
        stores_gdf=stores_gdf if not stores_gdf.empty else None,
        weights=dict(weights_items),
        missing_mode=missing_mode,
    )
    return {
        "ok": True,
        "ranked_df": ranked_df,
        "notes": notes,
    }


def build_candidate_breakdown_figure(candidate_row: pd.Series) -> go.Figure:
    """Build a horizontal Plotly bar chart of 0-100 factor scores for a selected candidate."""
    breakdown = candidate_row.get("factor_breakdown") or {}
    labels: list[str] = []
    scores: list[float] = []
    colors: list[str] = []
    hover_texts: list[str] = []

    for key in reversed(FACTOR_KEYS):
        info = breakdown.get(key, {})
        label = FACTOR_LABELS.get(key, key)
        labels.append(label)
        if info.get("missing") or info.get("score") is None:
            scores.append(0.0)
            colors.append("#E2E8F0")
            hover_texts.append(f"<b>{label}</b><br>Status: Missing")
        else:
            s_val = float(info["score"])
            eff_w = float(info.get("effective_weight", 0.0)) * 100.0
            contrib = float(info.get("contribution", 0.0))
            scores.append(s_val)
            colors.append("#2563EB" if s_val >= 65 else ("#14B8A6" if s_val >= 40 else "#D97706"))
            hover_texts.append(
                f"<b>{label}</b><br>"
                f"Factor Score: <b>{s_val:.1f}/100</b><br>"
                f"Effective Weight: {eff_w:.1f}%<br>"
                f"Contribution: +{contrib:.2f} pts"
            )

    fig = go.Figure(
        go.Bar(
            x=scores,
            y=labels,
            orientation="h",
            marker=dict(color=colors, line=dict(width=0)),
            hovertext=hover_texts,
            hovertemplate="%{hovertext}<extra></extra>",
        )
    )
    fig.update_layout(
        height=260,
        margin=dict(l=8, r=18, t=8, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#64748B", size=11),
        xaxis=dict(range=[0, 105], showgrid=True, gridcolor="#EEF2F7", title="Normalized Score (0–100)"),
        yaxis=dict(showgrid=False, automargin=True),
        showlegend=False,
    )
    return fig


def build_zone_comparison_daily_figure(daily_comp_df: pd.DataFrame) -> go.Figure:
    """Build a multi-zone Plotly daily totals comparison chart across filtered dates."""
    fig = go.Figure()
    unique_dates = daily_comp_df["date"].nunique() if not daily_comp_df.empty else 0

    for idx, (zid, group) in enumerate(daily_comp_df.groupby("zone_id", sort=False)):
        color = _COMPARISON_PALETTE[idx % len(_COMPARISON_PALETTE)]
        label = f"{zid} · {group.iloc[0]['zone_name']}"
        if unique_dates <= 1:
            fig.add_trace(
                go.Bar(
                    x=[label],
                    y=group["daily_observations"],
                    name=label,
                    marker=dict(color=color),
                    hovertemplate=f"<b>{html.escape(label)}</b><br>Daily pings: <b>%{{y:,}}</b><extra></extra>",
                )
            )
        else:
            fig.add_trace(
                go.Scatter(
                    x=group["date"].astype(str),
                    y=group["daily_observations"],
                    mode="lines+markers",
                    name=label,
                    line=dict(color=color, width=2.3),
                    marker=dict(size=6, color=color),
                    hovertemplate=f"<b>{html.escape(label)}</b><br>%{{x}}: <b>%{{y:,}}</b> pings<extra></extra>",
                )
            )

    fig.update_layout(
        height=330,
        margin=dict(l=8, r=12, t=16, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#64748B", size=11),
        xaxis=dict(showgrid=False, linecolor="#E2E8F0", type="category"),
        yaxis=dict(showgrid=True, gridcolor="#EEF2F7", zeroline=False, rangemode="tozero"),
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    )
    return fig


@st.cache_data(show_spinner=False)
def load_cached_recommendations(
    weights_items: tuple[tuple[str, float], ...],
    missing_mode: str = "renormalize",
    data_dir: Path = SAMPLE_DATA_DIR,
) -> dict[str, Any]:
    """Load datasets safely and return Day 25 ranked candidates with scoring/overlap context."""
    cand_path = data_dir / "candidate_sites.csv"
    if not cand_path.exists():
        return {"ok": False, "message": "Missing candidate_sites.csv in data directory."}
    try:
        candidates_gdf = load_candidate_sites(cand_path, as_gdf=True, crs=CRS_GEOGRAPHIC)
    except Exception as exc:
        return {"ok": False, "message": f"Failed to load candidate_sites.csv: {exc}"}
    if candidates_gdf.empty:
        return {"ok": False, "message": "candidate_sites.csv is empty or contains no valid coordinates."}

    notes: list[str] = []
    zones_gdf = gpd.GeoDataFrame()
    zones_path = data_dir / "zones.geojson"
    if zones_path.exists():
        try:
            zones_gdf = load_zones(zones_path, crs=CRS_GEOGRAPHIC)
            if zones_gdf.empty:
                notes.append("zones.geojson is empty; zone suitability and footfall marked missing.")
        except Exception as exc:
            notes.append(f"Could not load zones.geojson ({exc}); zone factors marked missing.")
    else:
        notes.append("zones.geojson not found; zone suitability and footfall marked missing.")

    zone_summary_df = pd.DataFrame()
    mobility_path = data_dir / "mobility_points.csv"
    if not zones_gdf.empty and mobility_path.exists():
        try:
            mobility_gdf = load_mobility_points(mobility_path, as_gdf=True, crs=CRS_GEOGRAPHIC)
            if not mobility_gdf.empty:
                join_res = assign_points_to_zones(mobility_gdf, zones_gdf, predicate="intersects")
                hourly_df = aggregate_hourly_footfall(join_res.matched_points)
                zone_summary_df = summarize_zones(hourly_df, zones_gdf=zones_gdf)
            else:
                notes.append("mobility_points.csv is empty; footfall factor marked missing or zero.")
        except Exception as exc:
            notes.append(f"Could not load mobility_points.csv ({exc}); footfall factor unavailable.")
    elif not zones_gdf.empty:
        notes.append("mobility_points.csv not found; footfall factor unavailable.")

    stores_gdf = gpd.GeoDataFrame()
    stores_path = data_dir / "stores.csv"
    if stores_path.exists():
        try:
            stores_gdf = load_stores(stores_path, as_gdf=True, crs=CRS_GEOGRAPHIC)
            if stores_gdf.empty:
                notes.append("stores.csv is empty; distance and overlap proxies marked unavailable.")
        except Exception as exc:
            notes.append(f"Could not load stores.csv ({exc}); store proximity factors unavailable.")
    else:
        notes.append("stores.csv not found; store proximity and overlap proxies marked unavailable.")

    ranked_df = rank_and_explain_candidates(
        candidates_gdf,
        zones_gdf=zones_gdf if not zones_gdf.empty else None,
        zone_summary_df=zone_summary_df if not zone_summary_df.empty else None,
        stores_gdf=stores_gdf if not stores_gdf.empty else None,
        weights=dict(weights_items),
        missing_mode=missing_mode,
    )
    return {
        "ok": True,
        "ranked_df": ranked_df,
        "notes": notes,
    }


def build_candidate_breakdown_figure(candidate_row: pd.Series) -> go.Figure:
    """Build a horizontal Plotly bar chart of 0-100 factor scores for a selected candidate."""
    breakdown = candidate_row.get("factor_breakdown") or {}
    labels: list[str] = []
    scores: list[float] = []
    colors: list[str] = []
    hover_texts: list[str] = []

    for key in reversed(FACTOR_KEYS):
        info = breakdown.get(key, {})
        label = FACTOR_LABELS.get(key, key)
        labels.append(label)
        if info.get("missing") or info.get("score") is None:
            scores.append(0.0)
            colors.append("#E2E8F0")
            hover_texts.append(f"<b>{label}</b><br>Status: Missing")
        else:
            s_val = float(info["score"])
            eff_w = float(info.get("effective_weight", 0.0)) * 100.0
            contrib = float(info.get("contribution", 0.0))
            scores.append(s_val)
            colors.append("#2563EB" if s_val >= 65 else ("#14B8A6" if s_val >= 40 else "#D97706"))
            hover_texts.append(
                f"<b>{label}</b><br>"
                f"Factor Score: <b>{s_val:.1f}/100</b><br>"
                f"Effective Weight: {eff_w:.1f}%<br>"
                f"Contribution: +{contrib:.2f} pts"
            )

    fig = go.Figure(
        go.Bar(
            x=scores,
            y=labels,
            orientation="h",
            marker=dict(color=colors, line=dict(width=0)),
            hovertext=hover_texts,
            hovertemplate="%{hovertext}<extra></extra>",
        )
    )
    fig.update_layout(
        height=260,
        margin=dict(l=8, r=18, t=8, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#64748B", size=11),
        xaxis=dict(range=[0, 105], showgrid=True, gridcolor="#EEF2F7", title="Normalized Score (0–100)"),
        yaxis=dict(showgrid=False, automargin=True),
        showlegend=False,
    )
    return fig
