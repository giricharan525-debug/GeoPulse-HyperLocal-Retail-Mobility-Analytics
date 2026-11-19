# Day 9 – GPS Data Cleaning

## 1. Objective
The objective of Day 9 was to clean and prepare the Delhi GPS dataset for further analysis. The task involved handling missing values, removing duplicate records, validating GPS coordinates, standardizing timestamps, and generating Date and Hour columns.

## 2. Tasks Performed

### 1. Dataset Loading
- Loaded the Delhi GPS dataset using Pandas.
- Checked dataset dimensions and column information.
- Inspected the first few records.

### 2. Missing Value Handling
- Checked missing values in all columns.
- Identified records with missing essential GPS information.
- Removed records with missing DeviceID, Latitude, Longitude, or Timestamp where necessary.

### 3. Data Type Conversion
- Converted Latitude and Longitude columns into numeric format.
- Converted Timestamp into a standard datetime format.
- Handled invalid conversion values.

### 4. Duplicate Removal
- Identified exact duplicate records.
- Removed duplicate rows to maintain data consistency.

### 5. GPS Coordinate Validation
Checked geographical coordinate ranges:

- Latitude: -90 to +90
- Longitude: -180 to +180

Records containing invalid coordinates were removed.

### 6. Timestamp Standardization
- Converted timestamps into a consistent datetime format.
- Removed records containing invalid timestamps.
- Ensured timestamp values were suitable for time-based analysis.

### 7. Date and Hour Extraction
Created two additional columns:

- **Date:** Extracted the date from the Timestamp column.
- **Hour:** Extracted the hour from the Timestamp column.

## 3. Tools and Technologies Used

- Python
- Google Colab
- Pandas
- NumPy

## 4. Dataset Quality Summary

The initial dataset contained:

| Parameter | Result |
|---|---:|
| Total Records | 60,000 |
| Total Columns | 6 |
| Missing Values | 0 |
| Duplicate Records | 0 |
| Invalid Coordinates | 0 |
| Invalid Timestamps | 0 |

The dataset passed the initial quality checks. No unnecessary records were removed.

## 5. Deliverables

The following files were prepared:

1. `cleaned_delhi_gps_data.csv` – Cleaned GPS dataset.
2. `Day9_GPS_Data_Cleaning.ipynb` – Jupyter Notebook containing the complete Python code and data-cleaning steps.

## 6. Outcome

Successfully completed the Day 9 GPS data cleaning task. The dataset was checked for data quality, coordinate validity, duplicate records, and timestamp consistency.

The cleaned dataset is ready for further Exploratory Data Analysis (EDA) and visualization.

## 7. Conclusion

Data cleaning is an important step in GPS data analysis because it improves data quality and reliability. This task helped prepare the GPS dataset for accurate geographical and time-based analysis.

**Status: Day 9 Task Completed.**
