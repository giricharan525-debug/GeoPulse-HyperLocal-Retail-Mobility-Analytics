GeoPulse: Hyper-Local Retail Mobility Analytics
Project Report Draft — Day 28
Domain: Data Analytics 
Study Area: Delhi, India
Data Period: 1 January 2025 – 30 January 2025
Project Context: Infotact Solutions Internship Project
1. Project Overview
GeoPulse explores how location-based movement patterns can help retailers understand store activity, observed device footfall, time-based trends, and possible overlap between nearby store catchment areas. The project combines GPS-style location records with retail store-location data to create analytical tables, charts, an interactive geographical map, and a Streamlit dashboard.

The objective is to analyze location-based movement data to support more informed store-location and operational decisions through observed activity patterns, time-based trends, and store-overlap indicators.

This is an educational analytics project based on synthetic GPS records. The generated device observations are activity proxies and must not be interpreted as verified customer visits or commercial performance.
2. Problem Statement
Retailers need to understand how activity is distributed around their stores and how those patterns vary by location and time. When location and store data are stored separately, it can be difficult to compare store-level activity, identify busy periods, visualize nearby catchment areas, or examine possible movement overlap between stores.

GeoPulse addresses this analytical problem by processing GPS-style records, validating store coordinates, creating 500-metre store catchment areas, associating location records with those areas, and summarizing the resulting observations through charts, maps, and an interactive dashboard.

The project provides an exploratory decision-support view. It does not measure actual sales, purchases, revenue, profitability, or confirmed customer behaviour.
3. Project Objectives
1. Prepare GPS and retail store datasets for analysis.
2. Explore location, timestamp, and store attributes.
3. Check and clean missing, duplicate, invalid, or inconsistent records where applicable.
4. Create a 500-metre analytical catchment area around each store.
5. Associate GPS records with store catchment areas.
6. Summarize observed device activity by store, date, and hour.
7. Explore daily, hourly, weekday/weekend, and store-overlap patterns.
8. Visualize store locations and catchment areas on an interactive map.
9. Develop an interactive Streamlit dashboard with filters, charts, maps, and insights.
10. Document assumptions, limitations, and cautious business recommendations.
4. Data Sources and Synthetic-Data Note
4.1 GPS dataset
The project repository contains data/raw/delhi_gps_data.csv with 60,000 records and six fields:
Field	Description
DeviceID	Synthetic device identifier
Latitude	Latitude coordinate of a recorded location
Longitude	Longitude coordinate of a recorded location
Timestamp	Date and time of the location record
Date	Calendar date derived/stored for analysis
Hour	Hour component used for time-based analysis


The dataset contains 100 unique device identifiers. Its recorded time range is 1 January 2025 to 30 January 2025, with timestamps represented between 09:00 and 20:59.
4.2 Store-location dataset
The repository contains data/raw/delhi_store_data.csv with 150 store records and five fields:
Field	Description
Store_ID	Unique store identifier
Store_Name	Store name/label
Store_Latitude	Store latitude coordinate
Store_Longitude	Store longitude coordinate
Store_Area	Area label associated with the store


4.3 Synthetic-data statement
The GPS dataset is synthetic/mock data created for project learning and demonstration. It is not collected from real customers, mobile applications, telecom providers, or an approved commercial tracking system. Device IDs are identifiers in the sample dataset and do not identify actual people. Store records are used as the project’s store-location dataset; the analysis should not be represented as verified retail market research unless the store locations and source are independently validated.
5. Tools and Technologies
The project uses Python and its data-analysis and visualization ecosystem. Repository notebooks and scripts include work with:
- Python: Main programming language.
- Pandas: Loading, cleaning, transforming, and aggregating tabular data.
- NumPy: Numerical operations and data handling.
- Matplotlib and Seaborn: Exploratory charts and visual comparisons.
- GeoPandas: Geospatial data handling and spatial operations.
- Folium: Interactive geographical map creation.
- Plotly: Interactive charting where used in the dashboard.
- Streamlit: Interactive dashboard application.
- Streamlit-Folium: Displaying the Folium map inside Streamlit.
- Jupyter Notebook / Google Colab: Step-by-step analysis and experimentation.
- Git and GitHub: Version control and project documentation.
Snowflake, Apache Sedona/PySpark, dbt, Kepler.gl, and Airflow are listed in the broader assignment as advanced or stretch technologies. They are not claimed as implemented in this beginner-friendly project unless they are added and verified separately.
6. Data Exploration and Cleaning
The raw GPS and store CSV files were loaded and inspected using Pandas. Initial exploration included checking dataset dimensions, field names, sample records, data types, coordinate values, timestamp range, and the number of unique devices and stores.

A processed GPS file is available at data/processed/cleaned_delhi_gps_data.csv. It contains 60,000 rows and six columns, matching the row count and field structure of the raw GPS file. The repository also contains data/processed/validated_store_locations.csv for the validated store dataset.

The Week 2 validation summary records:
Validation metric	Recorded value
GPS records	60,000
Stores	150
GPS-to-store mapping records	244,250
Matched GPS records	244,249
Unmatched GPS records	1
Footfall summary records	360
Duplicate mapping records	0


The mapping total is greater than the number of raw GPS points because one GPS point may be associated with more than one store catchment area. This is possible when catchment areas overlap. However, the unusually broad mapping pattern found in the current output requires additional validation before the resulting store comparisons or overlap metrics can be treated as reliable.
7. Methodology
7.1 Dataset preparation
The raw GPS and store datasets were loaded into Pandas dataframes. Their dimensions, columns, coordinate fields, timestamps, and identifiers were inspected. A cleaned GPS dataset and validated store dataset were saved in the processed-data directory.
7.2 Catchment-area creation
A circular catchment area with a radius of 500 metres was defined around each store. The 500-metre distance is an analytical assumption selected for this project; it is not a measured customer travel boundary. Distance-based buffers should be created in a suitable projected coordinate reference system so that the buffer distance is measured in metres rather than directly in latitude/longitude degrees. The resulting catchment output is stored in data/processed/store_catchment_500m.geojson.
7.3 GPS-to-store mapping
GPS points were checked against the store catchment areas and associated with the relevant store areas. A point may fall within more than one 500-metre buffer, so a single GPS record can contribute to multiple store-area associations. The project stores mapping outputs and summary tables under data/processed/.
7.4 Hourly activity aggregation
The project aggregates device observations by store, date, and hour. The resulting hourly summary is available in data/processed/GeoPulse_Day13_Store_Hourly_Footfall.csv and related processed output files. These values should be described as device observations or proxy activity, not verified customer visits.
7.5 Exploratory analysis
The Week 3 analysis includes:
- Store-wise observed activity comparisons.
- Hourly activity trends.
- Daily activity and weekday/weekend comparisons.
- Device presence across multiple store catchment areas.
- Store-overlap and exploratory cannibalization-risk indicators.
- Interactive map visualization of store locations and 500-metre catchment circles.
7.6 Dashboard development
The Streamlit dashboard presents project metrics, filters, charts, map visualizations, and business insights. The dashboard code is located in dashboard/app.py. The map output is saved as outputs/maps/GeoPulse_Interactive_Map.html, while charts and dashboard screenshots are stored under outputs/.
8. Analysis and Current Findings
The current Week 3 summary and output tables report the following exploratory observations:
1. Store activity comparison: The EDA summary identifies S145 as a highest-activity store and S030 as a lowest-activity store. The store-footfall output also shows several stores tied at the top value of 9,983 hourly device observations. These rankings should be treated as provisional because the mapping output requires validation.
2. Hourly pattern: The hourly activity table reports hour 13 (1 PM) as the busiest hour, with 126,850 device observations. Hour 12 (noon) is reported as the quietest hour, with 121,950 observations.
3. Weekday/weekend comparison: The current summary table reports 1,089,250 weekday observations and 395,900 weekend observations. These are total observations, not normalized per-day averages; the weekday and weekend groups contain different numbers of days in the 30-day period, so direct totals should not be interpreted as evidence that an average weekday is busier.
4. Store overlap: The Week 3 summary reports 100 shared devices and 11,175 store pairs. The device-store count output shows each of the 100 device IDs associated with 150 stores. This pattern suggests the current mapping/overlap result may be over-inclusive and must be checked before making store-level conclusions.
5. Risk classification: The current risk summary labels all 11,175 store pairs as High. Since every pair receives the same category, the present classification does not meaningfully distinguish relative risk. Threshold logic and the underlying overlap calculation should be reviewed before using this as a business conclusion.
Important interpretation note
These findings describe the current generated outputs, not real retail behaviour. The unusually high number of GPS-to-store mappings and the fact that all device IDs appear against all stores indicate that spatial matching, coordinate distribution, buffer construction, or aggregation logic should be rechecked. Until that validation is completed, store rankings, shared-device counts, and risk categories are illustrative outputs only.
9. Business Recommendations
Based on the intended use of the analysis, the following recommendations can be explored after validating the mapping results:
- Monitor stores that consistently show relatively low observed activity in a validated dataset.
- Use reliable hourly patterns as one input for staff and resource planning.
- Compare weekday and weekend activity using per-day averages or normalized rates rather than raw totals alone.
- Review nearby stores with substantial shared-device overlap as a possible movement-overlap signal.
- Use catchment analysis as one input when exploring potential locations for new stores.
- Combine location-based indicators with verified sales, transaction, demographic, and operational data before making investment or expansion decisions.
These are exploratory recommendations, not claims of measured revenue improvement or confirmed customer cannibalization.
10. Project Deliverables
The repository contains the following major outputs:
- Raw GPS and store-location CSV files in data/raw/.
- Cleaned GPS and validated store datasets in data/processed/.
- 500-metre catchment GeoJSON and GPS-to-store mapping outputs.
- Hourly footfall and store-mapping summary tables.
- Week 3 charts and analysis tables in outputs/charts/ and outputs/tables/.
- Interactive Folium map in outputs/maps/GeoPulse_Interactive_Map.html.
- Streamlit dashboard source code in dashboard/app.py.
- Dashboard screenshots in outputs/dashboard/.
- Day-wise notebooks and progress reports in notebooks/ and reports/.
11. Limitations
1. Synthetic GPS data: The GPS records are generated for demonstration and do not represent verified real-world customers or movement.
2. Device observations are proxies: A device observation does not prove a unique customer visit, purchase, transaction, sales value, or revenue.
3. Catchment assumption: A 500-metre radius is a simplified analytical boundary. Actual shopping behaviour depends on roads, barriers, transport, store type, and customer preferences.
4. Overlapping buffers: A point inside multiple buffers can be counted for multiple stores. Results depend on the spatial matching and aggregation rules.
5. Spatial-output validation: Current mapping outputs show a very high number of store associations, including all 100 devices appearing against all 150 stores. This requires investigation before final business interpretation.
6. Unequal weekday/weekend group sizes: Raw totals are not directly comparable without normalization by the number of days or another suitable denominator.
7. Limited business variables: The project does not include verified transaction, revenue, inventory, demographic, or profitability data.
8. Exploratory risk score: The current risk output assigns all store pairs to the High category, so it should not be treated as a validated risk model.
9. Study period and geography: Results are limited to the synthetic sample and selected Delhi study area and cannot automatically be generalized to other locations or time periods.
12. Future Scope
Future improvements may include validating the synthetic coordinate-generation process, reviewing the spatial join and overlap logic, defining and testing normalized footfall measures, comparing weekday/weekend averages, and using a more informative risk classification. If approved real-world data becomes available, the analysis could be repeated with appropriate privacy, consent, and data-governance safeguards. Additional business datasets such as transactions or store operating hours could also help test whether observed movement patterns relate to actual retail outcomes.

Advanced technologies mentioned in the assignment—such as Snowflake, Apache Sedona/PySpark, dbt, Kepler.gl, and Airflow—may be explored as future extensions if required.
13. Conclusion
GeoPulse demonstrates an end-to-end beginner-friendly workflow for exploring synthetic location data and retail store locations. The project covers dataset preparation, data validation, geospatial catchment creation, GPS-to-store association, hourly and store-level summaries, exploratory charts, an interactive map, and a Streamlit dashboard.

The current outputs illustrate how location-based data can be organized into visual summaries that may support retail-location exploration. However, the spatial mapping and overlap outputs show patterns that require further validation. Therefore, the findings are presented as exploratory and educational rather than as proof of actual customer traffic, sales performance, or cannibalization. With validated data and refined spatial logic, GeoPulse can serve as a foundation for more reliable hyper-local retail mobility analysis.
Appendix: Key Repository Paths
Item	Repository path
Raw GPS data	data/raw/delhi_gps_data.csv
Raw store data	data/raw/delhi_store_data.csv
Cleaned GPS data	data/processed/cleaned_delhi_gps_data.csv
Validated store data	data/processed/validated_store_locations.csv
Catchment GeoJSON	data/processed/store_catchment_500m.geojson
Interactive map	outputs/maps/GeoPulse_Interactive_Map.html
Charts	outputs/charts/
Analysis tables	outputs/tables/
Dashboard application	dashboard/app.py
Dashboard screenshots	outputs/dashboard/


