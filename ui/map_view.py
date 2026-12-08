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


# ── Interactive map for the synthetic 10 km x 10 km CSV dataset ───────────
# The synthetic (x_km, y_km) points are laid over a real base map only so the
# route can be shown on an interactive map. 1 km on the grid = 1 km on the map,
# so the drawn straight lines have the same length the algorithms use.
KM_GRID_ORIGIN = (24.8949, 91.8687)   # lat/lon placed at grid point (5 km, 5 km)
KM_GRID_CENTER = (5.0, 5.0)


def km_grid_to_latlon(cities, origin=KM_GRID_ORIGIN, center=KM_GRID_CENTER):
    """Convert (x_km, y_km) points into (lat, lon) using a flat-earth offset."""
    import math
    lat0, lon0 = origin
    km_per_deg_lat = 110.574
    km_per_deg_lon = 111.320 * math.cos(math.radians(lat0))
    coords = []
    for x, y in cities:
        lat = lat0 + (y - center[1]) / km_per_deg_lat
        lon = lon0 + (x - center[0]) / km_per_deg_lon
        coords.append((float(lat), float(lon)))
    return coords


def build_km_route_map(cities, names, route, algorithm_name, total_distance=None,
                       dist_matrix=None, height_zoom=13):
    """
    Interactive Folium map of one algorithm's ACTUAL route.

    - route must start with the warehouse (use rotate_route_to_warehouse first)
    - Warehouse = dark square "W" marker
    - Customers = circles numbered by VISIT ORDER (1, 2, 3...)
    - Route line in the algorithm colour, closed back to the warehouse,
      with animated dashes showing the driving direction
    """
    from folium.plugins import AntPath

    latlon = km_grid_to_latlon(cities)
    color = ALGO_COLORS.get(algorithm_name, "#dc2626")

    lats = [c[0] for c in latlon]
    lons = [c[1] for c in latlon]
    route_map = folium.Map(
        location=[sum(lats) / len(lats), sum(lons) / len(lons)],
        zoom_start=height_zoom,
        tiles="OpenStreetMap",
        control_scale=True,
    )
    route_map.fit_bounds([[min(lats), min(lons)], [max(lats), max(lons)]], padding=(20, 20))

    closed = list(route) + [route[0]]
    path = [latlon[i] for i in closed]
    dist_label = f" — {total_distance:.2f} km (straight-line)" if total_distance is not None else ""
    folium.PolyLine(path, color=color, weight=5, opacity=0.35).add_to(route_map)
    AntPath(
        path, color=color, weight=4, opacity=0.95, delay=1200, dash_array=[12, 18],
        tooltip=f"{algorithm_name} route{dist_label}",
    ).add_to(route_map)

    # Customers numbered by visit order
    cumulative = 0.0
    for visit_num in range(1, len(route)):
        prev_idx, idx = route[visit_num - 1], route[visit_num]
        lat, lon = latlon[idx]
        name = names[idx]
        x, y = cities[idx]
        leg_txt = ""
        if dist_matrix is not None:
            leg = dist_matrix[prev_idx][idx]
            cumulative += leg
            leg_txt = f"<br>Leg from {names[prev_idx]}: {leg:.2f} km<br>Distance so far: {cumulative:.2f} km"
        popup = f"<b>Stop {visit_num}: {name}</b><br>Position: ({x:.2f} km, {y:.2f} km){leg_txt}"
        icon_html = (
            f'<div style="background:{color};color:#fff;border:2px solid #fff;border-radius:50%;'
            f'width:28px;height:28px;line-height:24px;text-align:center;font-weight:700;'
            f'font-size:13px;box-shadow:0 1px 4px rgba(0,0,0,.45);">{visit_num}</div>'
        )
        folium.Marker(
            [lat, lon],
            tooltip=f"Stop {visit_num}: {name}",
            popup=folium.Popup(popup, max_width=260),
            icon=folium.DivIcon(html=icon_html, icon_size=(28, 28), icon_anchor=(14, 14)),
        ).add_to(route_map)

    # Warehouse on top
    w = route[0]
    wlat, wlon = latlon[w]
    wh_html = (
        '<div style="background:#1e3a8a;color:#fff;border:2px solid #fff;border-radius:4px;'
        'width:34px;height:34px;line-height:30px;text-align:center;font-weight:800;font-size:15px;'
        'box-shadow:0 1px 5px rgba(0,0,0,.5);">W</div>'
    )
    folium.Marker(
        [wlat, wlon],
        tooltip=f"{names[w]} (start and end)",
        popup=folium.Popup(
            f"<b>{names[w]}</b><br>Start and end of the route<br>{algorithm_name}{dist_label}",
            max_width=260,
        ),
        icon=folium.DivIcon(html=wh_html, icon_size=(34, 34), icon_anchor=(17, 17)),
        z_index_offset=1000,
    ).add_to(route_map)

    return route_map


# ── Road-following delivery map (latitude / longitude dataset) ────────────
from branca.element import MacroElement
from jinja2 import Template


class _LockViewToArea(MacroElement):
    """
    After the map has fitted itself to the customers, lock the zoom-out limit and
    the drag area to that view. Zooming in still works normally.
    """
    _template = Template("""
        {% macro script(this, kwargs) %}
        (function(map) {
            setTimeout(function() {
                map.setMinZoom(map.getZoom());
                map.setMaxBounds(map.getBounds().pad(0.08));
                map.options.maxBoundsViscosity = 0.9;
            }, 1500);
        })({{ this._parent.get_name() }});
        {% endmacro %}
    """)

WAREHOUSE_COLOR = "#0f172a"


def _legend_html(route_color, algorithm_name, straight_line, other_routes=None, connections=False):
    route_label = ("Straight-line legs (NOT roads)" if straight_line
                   else f"Road route — {algorithm_name}") if algorithm_name else None
    dash = "border-top:3px dashed" if straight_line else "border-top:5px solid"
    route_row = (
        f'<div style="display:flex;align-items:center;gap:8px;margin-top:6px;">'
        f'<span style="display:inline-block;width:26px;{dash} {route_color};"></span>{route_label}</div>'
        if route_label else ""
    )
    for name, (_geo, km) in (other_routes or {}).items():
        if name != algorithm_name:
            route_row += (f'<div style="display:flex;align-items:center;gap:8px;margin-top:6px;">'
                          f'<span style="display:inline-block;width:26px;border-top:4px dashed '
                          f'{ALGO_COLORS.get(name, "#64748b")};"></span>{name} ({km:.2f} km)</div>')
    if connections:
        route_row += ('<div style="display:flex;align-items:center;gap:8px;margin-top:6px;">'
                      '<span style="display:inline-block;width:26px;border-top:3px solid #94a3b8;"></span>'
                      'All possible road connections</div>')
    return f"""
    <div style="position:fixed;bottom:22px;left:22px;z-index:9999;background:rgba(255,255,255,.96);
                border:1px solid #cbd5e1;border-radius:10px;padding:10px 14px;font:13px/1.35 sans-serif;
                color:#0f172a;box-shadow:0 2px 8px rgba(0,0,0,.15);">
      <div style="font-weight:700;margin-bottom:6px;">Map legend</div>
      <div style="display:flex;align-items:center;gap:8px;">
        <span style="display:inline-block;width:18px;height:18px;background:{WAREHOUSE_COLOR};border-radius:4px;
                     color:#fff;font-size:11px;text-align:center;line-height:18px;">W</span>Warehouse (start &amp; end)</div>
      <div style="display:flex;align-items:center;gap:8px;margin-top:6px;">
        <span style="display:inline-block;width:18px;height:18px;background:{route_color if algorithm_name else '#64748b'};
                     border-radius:50%;color:#fff;font-size:11px;text-align:center;line-height:18px;">1</span>
        {'Customer (number = stop order)' if algorithm_name else 'Customer (not yet routed)'}</div>
      {route_row}
    </div>"""


def add_direction_arrows(line, color, route_map, size=17):
    """
    Put small arrowheads (▶) along a route line, pointing the way the truck drives:
    Warehouse -> stop 1 -> stop 2 -> ... -> Warehouse. They are static (no animation).
    Uses folium's built-in PolyLineTextPath plugin, so no new dependency.
    """
    from folium.plugins import PolyLineTextPath
    PolyLineTextPath(
        line, "        ▶        ", repeat=True, offset=size // 3 + 1,
        attributes={"fill": color, "font-weight": "bold", "font-size": str(size),
                    "stroke": "#ffffff", "stroke-width": "1"},
    ).add_to(route_map)


def build_road_route_map(locations, route=None, geometry=None, algorithm_name=None,
                         total_km=None, straight_line=False, other_routes=None,
                         connections=None):
    """
    Interactive delivery map.

    locations      list of {"name","type","lat","lon"} (warehouse first)
    route          visiting order as indices, starting with the warehouse (0);
                   None = just show the stops before any algorithm has run
    geometry       list of (lat, lon) points along the streets from OSRM
    straight_line  True only in the clearly-labelled backup mode
    other_routes   optional {algorithm name: (geometry, km)} drawn underneath in
                   their own colours ("All algorithms" view)
    connections    optional list of road geometries between every pair of stops
                   ("All possible connections" view)
    """
    color = ALGO_COLORS.get(algorithm_name, "#2563eb")
    points = [(loc["lat"], loc["lon"]) for loc in locations]
    route_map = folium.Map(location=points[0], zoom_start=14, tiles="OpenStreetMap",
                           control_scale=True, max_zoom=18, scroll_wheel_zoom=True,
                           zoom_snap=0.25, zoom_delta=0.5)

    # All possible road connections between stops (thin grey network)
    for geo in connections or []:
        folium.PolyLine(geo, color="#334155", weight=3.5, opacity=0.6).add_to(route_map)

    # Other algorithms' routes, underneath the selected one
    for name, (geo, km) in (other_routes or {}).items():
        if name == algorithm_name or not geo:
            continue
        other_line = folium.PolyLine(geo, color=ALGO_COLORS.get(name, "#64748b"), weight=5, opacity=0.75,
                                     dash_array="8 6", tooltip=f"{name}: {km:.2f} km by road")
        other_line.add_to(route_map)
        add_direction_arrows(other_line, ALGO_COLORS.get(name, "#64748b"), route_map, size=14)

    # Route line
    if route is not None:
        closed = list(route) + [route[0]]
        if straight_line:
            straight = folium.PolyLine([points[i] for i in closed], color=color, weight=4, opacity=0.9,
                                       dash_array="10 10",
                                       tooltip="Straight-line legs (not actual roads)")
            straight.add_to(route_map)
            add_direction_arrows(straight, color, route_map)
        elif geometry:
            folium.PolyLine(geometry, color="#ffffff", weight=10, opacity=0.9).add_to(route_map)
            main_line = folium.PolyLine(
                geometry, color=color, weight=6, opacity=0.95,
                tooltip=f"{algorithm_name}: {total_km:.2f} km by road" if total_km else algorithm_name,
            )
            main_line.add_to(route_map)
            add_direction_arrows(main_line, color, route_map)

    # Stop number for each customer (position in the visiting order)
    stop_number = {idx: pos for pos, idx in enumerate(route)} if route is not None else {}

    for idx, loc in enumerate(locations):
        if idx == 0:
            continue
        number = stop_number.get(idx)
        badge = str(number) if number is not None else "•"
        bg = color if number is not None else "#64748b"
        popup = (f"<b>{loc['name']}</b> <i>(synthetic)</i><br>"
                 + (f"Delivery stop: <b>{number}</b> of {len(locations) - 1}<br>" if number else "")
                 + f"Lat {loc['lat']:.5f}, Lon {loc['lon']:.5f}")
        html = (
            f'<div style="display:flex;align-items:center;gap:4px;white-space:nowrap;">'
            f'<div style="background:{bg};color:#fff;border:2px solid #fff;border-radius:50%;width:28px;'
            f'height:28px;line-height:24px;text-align:center;font:700 13px sans-serif;'
            f'box-shadow:0 1px 4px rgba(0,0,0,.45);">{badge}</div>'
            f'<div style="background:rgba(255,255,255,.92);border:1px solid #cbd5e1;border-radius:6px;'
            f'padding:1px 6px;font:600 11px sans-serif;color:#0f172a;">{loc["name"]}</div></div>'
        )
        folium.Marker(
            [loc["lat"], loc["lon"]],
            tooltip=f"{loc['name']}" + (f" — stop {number}" if number else ""),
            popup=folium.Popup(popup, max_width=240),
            icon=folium.DivIcon(html=html, icon_size=(130, 28), icon_anchor=(14, 14)),
        ).add_to(route_map)

    wh = locations[0]
    wh_html = (
        f'<div style="display:flex;align-items:center;gap:4px;white-space:nowrap;">'
        f'<div style="background:{WAREHOUSE_COLOR};color:#fff;border:3px solid #fbbf24;border-radius:8px;'
        f'width:36px;height:36px;line-height:30px;text-align:center;font:800 16px sans-serif;'
        f'box-shadow:0 2px 6px rgba(0,0,0,.5);">W</div>'
        f'<div style="background:{WAREHOUSE_COLOR};color:#fff;border-radius:6px;padding:2px 7px;'
        f'font:700 11px sans-serif;">WAREHOUSE</div></div>'
    )
    wh_popup = (f"<b>{wh['name']}</b> <i>(synthetic)</i><br>Start and end of every route<br>"
                f"Lat {wh['lat']:.5f}, Lon {wh['lon']:.5f}")
    if total_km is not None:
        wh_popup += f"<br>Total route: <b>{total_km:.2f} km</b>"
    folium.Marker(
        [wh["lat"], wh["lon"]],
        tooltip="Warehouse (start & end)",
        popup=folium.Popup(wh_popup, max_width=240),
        icon=folium.DivIcon(html=wh_html, icon_size=(140, 36), icon_anchor=(18, 18)),
        z_index_offset=1000,
    ).add_to(route_map)

    # Fit the view tightly to the customer area. After that first fit, the zoom-out
    # limit and the drag limit are locked to this area (users can still zoom in).
    lats = [p[0] for p in points]
    lons = [p[1] for p in points]
    route_map.fit_bounds([[min(lats), min(lons)], [max(lats), max(lons)]], padding=(20, 20))
    route_map.add_child(_LockViewToArea())

    route_map.get_root().html.add_child(
        folium.Element(_legend_html(color, algorithm_name if route is not None else None, straight_line,
                                    other_routes, bool(connections)))
    )
    return route_map


def build_pick_map(points, area):
    """
    Map for choosing points by clicking. Shows the current warehouse and
    customer pins; the view can move anywhere inside the Sylhet demo area.
    """
    lats = [p["lat"] for p in points]
    lons = [p["lon"] for p in points]
    pick_map = folium.Map(location=[sum(lats) / len(lats), sum(lons) / len(lons)], zoom_start=14,
                          tiles="OpenStreetMap", control_scale=True, max_zoom=18, min_zoom=13,
                          max_bounds=True, min_lat=area["lat_min"], max_lat=area["lat_max"],
                          min_lon=area["lon_min"], max_lon=area["lon_max"],
                          zoom_snap=0.25, zoom_delta=0.5)
    folium.Rectangle([[area["lat_min"], area["lon_min"]], [area["lat_max"], area["lon_max"]]],
                     color="#2563eb", weight=2, fill=False, dash_array="6 6",
                     tooltip="Demo area: points must be inside").add_to(pick_map)
    for i, p in enumerate(points):
        if i == 0:
            html = (f'<div style="background:{WAREHOUSE_COLOR};color:#fff;border:3px solid #fbbf24;'
                    'border-radius:8px;width:32px;height:32px;line-height:26px;text-align:center;'
                    'font:800 15px sans-serif;">W</div>')
            size, anchor = (32, 32), (16, 16)
        else:
            html = ('<div style="display:flex;align-items:center;gap:4px;white-space:nowrap;">'
                    '<div style="background:#7c3aed;color:#fff;border:2px solid #fff;border-radius:50%;'
                    'width:26px;height:26px;line-height:22px;text-align:center;font:700 12px sans-serif;'
                    f'box-shadow:0 1px 4px rgba(0,0,0,.45);">{i}</div>'
                    '<div style="background:rgba(255,255,255,.92);border:1px solid #cbd5e1;border-radius:6px;'
                    f'padding:1px 6px;font:600 11px sans-serif;color:#0f172a;">{p["name"]}</div></div>')
            size, anchor = (130, 26), (13, 13)
        folium.Marker([p["lat"], p["lon"]], tooltip=p["name"],
                      icon=folium.DivIcon(html=html, icon_size=size, icon_anchor=anchor)).add_to(pick_map)
    pick_map.fit_bounds([[min(lats), min(lons)], [max(lats), max(lons)]], padding=(30, 30))
    return pick_map
