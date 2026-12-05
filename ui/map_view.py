"""
ui/map_view.py
--------------
Interactive Folium Map Visualization for Sylhet City
"""

import folium

# 30 real delivery areas/landmarks in Sylhet City
SYLHET_AREAS = [
    "Zindabazar", "Amberkhana", "Chowhatta", "Bondor Bazar", "Rikabibazar",
    "Subhanighat", "Shahjalal Upashahar", "Tilagarh", "Shibganj", "Mirabazar",
    "Kumarpara", "Nayasharak", "Dargah Gate", "Modina Market", "Akhalia",
    "SUST Gate", "Pathantula", "Bagbari", "Lamabazar", "Taltola",
    "Kazirbazar", "Sheikhghat", "Mejortila", "Kadamtali", "Humayun Rashid Chattar",
    "South Surma", "Mendibag", "Naiorpul", "Darshan Deuri", "Kazitula",
]

ALGO_COLORS = {
    "Hill Climbing": "#2563eb",        # Blue
    "Simulated Annealing": "#ea580c",  # Orange
    "Genetic Algorithm": "#16a34a",    # Green
}


def grid_to_latlon(cities, center_lat=24.8949, center_lon=91.8687, grid_size=100.0, span=0.05):
    """
    Convert 2D (x, y) grid coordinates into (latitude, longitude) pairs
    centered around Sylhet City (24.8949° N, 91.8687° E).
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
    Create a Folium Map displaying numbered stops (1, 2, 3...) in visit
    order and the round-trip route in the algorithm's signature color.
    """
    latlon_cities = grid_to_latlon(cities)

    avg_lat = sum(c[0] for c in latlon_cities) / len(latlon_cities)
    avg_lon = sum(c[1] for c in latlon_cities) / len(latlon_cities)

    route_map = folium.Map(location=[avg_lat, avg_lon], zoom_start=13)

    # Closed tour coordinates: Stop 1 -> Stop 2 -> ... -> Stop 1
    tour_coords = [latlon_cities[city_idx] for city_idx in route]
    tour_coords.append(latlon_cities[route[0]])

    line_color = ALGO_COLORS.get(algorithm_name, "crimson")

    folium.PolyLine(
        locations=tour_coords,
        color=line_color,
        weight=4,
        opacity=0.85,
        tooltip=f"{algorithm_name} Delivery Route",
    ).add_to(route_map)

    # Numbered markers (1, 2, 3...) in visit order
    for stop_order, city_idx in enumerate(route):
        stop_number = stop_order + 1
        lat, lon = latlon_cities[city_idx]
        is_depot = stop_order == 0
        badge_bg = "#15803d" if is_depot else "#1d4ed8"
        area_name = SYLHET_AREAS[city_idx] if city_idx < len(SYLHET_AREAS) else f"Stop {city_idx}"
        label = (
            f"Stop {stop_number} (Start/Depot): {area_name} — {algorithm_name}"
            if is_depot
            else f"Stop {stop_number}: {area_name}"
        )

        icon_html = (
            f'<div style="background-color:{badge_bg};color:white;border:2px solid white;'
            f'border-radius:50%;width:26px;height:26px;line-height:22px;text-align:center;'
            f'font-weight:bold;font-size:12px;box-shadow:0 1px 4px rgba(0,0,0,0.4);">'
            f'{stop_number}</div>'
        )

        folium.Marker(
            location=[lat, lon],
            popup=label,
            tooltip=label,
            icon=folium.DivIcon(
                html=icon_html,
                icon_size=(26, 26),
                icon_anchor=(13, 13),
            ),
        ).add_to(route_map)

    return route_map
