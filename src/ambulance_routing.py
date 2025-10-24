import networkx as nx
import geopandas as gpd
from shapely.geometry import Point
import folium
import math
import json
import webbrowser
import os

# -------------------------
# 1️⃣ Load the street network
# -------------------------
G = nx.read_graphml("../data/graph.graphml")

# Ensure edge lengths and travel time
for u, v, data in G.edges(data=True):
    data['length'] = float(data.get('length', 1))
    if 'maxspeed' in data:
        try:
            speed_kmh = float(str(data['maxspeed']).split(";")[0])
            data['travel_time'] = data['length'] / (speed_kmh * 1000 / 3600)
        except:
            data['travel_time'] = data['length'] / (30 * 1000 / 3600)
    else:
        data['travel_time'] = data['length'] / (30 * 1000 / 3600)

# -------------------------
# 2️⃣ Load hospitals
# -------------------------
hospitals_gdf = gpd.read_file("../data/hospitals.geojson")

# -------------------------
# 3️⃣ Input multiple ambulances
# -------------------------
ambulances = []
n = int(input("Enter number of ambulances: "))
for i in range(n):
    lon = float(input(f"Enter longitude for ambulance {i+1}: "))
    lat = float(input(f"Enter latitude for ambulance {i+1}: "))
    ambulances.append(Point(lon, lat))

# -------------------------
# 4️⃣ Function to find nearest node
# -------------------------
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

# -------------------------
# 5️⃣ Calculate routes for each ambulance
# -------------------------
routes = []

for idx, amb_loc in enumerate(ambulances):
    ambulance_node = nearest_node(G, amb_loc)
    
    shortest_distance = float('inf')
    shortest_time = float('inf')
    nearest_hospital = None
    shortest_path = []
    
    for _, row in hospitals_gdf.iterrows():
        hospital_node = nearest_node(G, row.geometry)
        try:
            path = nx.dijkstra_path(G, ambulance_node, hospital_node, weight='length')
            distance = nx.dijkstra_path_length(G, ambulance_node, hospital_node, weight='length')
            travel_time = nx.dijkstra_path_length(G, ambulance_node, hospital_node, weight='travel_time')
            
            if distance < shortest_distance:
                shortest_distance = distance
                shortest_time = travel_time
                nearest_hospital = row['name']
                shortest_path = path
        except (nx.NetworkXNoPath, nx.NodeNotFound, KeyError):
            continue
    
    routes.append({
        "ambulance_index": idx+1,
        "ambulance_location": amb_loc,
        "nearest_hospital": nearest_hospital,
        "distance": shortest_distance,
        "travel_time": shortest_time,
        "path": shortest_path
    })

# -------------------------
# 6️⃣ Visualize all routes on map
# -------------------------
m = folium.Map(location=[ambulances[0].y, ambulances[0].x], zoom_start=15)

# Colors for routes
colors = ['green', 'blue', 'purple', 'orange', 'darkred', 'cadetblue', 'darkgreen', 'pink']

# Add hospital markers
for _, row in hospitals_gdf.iterrows():
    folium.Marker(
        [row.geometry.y, row.geometry.x],
        popup=row['name'],
        icon=folium.Icon(color='red', icon='plus-sign')
    ).add_to(m)

# Add ambulance markers and routes
for idx, route in enumerate(routes):
    amb_loc = route['ambulance_location']
    
    popup_text = (
        f"Ambulance {route['ambulance_index']}<br>"
        f"Nearest Hospital: {route['nearest_hospital']}<br>"
        f"Distance: {route['distance']:.2f} meters<br>"
        f"Estimated Travel Time: {route['travel_time']/60:.2f} minutes"
    )
    
    # Marker with popup
    marker = folium.Marker(
        [amb_loc.y, amb_loc.x],
        popup=popup_text,
        icon=folium.Icon(color='blue', icon='ambulance', prefix='fa')
    )
    marker.add_to(m)
    
    # Auto-open popup using Javascript
    folium.map.Marker(
        [amb_loc.y, amb_loc.x],
        icon=folium.Icon(color='blue')
    ).add_to(m).add_child(folium.Popup(popup_text, max_width=300, show=True))
    
    # PolyLine for route
    path_coords = [(float(G.nodes[n]['y']), float(G.nodes[n]['x'])) for n in route['path']]
    if path_coords:
        folium.PolyLine(
            path_coords,
            color=colors[idx % len(colors)],
            weight=5,
            opacity=0.7,
            tooltip=popup_text
        ).add_to(m)

# -------------------------
# 7️⃣ Save map and open in browser
# -------------------------
html_path = "../ambulance_route.html"
m.save(html_path)
abs_path = os.path.abspath(html_path)
webbrowser.open(f"file://{abs_path}")

print("\nAll ambulance routes have been calculated and visualized on the map.")
print(f"The map has been opened in your default browser: {abs_path}\n")

# -------------------------
# 8️⃣ Print summary in terminal
# -------------------------
for route in routes:
    print(f"\nAmbulance {route['ambulance_index']}:")
    print(f"  Nearest hospital: {route['nearest_hospital']}")
    print(f"  Distance: {route['distance']:.2f} meters")
    print(f"  Estimated travel time: {route['travel_time']/60:.2f} minutes")
    print("  Route coordinates:")
    for n in route['path']:
        try:
            lat = float(G.nodes[n]['y'])
            lon = float(G.nodes[n]['x'])
            print(f"    ({lat}, {lon})")
        except KeyError:
            continue

# -------------------------
# 9️⃣ Save routes to JSON
# -------------------------
with open("../ambulance_routes.json", "w") as f:
    json.dump(routes, f, default=str, indent=2)
