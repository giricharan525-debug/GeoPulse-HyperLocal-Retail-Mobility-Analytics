# Day 12 – GPS Points to Store Catchment Area Mapping

## 1. Objective
The objective of Day 12 was to identify GPS records falling within the 500-metre catchment areas of individual stores using spatial analysis.

## 2. Datasets Used
- Cleaned GPS dataset from Day 9.
- store_catchment_500m.geojson from Day 11.

## 3. Tools and Technologies
- Python
- Pandas
- GeoPandas
- Shapely
- Google Colab

## 4. Methodology
- Loaded the cleaned GPS dataset and store catchment-area layer.
- Converted GPS latitude and longitude into geographic point geometries.
- Converted both datasets to EPSG:32643 (UTM Zone 43N).
- Performed a spatial join using GeoPandas.
- Identified GPS points inside individual 500-metre store catchment areas.
- Preserved multiple store matches for GPS points falling inside overlapping buffers.
- Separated matched and unmatched GPS records.
- Generated store-wise GPS matching summaries.

## 5. Output Files
- gps_store_mapping.csv
- unmatched_gps_records.csv
- store_mapping_summary.csv

## 6. Conclusion
Successfully performed spatial matching between GPS points and store catchment areas. The resulting dataset connects GPS activity records with corresponding stores and will be used for hourly footfall analysis and store-overlap analysis in subsequent project tasks.
