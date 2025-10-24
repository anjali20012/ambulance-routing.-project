import os
import osmnx as ox
import networkx as nx

# Configure OSMnx for newer versions (≥1.1)
ox.settings.log_console = True
ox.settings.use_cache = True
ox.settings.cache_folder = os.path.join(os.path.dirname(__file__), '..', 'cache')

# Folder where data will be saved
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')
os.makedirs(OUTPUT_DIR, exist_ok=True)

def download_and_save_graph(place_name="Colaba, Mumbai, India", fallback_radius=2000):
    """
    Downloads a driving street map for a place and saves it as GraphML and GeoJSON files.
    If the place cannot be geocoded to a polygon, uses a point + radius fallback.
    """
    print("Downloading road network for:", place_name)

    try:
        # Try downloading by place (Polygon/MultiPolygon)
        G = ox.graph_from_place(place_name, network_type='drive', simplify=True)
    except TypeError:
        # If place returns a Point, fallback to a central coordinate
        print(f"Warning: '{place_name}' could not be geocoded to a polygon. Using fallback center point.")
        # Coordinates for Colaba center
        fallback_coords = (18.9121, 72.8198)
        G = ox.graph_from_point(fallback_coords, dist=fallback_radius, network_type='drive', simplify=True)

    print("Number of nodes:", len(G.nodes))
    print("Number of edges:", len(G.edges))

    # Save files
    graphml_path = os.path.join(OUTPUT_DIR, "graph.graphml")
    geojson_path = os.path.join(OUTPUT_DIR, "edges.geojson")

    ox.save_graphml(G, graphml_path)
    edges = ox.graph_to_gdfs(G, nodes=False, edges=True)
    edges.to_file(geojson_path, driver="GeoJSON")

    print("Saved GraphML to:", graphml_path)
    print("Saved GeoJSON to:", geojson_path)

    # Simple Dijkstra test
    nodes = list(G.nodes)
    if len(nodes) >= 2:
        u, v = nodes[0], nodes[1]
        try:
            dist = nx.shortest_path_length(G, u, v, weight='length')
            print(f"Shortest path between node {u} and node {v} = {dist:.2f} meters")
        except Exception as e:
            print("Test path failed:", e)

if __name__ == "__main__":
    download_and_save_graph()
