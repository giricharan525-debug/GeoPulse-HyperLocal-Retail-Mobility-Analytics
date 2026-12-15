# GeoPulse – Hyper-Local Retail Mobility Analytics

**Project Domain:** Data Analytics  
**Study Area:** Delhi, India  
**Data Period:** 1 January 2025 – 30 January 2025  
**Technology:** Python, Pandas, NumPy, Streamlit, Folium, Plotly  
**Project:** Infotact Solutions Internship Project

## 1. Introduction

GeoPulse is a Hyper-Local Retail Mobility Analytics project designed to analyze location-based movement patterns and retail store activity.

The project uses GPS-style location records and retail store-location datasets to understand observed device activity, store-wise footfall patterns, hourly trends, and geographical relationships between nearby stores.

The main purpose of GeoPulse is to transform raw location data into meaningful analytical information through data cleaning, geospatial analysis, visualizations, and an interactive dashboard.

The project uses synthetic GPS data for educational and demonstration purposes.

## 2. Problem Statement

Retail businesses need to understand how activity is distributed around different store locations and how movement patterns change throughout the day.

Analyzing location data manually can be difficult because of large datasets and geographical relationships.

GeoPulse addresses this problem by processing GPS records, identifying store catchment areas, analyzing hourly activity, and presenting results through interactive visualizations.

## 3. Objectives

1. Explore and understand GPS and store-location datasets.
2. Perform data cleaning and validation.
3. Create 500-metre store catchment areas.
4. Map GPS observations to store catchment areas.
5. Analyze store-wise and hourly activity.
6. Compare weekday and weekend activity.
7. Study geographical overlap between stores.
8. Create interactive geographical maps.
9. Develop a Streamlit-based analytics dashboard.
10. Generate business insights and recommendations.

## 4. Dataset Description

The project uses two primary datasets.

**GPS Dataset**
- Total records: 60,000
- Unique devices: 100
- Total columns: 6
- Study period: January 2025

**Store Dataset**
- Total stores: 150
- Columns include Store ID, Store Name, Latitude, Longitude and Store Area.

The GPS dataset contains synthetic device identifiers and location observations. It does not represent actual customer tracking.

## 5. Tools and Technologies

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Pandas | Data cleaning and manipulation |
| NumPy | Numerical operations |
| Matplotlib | Data visualization |
| Seaborn | Statistical visualization |
| GeoPandas | Geospatial data analysis |
| Folium | Interactive geographical maps |
| Plotly | Interactive charts |
| Streamlit | Dashboard development |
| VS Code | Project development |
| GitHub | Source code management |

## 6. Project Methodology

The project follows these major stages:

**Stage 1 – Data Collection and Exploration**

GPS and store datasets were loaded and explored. Dataset dimensions, columns, data types, missing values, and coordinate information were examined.

**Stage 2 – Data Cleaning and Validation**

GPS records were checked for missing values, duplicate records, invalid coordinates, and timestamp consistency. A cleaned dataset was prepared for further analysis.

**Stage 3 – Geospatial Analysis**

A 500-metre analytical catchment area was created around each store. GPS observations were associated with store catchment areas to study geographical activity patterns.

**Stage 4 – Footfall Analysis**

Store-wise and hourly device observations were aggregated to identify activity patterns. Daily and weekday/weekend comparisons were also performed.

**Stage 5 – Store Overlap Analysis**

Shared device observations across store catchment areas were examined to explore possible geographical overlap between stores.

**Stage 6 – Data Visualization**

Charts, tables, and interactive geographical maps were created to present the analysis results.

**Stage 7 – Dashboard Development**

A Streamlit dashboard was developed to display KPIs, interactive filters, charts, store locations, catchment areas, and business insights.

**Stage 8 – Testing**

The dashboard was tested using different store, date, and hour selections. Its charts, filters, KPIs, maps, and layout were reviewed.

## 7. Dashboard Features

The GeoPulse dashboard includes:

1. Project Overview
2. Total GPS Records
3. Total Stores
4. Total Unique Devices
5. Filtered Footfall
6. Date Range Filter
7. Store Selection Filter
8. Hour Range Filter
9. Store-wise Footfall Chart
10. Hourly Activity Trend
11. Interactive Store Location Map
12. 500-metre Catchment Circles
13. Business Insights
14. Business Recommendations

## 8. Key Project Deliverables

- Raw GPS and store datasets.
- Cleaned GPS dataset.
- Validated store-location dataset.
- Store catchment GeoJSON file.
- Hourly footfall analysis.
- Store overlap analysis tables.
- Exploratory data analysis charts.
- Interactive Folium map.
- Streamlit dashboard.
- Day-wise and weekly progress reports.

## 9. Limitations

1. The project uses synthetic GPS data rather than verified customer movement records.
2. Device observations cannot be treated as confirmed customer visits.
3. The 500-metre catchment radius is an analytical assumption.
4. Overlapping catchment areas can cause multiple store associations.
5. The current spatial mapping results require additional validation before drawing reliable store-level conclusions.
6. Actual sales, revenue, transactions, and profitability data are not included.

## 10. Future Scope

The project can be improved by validating the spatial matching logic, developing normalized footfall metrics, improving store-overlap calculations, and using additional business datasets.

Future versions may include advanced geospatial analytics, improved risk classification, and more detailed interactive visualizations.

## 11. Conclusion

GeoPulse demonstrates how Python-based data analytics and geospatial visualization can be used to explore retail mobility patterns.

The project covers the complete analytical workflow, including data exploration, cleaning, validation, catchment-area creation, footfall analysis, store-overlap exploration, interactive mapping, and dashboard development.

The final dashboard provides an organized and interactive way to explore location-based activity patterns.

Overall, GeoPulse provided practical experience in Python programming, data analytics, geospatial analysis, data visualization, dashboard development, and project documentation.

**Project Status:** Main development and Day 27 dashboard testing completed. Final documentation and spatial-result validation remain part of the submission preparation.
