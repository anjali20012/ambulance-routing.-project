import networkx as nx
import geopandas as gpd
import folium
from shapely.geometry import Point

# --- 1. Load the street network graph ---
G = nx.read_graphml("../data/graph.graphml")

# --- Convert edge 'length' to float if necessary ---
for u, v, data in G.edges(data=True):
    if 'length' in data:
        data['length'] = float(data['length'])
    else:
        # If length is missing, compute Euclidean distance
        try:
            x1, y1 = float(G.nodes[u]['x']), float(G.nodes[u]['y'])
            x2, y2 = float(G.nodes[v]['x']), float(G.nodes[v]['y'])
            data['length'] = ((x2 - x1)**2 + (y2 - y1)**2) ** 0.5
        except KeyError:
            data['length'] = 1  # fallback

# --- 2. Load hospital locations ---
hospitals_gdf = gpd.read_file("../data/hospitals.geojson")

# --- 3. Ask user for ambulance coordinates ---
try:
    lon = float(input("Enter ambulance longitude: "))
    lat = float(input("Enter ambulance latitude: "))
except ValueError:
    print("Invalid input. Using default location.")
    lon, lat = -122.43, 37.76

ambulance_location = Point(lon, lat)

# --- 4. Find the nearest graph node to the ambulance ---
def nearest_node(G, point):
    min_dist = float('inf')
    nearest = None
    for node, data in G.nodes(data=True):
        try:
            node_point = Point(float(data['x']), float(data['y']))
            dist = point.distance(node_point)
            if dist < min_dist:
                min_dist = dist
                nearest = node
        except KeyError:
            continue
    return nearest

ambulance_node = nearest_node(G, ambulance_location)

# --- 5. Find nearest hospital nodes ---
hospital_nodes = []
for _, row in hospitals_gdf.iterrows():
    hospital_node = nearest_node(G, row.geometry)
    if hospital_node is not None:
        hospital_nodes.append((row['name'], hospital_node))

# --- 6. Find the hospital with shortest path ---
shortest_distance = float('inf')
nearest_hospital = None
shortest_path = []

for name, h_node in hospital_nodes:
    try:
        path = nx.dijkstra_path(G, ambulance_node, h_node, weight='length')
        path_length = nx.dijkstra_path_length(G, ambulance_node, h_node, weight='length')
        if path_length < shortest_distance:
            shortest_distance = path_length
            nearest_hospital = name
            shortest_path = path
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        continue

print(f"Nearest hospital: {nearest_hospital}, distance: {shortest_distance}")

# --- 7. Visualize the route on a Folium map ---
path_coords = []
for n in shortest_path:
    try:
        lat_node = float(G.nodes[n]['y'])
        lon_node = float(G.nodes[n]['x'])
        path_coords.append((lat_node, lon_node))
    except KeyError:
        continue

m = folium.Map(location=[ambulance_location.y, ambulance_location.x], zoom_start=14)

# Ambulance marker
folium.Marker(
    [ambulance_location.y, ambulance_location.x],
    popup="Ambulance",
    icon=folium.Icon(color='blue')
).add_to(m)

# Hospital markers
for _, row in hospitals_gdf.iterrows():
    folium.Marker(
        [row.geometry.y, row.geometry.x],
        popup=row['name'],
        icon=folium.Icon(color='red', icon='plus-sign')
    ).add_to(m)

# Route line
if path_coords:
    folium.PolyLine(path_coords, color="green", weight=5, opacity=0.7).add_to(m)

# Save map
m.save("../ambulance_route.html")
print("Map saved as ambulance_route.html in project folder")
