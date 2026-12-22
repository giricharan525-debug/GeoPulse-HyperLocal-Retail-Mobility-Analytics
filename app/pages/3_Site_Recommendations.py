"""Page 3: Candidate Site Recommendations (Day 25 ranking, factor breakdown, and overlap proxy)."""

from __future__ import annotations

import html
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from ui_shared import (
    build_candidate_breakdown_figure,
    configure_page,
    load_cached_recommendations,
    render_card_header,
    render_html_block,
    render_kpi_cards,
    render_page_header,
    render_synthetic_banner,
)
from geopulse.config import DEFAULT_SCORING_WEIGHTS
from geopulse.recommendation.overlap import OVERLAP_PROXY_DISCLAIMER
from geopulse.recommendation.ranking import (
    FACTOR_LABELS,
    RECOMMENDATION_THRESHOLD_RULES,
)
from geopulse.recommendation.scoring import FACTOR_KEYS

configure_page("Site Recommendations", page_icon="🏬")

render_page_header(
    "Candidate Site Recommendations",
    "Transparent 0–100 suitability rankings, factor contribution breakdowns, and EPSG:32643 store overlap proxies.",
    badge_text="Day 25 · Recommendations",
)
render_synthetic_banner()
st.info(OVERLAP_PROXY_DISCLAIMER)

_DEFAULT_WEIGHT_PCTS = {k: int(round(v * 100)) for k, v in DEFAULT_SCORING_WEIGHTS.items()}

with st.sidebar:
    render_html_block(
        """
        <div class="gp-sb-box"><div class="gp-sb-label">Day 25 · Scoring Weights</div>
        Adjust relative factor importance (auto-normalized to 100%) and missing-factor behavior.</div>
        """
    )

    weight_pcts: dict[str, int] = {}
    for key in FACTOR_KEYS:
        weight_pcts[key] = st.slider(
            f"{FACTOR_LABELS[key]} (%)",
            min_value=0,
            max_value=100,
            value=_DEFAULT_WEIGHT_PCTS[key],
            step=5,
            key=f"gp_rec_w_{key}",
        )

    missing_mode = st.selectbox(
        "Missing Factor Handling",
        options=["renormalize", "strict"],
        index=0,
        format_func=lambda m: (
            "Renormalize available weights" if m == "renormalize" else "Strict (mark Incomplete)"
        ),
        key="gp_rec_missing_mode",
    )

    if st.button("Reset Default Weights", key="gp_rec_reset_weights", width="stretch"):
        for key in FACTOR_KEYS:
            st.session_state[f"gp_rec_w_{key}"] = _DEFAULT_WEIGHT_PCTS[key]
        st.session_state["gp_rec_missing_mode"] = "renormalize"
        st.rerun()

total_weight_input = sum(weight_pcts.values())
if total_weight_input <= 0:
    st.warning("Set at least one scoring weight above 0% in the sidebar to rank candidate sites.")
    st.stop()

weights_tuple = tuple((key, weight_pcts[key] / float(total_weight_input)) for key in FACTOR_KEYS)

rec_res = load_cached_recommendations(weights_tuple, missing_mode=missing_mode)
if not rec_res.get("ok"):
    st.warning(str(rec_res.get("message", "Candidate site data is unavailable.")))
    st.stop()

for note in rec_res.get("notes", []):
    st.info(str(note))

ranked_df: pd.DataFrame = rec_res["ranked_df"]
if ranked_df.empty:
    st.warning("No valid candidate sites remain for scoring.")
    st.stop()

valid_scores = pd.to_numeric(ranked_df["total_score"], errors="coerce").dropna()
complete_count = int((ranked_df["score_status"] == "Complete").sum())
high_priority_count = int((ranked_df["recommendation_label"] == "High Priority Candidate").sum())
caution_count = int((ranked_df["recommendation_label"] == "Review with Overlap Caution").sum())
low_overlap_count = int((ranked_df["overlap_risk_proxy"] == "Low").sum())

if not valid_scores.empty:
    top_row = ranked_df.iloc[0]
    top_site_label = f"{top_row['candidate_id']} · {top_row['candidate_name']}"
    top_site_pill = f"{float(top_row['total_score']):.1f} / 100"
    top_site_tone = "amber" if top_row["overlap_risk_proxy"] == "High" else "green"
    top_site_cap = str(top_row["recommendation_label"])
else:
    top_site_label = "Incomplete"
    top_site_pill = "Missing inputs"
    top_site_tone = "red"
    top_site_cap = "strict mode"

render_kpi_cards(
    [
        {
            "label": "Candidates Evaluated",
            "value": f"{len(ranked_df)}",
            "pill_text": f"{complete_count} complete",
            "pill_tone": "blue" if complete_count == len(ranked_df) else "amber",
            "caption": missing_mode,
            "dot_color": "#2563EB",
        },
        {
            "label": "Top-Ranked Candidate",
            "value": top_site_label,
            "pill_text": top_site_pill,
            "pill_tone": top_site_tone,
            "caption": top_site_cap,
            "dot_color": "#14B8A6",
        },
        {
            "label": "Strong Score (>=65)",
            "value": f"{high_priority_count + caution_count}",
            "pill_text": f"{high_priority_count} clear · {caution_count} caution",
            "pill_tone": "amber" if caution_count else "green",
            "caption": "overlap-adjusted",
            "dot_color": "#D97706",
        },
        {
            "label": "Low Brand Overlap Proxy",
            "value": f"{low_overlap_count}",
            "pill_text": ">=600 m clearance",
            "pill_tone": "green" if low_overlap_count else "gray",
            "caption": "not proven lost sales",
            "dot_color": "#16A34A",
        },
    ]
)

st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

with st.container(border=True):
    render_card_header(
        "Ranked Candidate Sites",
        "Sorted by composite 0–100 suitability score with explicit overlap risk proxy tiers",
        pill_text=f"{len(ranked_df)} Sites",
        pill_tone="blue",
    )

    display_df = pd.DataFrame(
        {
            "Rank": ranked_df["rank"],
            "Candidate ID": ranked_df["candidate_id"],
            "Candidate Name": ranked_df["candidate_name"],
            "Area": ranked_df["area_name"],
            "Zone ID": ranked_df["zone_id"].fillna("Outside"),
            "Zone Type": ranked_df["zone_type"],
            "Total Score": ranked_df["total_score"],
            "Recommendation": ranked_df["recommendation_label"],
            "Overlap Risk Proxy": ranked_df["overlap_risk_proxy"],
            "Nearest Own Store (m)": ranked_df["nearest_own_store_m"],
            "500m Brand Overlap (%)": ranked_df["own_buffer_overlap_pct"],
            "Competitors (<=500m)": ranked_df["competitors_within_500m"],
            "Est. Rent (INR/mo)": ranked_df["estimated_monthly_rent_inr"],
            "Score Status": ranked_df["score_status"],
        }
    )
    st.dataframe(display_df, width="stretch", hide_index=True)

st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)

with st.container(border=True):
    render_card_header(
        "Score Breakdown & Decision Rationale",
        "Inspect normalized factor scores, effective weights, and proximity overlap explanation per candidate",
        pill_text="Explainable Score",
        pill_tone="teal",
    )

    cand_ids = ranked_df["candidate_id"].astype(str).tolist()
    cand_labels = {}
    for _, row in ranked_df.iterrows():
        score_tag = (
            f"{float(row['total_score']):.1f}/100"
            if pd.notna(row["total_score"])
            else "Incomplete"
        )
        cand_labels[str(row["candidate_id"])] = (
            f"#{int(row['rank'])} · {row['candidate_id']} — {row['candidate_name']} ({score_tag})"
        )
    selected_cand_id = st.selectbox(
        "Select Candidate Site",
        options=cand_ids,
        index=0,
        format_func=lambda cid: cand_labels.get(cid, cid),
        key="gp_rec_selected_candidate",
    )
    selected_row = ranked_df.loc[ranked_df["candidate_id"].astype(str) == selected_cand_id].iloc[0]

    chart_col, detail_col = st.columns([1.05, 1.0], gap="large")
    with chart_col:
        st.markdown("**Normalized Factor Scores (0–100)**")
        fig_breakdown = build_candidate_breakdown_figure(selected_row)
        st.plotly_chart(fig_breakdown, width="stretch", config={"displayModeBar": False})

    with detail_col:
        rec_label = str(selected_row["recommendation_label"])
        risk_tier = str(selected_row["overlap_risk_proxy"])
        status_str = str(selected_row["score_status"])
        pill_tone = "green" if "High Priority" in rec_label else ("amber" if "Caution" in rec_label or "Low Coverage" in rec_label else ("red" if "Incomplete" in rec_label else "blue"))
        risk_tone = "red" if risk_tier == "High" else ("amber" if risk_tier == "Medium" else ("green" if risk_tier == "Low" else "gray"))

        render_html_block(
            f"""
            <div style="background:#F8FAFC;border:1px solid #E2E8F0;border-radius:12px;padding:13px 15px;margin-bottom:10px;">
              <div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px;">
                <span class="gp-pill gp-pill-{pill_tone}">{html.escape(rec_label)}</span>
                <span class="gp-pill gp-pill-{risk_tone}">Overlap Proxy: {html.escape(risk_tier)}</span>
                <span class="gp-pill gp-pill-gray">{html.escape(status_str)}</span>
              </div>
              <div style="font-size:12.8px;color:#1E293B;line-height:1.5;margin-bottom:8px;">
                <strong>Score Rationale:</strong> {html.escape(str(selected_row["recommendation_rationale"]))}
              </div>
              <div style="font-size:12px;color:#475569;line-height:1.45;">
                <strong>Overlap Indicator:</strong> {html.escape(str(selected_row["overlap_explanation"]))}
              </div>
            </div>
            """
        )

        breakdown = selected_row.get("factor_breakdown") or {}
        factor_rows = []
        for key in FACTOR_KEYS:
            info = breakdown.get(key, {})
            is_missing = bool(info.get("missing")) or info.get("score") is None
            factor_rows.append(
                {
                    "Factor": FACTOR_LABELS[key],
                    "Score /100": "Missing" if is_missing else f"{float(info['score']):.1f}",
                    "Configured Wt": f"{float(info.get('configured_weight', 0.0)) * 100:.0f}%",
                    "Effective Wt": "0%" if is_missing else f"{float(info.get('effective_weight', 0.0)) * 100:.1f}%",
                    "Pts Added": "—" if is_missing else f"+{float(info.get('contribution', 0.0)):.2f}",
                }
            )
        st.table(pd.DataFrame(factor_rows))

st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

with st.container(border=True):
    render_card_header(
        "Documented Recommendation Thresholds",
        "Rules connecting 0–100 suitability scores and EPSG:32643 proximity overlap proxies (see SCORING_METHODOLOGY.md)",
        pill_text="Transparent Rules",
        pill_tone="gray",
    )
    thresh_df = pd.DataFrame(
        [
            {
                "Recommendation Label": rule["label"],
                "Threshold Rule": rule["rule"],
                "Interpretation": rule["guidance"],
            }
            for rule in RECOMMENDATION_THRESHOLD_RULES
        ]
    )
    st.table(thresh_df)
