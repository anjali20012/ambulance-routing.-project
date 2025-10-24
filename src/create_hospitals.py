import geopandas as gpd
from shapely.geometry import Point
import os

# Ensure the data folder exists
data_folder = os.path.join(os.path.dirname(__file__), "../data")
os.makedirs(data_folder, exist_ok=True)

# Define some sample hospitals
hospital_data = {
    "name": ["Hospital A", "Hospital B", "Hospital C"],
    "geometry": [
        Point(-122.42, 37.77),
        Point(-122.45, 37.75),
        Point(-122.48, 37.76)
    ]
}

# Create GeoDataFrame
hospitals_gdf = gpd.GeoDataFrame(hospital_data, crs="EPSG:4326")

# Save to hospitals.geojson inside the data folder
output_file = os.path.join(data_folder, "hospitals.geojson")
hospitals_gdf.to_file(output_file, driver="GeoJSON")

print(f"hospitals.geojson created successfully at {output_file}")

