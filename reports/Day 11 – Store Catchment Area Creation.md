# Day 11 – Store Catchment Area Creation

## 1. Objective
The objective of Day 11 was to create a 500-metre catchment area around each store using geospatial buffer analysis.

## 2. Dataset Used
Input dataset: `validated_store_locations.csv`

The dataset contained 150 validated store locations with Store_ID, Store_Name, Store_Latitude, Store_Longitude and Store_Area.

## 3. Methodology
- Loaded the validated store dataset using Pandas.
- Converted latitude and longitude coordinates into geographic point geometries.
- Used EPSG:4326 as the original coordinate reference system.
- Reprojected the points to EPSG:32643 (WGS 84 / UTM Zone 43N).
- Created a 500-metre circular buffer around each store using GeoPandas.
- Preserved individual store identities and overlapping buffer areas.
- Exported the buffer layer in GeoJSON format.

## 4. Output
- `store_catchment_500m.geojson`
- `store_catchment_500m_summary.csv`

## 5. Conclusion
Successfully created 500-metre catchment areas around the store locations using a projected coordinate reference system. The resulting geographic layer will be used in Day 12 to identify GPS records falling within store catchment areas.
