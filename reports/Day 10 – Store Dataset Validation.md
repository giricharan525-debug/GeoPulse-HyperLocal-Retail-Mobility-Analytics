# Day 10 – Store Dataset Validation

**1. Objective**

The objective was to validate the Delhi store dataset by checking duplicate Store_ID values, missing store names, invalid geographical coordinates, and inconsistent store-area labels.

**2. Tasks Performed**

- Loaded the store dataset using Pandas.
- Checked dataset dimensions and column information.
- Identified duplicate Store_ID values.
- Checked missing and blank Store_Name values.
- Validated latitude and longitude coordinates.
- Checked inconsistent Store_Area labels.
- Standardized text values.
- Saved the final validated dataset.

**3. Dataset Summary**

- Total Records: 150
- Total Columns: 5
- Duplicate Store IDs: 0
- Missing Store Names: 0
- Invalid Coordinates: 0
- Missing Store Areas: 0

**4. Conclusion**

The store dataset was successfully validated. No major data-quality issues were found. The final dataset was saved as `validated_store_locations.csv` for further analysis and integration with GPS data.
