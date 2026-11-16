# Day 6 – Initial Data Exploration

**Project Name:** GeoPulse – Geospatial GPS and Store Location Analysis

**Day:** 6

## 1. Objective

The objective of Day 6 was to explore both raw datasets using Python and Pandas. The purpose was to understand the dataset structure, column names, data types, sample records, date range, geographical coordinates and identify possible data quality issues.

## 2. Datasets Used

Two CSV datasets were used:

1. **delhi_gps_data.csv**
   - Total Records: 60,000
   - Total Columns: 6

2. **delhi_store_data.csv**
   - Total Records: 150
   - Total Columns: 5

## 3. Activities Performed

The following activities were completed:

- Loaded both CSV files using Pandas.
- Checked dataset shape and column names.
- Examined data types.
- Displayed the first five records.
- Checked the GPS timestamp range.
- Examined latitude and longitude ranges.
- Generated descriptive statistics.
- Checked missing values and duplicate records.
- Identified invalid geographical coordinates.
- Verified Date and Hour consistency.

## 4. Key Findings

- GPS dataset contains 60,000 records and 6 columns.
- Store dataset contains 150 records and 5 columns.
- GPS data covers 1 January 2025 to 30 January 2025.
- GPS latitude ranges from 28.565771 to 28.653895.
- GPS longitude ranges from 77.188928 to 77.245101.
- Store coordinates were also found within valid geographical limits.
- Both datasets contain zero missing values.
- No duplicate records were identified.
- No invalid coordinates were found.
- No Date or Hour mismatches were detected.

## 5. Data Quality Assessment

Both datasets were examined for completeness, duplicate records, coordinate validity and timestamp consistency.

The initial exploration did not identify any missing values, duplicate rows or invalid coordinates.

## 6. Conclusion

Day 6 data exploration was successfully completed. Both datasets were loaded and examined using Python and Pandas. The initial findings indicate that the datasets have complete records, valid geographical coordinates and consistent date and hour information.

These findings will be useful for the next stage of the GeoPulse project, which involves data cleaning and preparation for geospatial analysis.

## 7. Tools Used

- Python
- Google Colab
- Pandas
- NumPy
