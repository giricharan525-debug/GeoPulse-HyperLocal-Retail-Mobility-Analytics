# Day 13 — Hourly Footfall Analysis

**Project Name:** GeoPulse – Hyper-Local Retail Mobility Analytics

## 1. Objective

The objective of Day 13 was to calculate hourly footfall using GPS mobility data. The analysis focuses on counting unique devices recorded during each hour to understand hourly movement patterns.

## 2. Dataset Used

The cleaned GPS dataset was used for this analysis.

The following columns were used:

- DeviceID
- Latitude
- Longitude
- Timestamp
- Date
- Hour

## 3. Tasks Performed

1. Imported the required Python libraries using Pandas and NumPy.
2. Uploaded and loaded the cleaned GPS dataset into Google Colab.
3. Checked the available dataset columns.
4. Handled missing values in the required columns.
5. Converted the Hour column into numeric format.
6. Removed invalid hourly values outside the 0–23 range.
7. Grouped the GPS records by Date and Hour.
8. Counted unique DeviceID values using the `nunique()` function.
9. Sorted the hourly footfall summary.
10. Exported the final results into a CSV file.

## 4. Methodology

The Pandas `groupby()` function was used to group GPS records by Date and Hour.

The `nunique()` function was applied to count unique devices for each hour.

This method ensures that multiple GPS records from the same device within an hour are counted as one unique device.

## 5. Output Generated

**File Name:** `GeoPulse_Day13_Hourly_Footfall.csv`

The final summary table contains:

| Column | Description |
|---|---|
| Date | Date of GPS activity |
| Hour | Hour of activity (0–23) |
| Unique_Devices | Number of unique devices recorded |

## 6. Outcome

- Successfully calculated hourly unique device counts.
- Generated an hourly footfall summary table.
- Identified hourly variations in device activity.
- Exported the analysis results into CSV format.

## 7. Tools and Technologies

- Python
- Google Colab
- Pandas
- NumPy
- CSV

## 8. Conclusion

Day 13 successfully completed the overall hourly footfall analysis using cleaned GPS mobility data. The generated summary provides insights into device activity across different hours and can support further analysis of customer movement patterns in the GeoPulse project.
