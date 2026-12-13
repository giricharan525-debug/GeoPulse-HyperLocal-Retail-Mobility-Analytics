# Day 27 – Dashboard Testing and Improvement

## 1. Introduction

Day 27 focused on testing, validating, and improving the GeoPulse Hyper-Local Retail Mobility Analytics dashboard. The main objective was to ensure that all dashboard components were functioning correctly and that users could interact with the dashboard without facing errors.

The dashboard was developed using Python and Streamlit. It provides interactive visualizations, key performance indicators (KPIs), filters, geographical maps, and business insights to understand retail mobility patterns and store-level footfall.

During this phase, different dashboard features were tested with multiple filter combinations to verify their functionality, data consistency, and visual presentation.

## 2. Objectives

The major objectives of Day 27 were:

- To test the overall functionality of the Streamlit dashboard.
- To verify the accuracy of KPI cards and displayed metrics.
- To test date, store, and hour filters.
- To ensure that charts update according to selected filters.
- To verify store locations and 500-metre catchment circles on the map.
- To validate business insights and recommendations.
- To identify possible layout issues and display errors.
- To perform final testing of the complete dashboard.

## 3. Work Performed

### 3.1 Dashboard Initialization Testing

The Streamlit application was restarted to verify that the dashboard could launch successfully.

The following checks were performed:

- Verified that the dashboard opened correctly in the browser.
- Checked the project title and dashboard description.
- Verified that all required datasets were loaded.
- Checked that all major dashboard sections were visible.
- Confirmed that the application ran without runtime errors during final testing.

### 3.2 KPI Cards Testing

The KPI cards were checked to ensure that important project metrics were displayed correctly.

The dashboard includes metrics such as:

- Total GPS Records
- Total Stores
- Total Unique Devices
- Filtered Footfall

Each KPI was checked for correct labelling and display. The filtered footfall metric was also tested with different filter selections.

### 3.3 Date Filter Testing

The date filter was tested using different date ranges.

Testing included:

- Selecting the complete available date range.
- Selecting a single date.
- Selecting a shorter date range.
- Checking whether the displayed footfall data changed according to the selected dates.

The charts, KPI values, and data table were verified after changing the date selection.

### 3.4 Store Filter Testing

The store selection filter was tested to verify store-level analysis.

The following activities were performed:

- Selected a single store.
- Selected multiple stores.
- Checked the updated store-wise footfall chart.
- Verified the corresponding map markers.
- Checked the filtered KPI values.
- Verified the displayed data table.

This testing helped confirm that the dashboard supported store-level comparisons.

### 3.5 Hour Filter Testing

The hour range slider was tested to verify hourly footfall analysis.

Different time ranges were selected, including:

- 09:00 to 12:00
- 13:00 to 17:00
- Complete available hour range

The hourly chart, store-wise chart, KPI values, and filtered data table were checked after changing the selected hour range.

### 3.6 Charts and Visualization Testing

The dashboard visualizations were reviewed to ensure that they displayed the expected information.

The following charts were tested:

- Store-wise Footfall Chart
- Hourly Footfall Trend Chart

The charts were checked using different date, store, and hour selections. Their labels, headings, and displayed values were also reviewed.

### 3.7 Interactive Map Testing

The geographical map was tested to verify the display of store locations and their catchment areas.

The following checks were performed:

- Verified the visibility of store location markers.
- Checked the 500-metre catchment circles.
- Tested the map with single-store and multiple-store selections.
- Checked the popup information associated with store markers.
- Verified that store details were displayed correctly.

The map helped provide a geographical understanding of retail store locations and their surrounding catchment areas.

### 3.8 Business Insights Testing

The business insights section was tested to verify that useful information was displayed from the filtered footfall data.

The following insights were checked:

- Highest activity store.
- Lowest activity store.
- Busiest hour.
- Quietest hour.

The insights were reviewed after changing filter selections to check whether they reflected the available filtered data.

### 3.9 Business Recommendations Testing

The business recommendations section was reviewed to ensure that the recommendations table was displayed correctly.

The following points were checked:

- Availability of the recommendations section.
- Visibility of store-related information.
- Readability of suggested business actions.
- Correct loading of the recommendation data file.

The recommendations provide useful suggestions for understanding store performance and supporting retail planning decisions.

### 3.10 User Interface and Layout Testing

The overall dashboard interface was reviewed to improve readability and usability.

The following elements were checked:

- Dashboard title and section headings.
- KPI card alignment.
- Filter placement and readability.
- Chart display and labels.
- Map dimensions and visibility.
- Table formatting.
- Page scrolling and section arrangement.

The dashboard was reviewed from top to bottom to ensure that the content was properly displayed.

## 4. Testing Summary

| Testing Component | Result |
|---|---|
| Dashboard Initialization | Passed |
| KPI Cards | Passed |
| Date Filter | Passed |
| Store Filter | Passed |
| Hour Filter | Passed |
| Store-wise Chart | Passed |
| Hourly Chart | Passed |
| Interactive Map | Passed |
| 500m Catchment Circles | Passed |
| Business Insights | Passed |
| Business Recommendations | Passed |
| UI and Layout | Passed |
| Final Application Run | Passed |

## 5. Tools and Technologies Used

The following tools and technologies were used in the GeoPulse dashboard development and testing process:

- **Python:** Main programming language.
- **Streamlit:** Used to create the interactive dashboard.
- **Pandas:** Used for data loading, filtering, and analysis.
- **Plotly:** Used for interactive charts, where implemented.
- **Folium:** Used for geographical maps and store markers.
- **Streamlit-Folium:** Used to display interactive Folium maps in Streamlit.
- **Matplotlib:** Used for data visualization, where implemented.
- **Visual Studio Code / Google Colab:** Used for project development and execution.

## 6. Final Outcome

The Day 27 dashboard testing phase was completed successfully. The major dashboard components, including KPI cards, interactive filters, charts, geographical maps, business insights, and recommendations, were tested.

The dashboard was also restarted for final verification and ran successfully without errors during the final test.

This testing phase helped verify the overall functionality, data presentation, and usability of the GeoPulse dashboard.

## 7. Deliverables

The following deliverables were completed:

1. Tested Streamlit dashboard.
2. Verified KPI cards and dashboard filters.
3. Tested interactive charts and visualizations.
4. Verified store locations and 500-metre catchment circles.
5. Checked business insights and recommendations.
6. Reviewed dashboard layout and readability.
7. Completed final application testing.

## 8. Conclusion

Day 27 completed the dashboard testing and validation phase of the GeoPulse project. Through functional and visual testing, the dashboard was checked across different filter selections and data views.

The successful final execution confirmed that the major dashboard features were working as expected. The dashboard is now ready for the next phase of project documentation, final review, and presentation.

**Status: Day 27 – Completed Successfully.**
