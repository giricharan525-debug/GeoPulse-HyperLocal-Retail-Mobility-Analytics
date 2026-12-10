
# ==========================================================
# GEOPULSE - WEEK 4
# KPI CARDS AND DATE FILTER
# ==========================================================

# 1. IMPORT REQUIRED LIBRARIES
import streamlit as st
import pandas as pd
from pathlib import Path

# ==========================================================
# 2. PAGE CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title="GeoPulse Dashboard",
    page_icon="📍",
    layout="wide"
)

# ==========================================================
# 3. PROJECT TITLE AND DESCRIPTION
# ==========================================================

st.title("📍 GeoPulse")

st.subheader("Hyper-Local Retail Mobility Analytics")

st.markdown("""
GeoPulse analyzes synthetic GPS movement data
to understand retail store activity, location
patterns and hourly device observations.

**Study Area:** Delhi, India
""")

st.divider()

# ==========================================================
# 4. DEFINE DATASET PATHS
# ==========================================================

BASE_DIR = Path(__file__).resolve().parents[1]

DATA_PATH = BASE_DIR / "data" / "processed"

gps_file = DATA_PATH / "cleaned_delhi_gps_data.csv"

store_file = DATA_PATH / "store_mapping_summary.csv"

footfall_file = (
    DATA_PATH /
    "GeoPulse_Day13_Store_Hourly_Footfall.csv"
)

# ==========================================================
# 5. LOAD DATASETS
# ==========================================================

try:

    gps_df = pd.read_csv(gps_file)

    stores_df = pd.read_csv(store_file)

    footfall_df = pd.read_csv(footfall_file)

    # ======================================================
    # 6. CHECK REQUIRED COLUMNS
    # ======================================================

    required_gps = ["DeviceID"]

    required_stores = ["Store_ID"]

    required_footfall = ["Date", "Unique_Devices"]

    for column in required_gps:
        if column not in gps_df.columns:
            raise ValueError(
                f"GPS dataset missing column: {column}"
            )

    for column in required_stores:
        if column not in stores_df.columns:
            raise ValueError(
                f"Store dataset missing column: {column}"
            )

    for column in required_footfall:
        if column not in footfall_df.columns:
            raise ValueError(
                f"Hourly footfall dataset missing column: {column}"
            )

    # ======================================================
    # 7. CALCULATE BASIC KPIs
    # ======================================================

    total_gps_records = len(gps_df)

    total_stores = stores_df["Store_ID"].nunique()

    total_devices = gps_df["DeviceID"].nunique()

    # ======================================================
    # 8. PREPARE DATE FILTER
    # ======================================================

    footfall_df["Date"] = pd.to_datetime(
        footfall_df["Date"],
        errors="coerce"
    )

    footfall_df = footfall_df.dropna(
        subset=["Date"]
    )

    if footfall_df.empty:
        raise ValueError(
            "No valid dates found in hourly footfall dataset."
        )

    min_date = footfall_df["Date"].min().date()

    max_date = footfall_df["Date"].max().date()

    st.header("📊 Dashboard Filters")

    selected_dates = st.date_input(
        "Select Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )

    # ======================================================
    # 9. FILTER SELECTED PERIOD
    # ======================================================

    if len(selected_dates) == 2:

        start_date, end_date = selected_dates

        filtered_footfall = footfall_df[
            footfall_df["Date"].dt.date.between(
                start_date,
                end_date
            )
        ]

        selected_period_footfall = int(
            filtered_footfall["Unique_Devices"].sum()
        )

        # ==================================================
        # 10. DISPLAY KPI CARDS
        # ==================================================

        st.divider()

        st.header("📈 Key Performance Indicators")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric(
                "Total GPS Records",
                f"{total_gps_records:,}"
            )

        with col2:
            st.metric(
                "Total Stores",
                f"{total_stores:,}"
            )

        with col3:
            st.metric(
                "Unique Devices",
                f"{total_devices:,}"
            )

        with col4:
            st.metric(
                "Selected Period Footfall",
                f"{selected_period_footfall:,}"
            )

        st.caption(
            "Selected-period footfall is the sum of hourly "
            "unique-device observations, not distinct customers."
        )

        # ==================================================
        # 11. DATASET INFORMATION
        # ==================================================

        st.divider()

        st.header("📁 Dataset Information")

        info1, info2, info3 = st.columns(3)

        with info1:
            st.write("**GPS Dataset**")
            st.write(f"Records: {len(gps_df):,}")

        with info2:
            st.write("**Store Dataset**")
            st.write(f"Stores: {total_stores:,}")

        with info3:
            st.write("**Hourly Footfall Dataset**")
            st.write(
                f"Records: {len(footfall_df):,}"
            )

        # ==================================================
        # 12. PROJECT OVERVIEW
        # ==================================================

        st.divider()

        st.header("About GeoPulse")

        st.write("""
        GeoPulse is a retail mobility analytics project
        based on synthetic GPS data.

        The project focuses on:

        - Store-wise activity analysis
        - Hourly movement patterns
        - Store catchment areas
        - Shared-device overlap
        - Location-based retail insights
        """)

        st.success(
            "Day 23: KPI Dashboard Completed Successfully!"
        )

except FileNotFoundError as error:

    st.error(
        f"Dataset file not found: {error.filename}"
    )

    st.info(
        "Check that all three CSV files are saved "
        "inside data/processed."
    )

except Exception as error:

    st.error(f"Dashboard Error: {error}")
