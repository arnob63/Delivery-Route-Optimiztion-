"""
ui/map_view.py
--------------
Interactive Folium Map Visualization

WHAT THIS MODULE DOES:
  Converts our 2D grid cities (0..100, 0..100) into latitude/longitude
  coordinates and draws an interactive Folium map showing:
    - Each delivery stop as a marker (Depot/Start in green, others in blue)
    - The optimized round-trip route as a connected red line
"""

import folium


def grid_to_latlon(cities, center_lat=23.8103, center_lon=90.4125, grid_size=100.0, span=0.08):
    """
    Convert 2D (x, y) grid coordinates into (latitude, longitude) pairs
    centered around a real-world location (default: Dhaka).

    Parameters:
        cities (list):       list of (x, y) tuples in [0, grid_size]
        center_lat (float):  center latitude
        center_lon (float):  center longitude
        grid_size (float):   width/height of the original grid
        span (float):        total lat/lon span in degrees

    Returns:
        list of (lat, lon) tuples
    """
    coords = []
    half_grid = grid_size / 2.0
    for x, y in cities:
        lat = center_lat + ((y - half_grid) / grid_size) * span
        lon = center_lon + ((x - half_grid) / grid_size) * span
        coords.append((lat, lon))
    return coords


def build_route_map(cities, route, algorithm_name="Optimized Route"):
    """
    Create a Folium Map displaying all cities and the round-trip TSP route.

    Parameters:
        cities (list):         list of (x, y) coordinates
        route (list):          ordered list of city indices
        algorithm_name (str):  label shown in the depot popup

    Returns:
        folium.Map
    """
    latlon_cities = grid_to_latlon(cities)

    # Center the map on the average coordinate
    avg_lat = sum(c[0] for c in latlon_cities) / len(latlon_cities)
    avg_lon = sum(c[1] for c in latlon_cities) / len(latlon_cities)

    route_map = folium.Map(location=[avg_lat, avg_lon], zoom_start=13)

    # Build the round-trip coordinate list (ending back at route[0])
    tour_coords = [latlon_cities[city_idx] for city_idx in route]
    tour_coords.append(latlon_cities[route[0]])

    # Draw the route line
    folium.PolyLine(
        locations=tour_coords,
        color="crimson",
        weight=3.5,
        opacity=0.85,
        tooltip=f"{algorithm_name} Tour",
    ).add_to(route_map)

    # Place markers for each stop in visit order
    for stop_order, city_idx in enumerate(route):
        lat, lon = latlon_cities[city_idx]
        is_depot = stop_order == 0
        color = "green" if is_depot else "blue"
        label = (
            f"Depot / Start (City {city_idx}) — {algorithm_name}"
            if is_depot
            else f"Stop #{stop_order} (City {city_idx})"
        )

        folium.Marker(
            location=[lat, lon],
            popup=label,
            tooltip=label,
            icon=folium.Icon(color=color, icon="flag" if is_depot else "info-sign"),
        ).add_to(route_map)

    return route_map
