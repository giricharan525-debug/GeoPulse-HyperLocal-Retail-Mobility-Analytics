# Jupyter Notebooks

This folder contains Google Colab notebooks used for developing the GeoPulse project.

## Available Notebook

### GeoPulse_Store_Dataset.ipynb

This notebook contains the Day 2 dataset planning and generation process for the GeoPulse project.

### Tasks Performed

1. Imported Python libraries (Pandas, NumPy, and Datetime).
2. Defined three retail study areas in Delhi:
   - Connaught Place
   - Karol Bagh
   - Lajpat Nagar
3. Defined the study period from 1 January 2025 to 30 January 2025.
4. Configured 100 GPS devices and 60,000 expected GPS records.
5. Created a synthetic retail store dataset containing 150 records.
6. Generated a synthetic GPS mobility dataset containing 60,000 records.
7. Performed initial dataset inspection.
8. Validated dataset columns, records, and missing values.
9. Generated a final dataset summary.
10. Exported both datasets into CSV files.

## Dataset Information

### GPS Mobility Dataset
File: `delhi_gps_data.csv`

Columns:
- DeviceID
- Latitude
- Longitude
- Timestamp
- Date
- Hour

Expected Records: 60,000

### Retail Store Dataset
File: `delhi_store_data.csv`

Columns:
- Store_ID
- Store_Name
- Store_Latitude
- Store_Longitude
- Store_Area

Expected Records: 150

## Tools and Libraries

- Python
- Google Colab
- Pandas
- NumPy
- Datetime

## Study Location

Delhi, India

Study Areas:
- Connaught Place
- Karol Bagh
- Lajpat Nagar

## Data Source

Both datasets are generated using Python.

GPS mobility records and store coordinates are synthetic and created for academic and analytical purposes. They do not represent actual customer movements or verified store locations.

## Next Steps

- Data Cleaning
- Data Preprocessing
- Geospatial Analysis
- Exploratory Data Analysis (EDA)
- Data Visualization
