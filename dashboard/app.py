
# ==========================================================
# GEOPULSE - WEEK 4
# DAY 24: INTERACTIVE CHARTS AND FILTERS
# ==========================================================

# 1. IMPORT LIBRARIES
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
# 3. PROJECT TITLE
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
# 4. DATASET PATHS
# ==========================================================

BASE_DIR = Path(__file__).resolve().parents[1]

DATA_PATH = BASE_DIR / "data" / "processed"

gps_file = DATA_PATH / "cleaned_delhi_gps_data.csv"

store_file = DATA_PATH / "store_mapping_summary.csv"

footfall_file = DATA_PATH / "GeoPulse_Day13_Store_Hourly_Footfall.csv"

# ==========================================================
# 5. LOAD DATASETS
# ==========================================================

try:

    gps_df = pd.read_csv(gps_file)

    stores_df = pd.read_csv(store_file)

    footfall_df = pd.read_csv(footfall_file)

    # Check required columns

    required_columns = [
        "Store_ID",
        "Date",
        "Hour",
        "Unique_Devices"
    ]

    for col in required_columns:
        if col not in footfall_df.columns:
            raise ValueError(f"Missing column: {col}")

    # Convert date column

    footfall_df["Date"] = pd.to_datetime(
        footfall_df["Date"],
        errors="coerce"
    )

    footfall_df["Hour"] = pd.to_numeric(
        footfall_df["Hour"],
        errors="coerce"
    )

    footfall_df["Unique_Devices"] = pd.to_numeric(
        footfall_df["Unique_Devices"],
        errors="coerce"
    )

    footfall_df = footfall_df.dropna(
        subset=required_columns
    )

    # ======================================================
    # 6. CALCULATE KPIs
    # ======================================================

    total_gps_records = len(gps_df)

    total_stores = stores_df["Store_ID"].nunique()

    total_devices = gps_df["DeviceID"].nunique()

    # ======================================================
    # 7. DASHBOARD FILTERS
    # ======================================================

    st.header("🎛️ Dashboard Filters")

    min_date = footfall_df["Date"].min().date()
    max_date = footfall_df["Date"].max().date()

    col1, col2, col3 = st.columns(3)

    # Date Filter

    with col1:

        selected_dates = st.date_input(
            "📅 Select Date Range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date
        )

    # Store Filter

    with col2:

        available_stores = sorted(
            footfall_df["Store_ID"].unique().tolist()
        )

        selected_stores = st.multiselect(
            "🏬 Select Stores",
            options=available_stores,
            default=available_stores,
            help="Select one or more stores."
        )

    # Hour Filter

    with col3:

        min_hour = int(footfall_df["Hour"].min())
        max_hour = int(footfall_df["Hour"].max())

        selected_hours = st.slider(
            "🕒 Select Hour Range",
            min_value=min_hour,
            max_value=max_hour,
            value=(min_hour, max_hour)
        )

    st.divider()

    # ======================================================
    # 8. APPLY ALL FILTERS
    # ======================================================

    if len(selected_dates) == 2:

        start_date, end_date = selected_dates

        filtered_footfall = footfall_df[
            (footfall_df["Date"].dt.date >= start_date) &
            (footfall_df["Date"].dt.date <= end_date) &
            (footfall_df["Store_ID"].isin(selected_stores)) &
            (footfall_df["Hour"].between(
                selected_hours[0],
                selected_hours[1]
            ))
        ].copy()

        # ==================================================
        # 9. SELECTED PERIOD KPI
        # ==================================================

        selected_period_footfall = int(
            filtered_footfall["Unique_Devices"].sum()
        )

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
                "Filtered Footfall",
                f"{selected_period_footfall:,}"
            )

        st.caption(
            "Footfall represents the sum of hourly "
            "unique-device observations, not distinct customers."
        )

        st.divider()

        # ==================================================
        # 10. STORE-WISE FOOTFALL CHART
        # ==================================================

        st.header("🏬 Store-Wise Footfall Analysis")

        if not filtered_footfall.empty:

            store_footfall = (
                filtered_footfall
                .groupby("Store_ID")["Unique_Devices"]
                .sum()
                .sort_values(ascending=False)
            )

            st.bar_chart(
                store_footfall,
                x_label="Store ID",
                y_label="Footfall Observations"
            )

        else:
            st.warning(
                "No store data available for selected filters."
            )

        st.divider()

        # ==================================================
        # 11. HOURLY FOOTFALL CHART
        # ==================================================

        st.header("🕒 Hourly Footfall Analysis")

        if not filtered_footfall.empty:

            hourly_footfall = (
                filtered_footfall
                .groupby("Hour")["Unique_Devices"]
                .sum()
                .sort_index()
            )

            st.line_chart(
                hourly_footfall,
                x_label="Hour of Day",
                y_label="Footfall Observations"
            )

        else:
            st.warning(
                "No hourly data available for selected filters."
            )

        st.divider()

        # ==================================================
        # 12. FILTERED DATA TABLE
        # ==================================================

        st.header("📋 Filtered Footfall Data")

        st.dataframe(
            filtered_footfall,
            use_container_width=True
        )

        st.caption(
            f"Showing {len(filtered_footfall):,} records "
            "after applying selected filters."
        )

        # ==================================================
        # 13. DATASET INFORMATION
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
            st.write(f"Records: {len(footfall_df):,}")

        # ==================================================
        # 14. PROJECT OVERVIEW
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
        - Interactive data visualization
        """)

        st.success(
            "Day 24: Interactive Charts and Filters "
            "Implemented Successfully!"
        )

    else:

        st.info("Please select a valid date range.")

except FileNotFoundError as error:

    st.error(f"Dataset file not found: {error.filename}")

    st.info(
        "Check that all required CSV files are inside data/processed."
    )

except Exception as error:

    st.error(f"Dashboard Error: {error}")
