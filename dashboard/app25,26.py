
# ==========================================================
# GEOPULSE - WEEK 4
# DAY 24: INTERACTIVE CHARTS AND FILTERS
# DAY 25: GEOSPATIAL MAP INTEGRATION
# DAY 26: INSIGHTS AND RECOMMENDATIONS
# ==========================================================


# ==========================================================
# 1. IMPORT LIBRARIES
# ==========================================================

import streamlit as st
import pandas as pd
import folium

from streamlit_folium import st_folium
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

footfall_file = (
    DATA_PATH / "GeoPulse_Day13_Store_Hourly_Footfall.csv"
)

map_store_file = (
    DATA_PATH / "validated_store_locations.csv"
)

recommendation_file = (
    BASE_DIR
    / "outputs"
    / "tables"
    / "Day21_Business_Recommendations.csv"
)


# ==========================================================
# 5. LOAD DATASETS
# ==========================================================

try:

    gps_df = pd.read_csv(gps_file)

    stores_df = pd.read_csv(store_file)

    footfall_df = pd.read_csv(footfall_file)

    map_stores_df = pd.read_csv(map_store_file)


    # ------------------------------------------------------
    # CHECK REQUIRED COLUMNS
    # ------------------------------------------------------

    required_footfall_columns = [
        "Store_ID",
        "Date",
        "Hour",
        "Unique_Devices"
    ]

    required_map_columns = [
        "Store_ID",
        "Store_Name",
        "Store_Latitude",
        "Store_Longitude",
        "Store_Area"
    ]

    for col in required_footfall_columns:

        if col not in footfall_df.columns:

            raise ValueError(
                f"Missing footfall column: {col}"
            )

    for col in required_map_columns:

        if col not in map_stores_df.columns:

            raise ValueError(
                f"Missing map column: {col}"
            )


    # ------------------------------------------------------
    # DATA TYPE CONVERSION
    # ------------------------------------------------------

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

    for col in [
        "Store_Latitude",
        "Store_Longitude"
    ]:

        map_stores_df[col] = pd.to_numeric(
            map_stores_df[col],
            errors="coerce"
        )


    # ------------------------------------------------------
    # REMOVE INVALID ROWS
    # ------------------------------------------------------

    footfall_df = footfall_df.dropna(
        subset=required_footfall_columns
    )

    map_stores_df = map_stores_df.dropna(
        subset=required_map_columns
    )

    map_stores_df = map_stores_df[
        map_stores_df["Store_Latitude"].between(-90, 90)
        &
        map_stores_df["Store_Longitude"].between(-180, 180)
    ]


    # ======================================================
    # 6. CALCULATE OVERALL KPIs
    # ======================================================

    total_gps_records = len(gps_df)

    total_stores = stores_df["Store_ID"].nunique()

    total_devices = gps_df["DeviceID"].nunique()


    # ======================================================
    # 7. DASHBOARD FILTERS
    # ======================================================

    st.header("🎛️ Dashboard Filters")

    if footfall_df.empty:

        st.warning("No valid footfall data available.")

        st.stop()

    min_date = footfall_df["Date"].min().date()

    max_date = footfall_df["Date"].max().date()

    col1, col2, col3 = st.columns(3)


    # ------------------------------------------------------
    # DATE FILTER
    # ------------------------------------------------------

    with col1:

        selected_dates = st.date_input(
            "📅 Select Date Range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date
        )


    # ------------------------------------------------------
    # STORE FILTER
    # ------------------------------------------------------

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


    # ------------------------------------------------------
    # HOUR FILTER
    # ------------------------------------------------------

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

    if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:

        start_date, end_date = selected_dates

        if start_date > end_date:

            st.error("Start date cannot be after end date.")

            st.stop()


        filtered_footfall = footfall_df[
            (footfall_df["Date"].dt.date >= start_date)
            &
            (footfall_df["Date"].dt.date <= end_date)
            &
            (footfall_df["Store_ID"].isin(selected_stores))
            &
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

        st.divider()


        # ==================================================
        # 13. DAY 25: GEOSPATIAL MAP INTEGRATION
        # ==================================================

        st.header("🗺️ Interactive Geospatial Map")

        st.markdown("""
        Explore store locations and their
        500-metre catchment areas across Delhi.
        """)

        # Filter map stores according to store selection

        map_data = map_stores_df[
            map_stores_df["Store_ID"].isin(selected_stores)
        ].copy()

        if not map_data.empty:

            # Calculate map center

            center_lat = map_data["Store_Latitude"].mean()

            center_lon = map_data["Store_Longitude"].mean()


            # Create Folium map

            geo_map = folium.Map(
                location=[center_lat, center_lon],
                zoom_start=11,
                control_scale=True
            )


            # Add store markers and circles

            for _, store in map_data.iterrows():

                lat = store["Store_Latitude"]

                lon = store["Store_Longitude"]

                store_id = store["Store_ID"]

                store_name = store["Store_Name"]

                store_area = store["Store_Area"]


                # Store marker

                folium.Marker(
                    location=[lat, lon],

                    popup=folium.Popup(
                        f"""
                        <b>Store ID:</b> {store_id}<br>
                        <b>Store Name:</b> {store_name}<br>
                        <b>Area:</b> {store_area}<br>
                        <b>Catchment:</b> 500 metres
                        """,
                        max_width=250
                    ),

                    tooltip=f"View {store_id}",

                    icon=folium.Icon(
                        color="blue",
                        icon="shopping-cart",
                        prefix="fa"
                    )

                ).add_to(geo_map)


                # 500 metre catchment circle

                folium.Circle(
                    location=[lat, lon],

                    radius=500,

                    color="red",

                    fill=True,

                    fill_color="red",

                    fill_opacity=0.12,

                    tooltip="500 metre catchment area"

                ).add_to(geo_map)


            # Display map in Streamlit

            st_folium(
                geo_map,
                width=None,
                height=600,
                returned_objects=[]
            )

            st.caption(
                "Blue markers represent store locations. "
                "Red circles represent 500-metre catchment areas."
            )

            st.write(
                f"**Stores displayed on map:** {len(map_data)}"
            )

        else:

            st.warning(
                "No store locations available for selected stores."
            )

        st.divider()


        # ==================================================
        # 14. DAY 26: BUSINESS INSIGHTS
        # ==================================================

        st.header("💡 Business Insights")

        st.markdown(
            "Findings calculated from the selected dashboard filters."
        )

        if not filtered_footfall.empty:

            # Store activity summary

            store_summary = (
                filtered_footfall
                .groupby("Store_ID")["Unique_Devices"]
                .sum()
                .sort_values(ascending=False)
            )


            # Hourly activity summary

            hourly_summary = (
                filtered_footfall
                .groupby("Hour")["Unique_Devices"]
                .sum()
                .sort_values(ascending=False)
            )


            # Highest and lowest activity

            highest_store = store_summary.index[0]

            highest_store_value = int(
                store_summary.iloc[0]
            )

            lowest_store = store_summary.index[-1]

            lowest_store_value = int(
                store_summary.iloc[-1]
            )


            # Busiest and quietest hours

            busiest_hour = int(
                hourly_summary.index[0]
            )

            quietest_hour = int(
                hourly_summary.index[-1]
            )


            # Display insight cards

            c1, c2, c3, c4 = st.columns(4)

            with c1:

                st.metric(
                    "Highest Activity Store",
                    str(highest_store),
                    f"{highest_store_value:,} observations"
                )

            with c2:

                st.metric(
                    "Lowest Activity Store",
                    str(lowest_store),
                    f"{lowest_store_value:,} observations"
                )

            with c3:

                st.metric(
                    "Busiest Observed Hour",
                    f"{busiest_hour:02d}:00"
                )

            with c4:

                st.metric(
                    "Quietest Observed Hour",
                    f"{quietest_hour:02d}:00"
                )


            st.subheader("📊 Observed Activity Patterns")

            st.markdown(f"""
            - Store **{highest_store}** has the highest
              recorded activity in the selected data.

            - Store **{lowest_store}** has the lowest
              recorded activity in the selected data.

            - **{busiest_hour:02d}:00** is the busiest
              observed hour.

            - **{quietest_hour:02d}:00** is the quietest
              observed hour.
            """)


            # Display store summary table

            st.subheader("Store Activity Summary")

            store_summary_df = (
                store_summary
                .rename("Unique_Device_Observations")
                .reset_index()
            )

            st.dataframe(
                store_summary_df,
                use_container_width=True
            )

        else:

            st.info(
                "No observations available for selected filters."
            )

        st.divider()


        # ==================================================
        # 15. DAY 26: BUSINESS RECOMMENDATIONS
        # ==================================================

        st.header("🎯 Business Recommendations")

        if recommendation_file.exists():

            recommendations_df = pd.read_csv(
                recommendation_file
            )

            for _, row in recommendations_df.iterrows():

                st.markdown(
                    f"**{row['Area']}**"
                )

                st.write(
                    row["Recommendation"]
                )

                st.divider()

        else:

            st.warning(
                "Business recommendations CSV file not found."
            )


        # ==================================================
        # 16. OBSERVATIONS VS ASSUMPTIONS
        # ==================================================

        st.header("⚠️ Data Limitations and Assumptions")

        st.subheader("Observed Patterns")

        st.markdown("""
        - Store-wise device activity.
        - Hourly movement observations.
        - Differences in recorded activity.
        - Store location and catchment areas.
        """)

        st.subheader("Possible Business Applications")

        st.markdown("""
        - Better staff and resource scheduling.
        - Reviewing low-activity store locations.
        - Planning store resources.
        - Further evaluation of nearby store locations.
        """)

        st.subheader("Important Data Limitations")

        st.markdown("""
        - This project uses synthetic GPS data.
        - Device observations are activity proxies,
          not confirmed customer counts.
        - Actual sales and revenue data is unavailable.
        - Revenue impact cannot be established.
        - Store overlap does not prove cannibalization.
        - Business recommendations require further validation.
        """)

        st.info(
            "Insights describe observed device activity only. "
            "They do not establish actual sales or revenue impact."
        )

        st.divider()


        # ==================================================
        # 17. DATASET INFORMATION
        # ==================================================

        st.header("📁 Dataset Information")

        info1, info2, info3 = st.columns(3)

        with info1:

            st.write("**GPS Dataset**")

            st.write(
                f"Records: {len(gps_df):,}"
            )

        with info2:

            st.write("**Store Dataset**")

            st.write(
                f"Stores: {total_stores:,}"
            )

        with info3:

            st.write("**Hourly Footfall Dataset**")

            st.write(
                f"Records: {len(footfall_df):,}"
            )


        # ==================================================
        # 18. PROJECT OVERVIEW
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
        - Business recommendations
        """)


        # ==================================================
        # 19. COMPLETION MESSAGE
        # ==================================================

        st.success(
            "GeoPulse Week 4: Day 24, Day 25 and Day 26 "
            "Dashboard Components Implemented Successfully!"
        )


    else:

        st.info(
            "Please select both a start date and an end date."
        )


# ==========================================================
# 20. ERROR HANDLING
# ==========================================================

except FileNotFoundError as error:

    st.error(
        f"Dataset file not found: {error.filename}"
    )

    st.info(
        "Check that all required CSV files are inside "
        "the correct project folders."
    )


except Exception as error:

    st.error(
        f"Dashboard Error: {error}"
    )
