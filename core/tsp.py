"""
core/tsp.py
-----------
TSP Problem Foundation — City Generation and Problem Setup

WHAT IS THE TSP?
  The Traveling Salesman Problem asks:
    "Given a list of cities, what is the SHORTEST possible route that
     visits every city exactly once and returns to the starting city?"

  This file doesn't SOLVE the problem — it SETS IT UP.
  It creates the cities and builds the distance matrix that the
  three solver algorithms (Hill Climbing, SA, GA) all depend on.

WHY A SEPARATE FILE FOR THIS?
  All three algorithms need the same starting information: a list of
  cities and their distances. Keeping city generation here means we
  can change how cities are created (random, from a file, real GPS
  coordinates) without touching the algorithm files.
"""

import csv
import random
from utils.metrics import build_distance_matrix, haversine_distance_km


def generate_random_cities(num_cities, grid_size=100, seed=None):
    """
    Create a list of cities at random positions on a 2D grid.

    Think of it like placing dots randomly on a 100x100 piece of graph paper.
    Each dot is a city with an (x, y) position.

    Parameters:
        num_cities (int):  how many cities to generate
        grid_size  (int):  the map goes from 0 to grid_size in both x and y.
                           Default is 100, so cities land between (0,0) and (100,100).
        seed       (int or None): random seed for REPRODUCIBILITY.
                           If seed=42, you always get the same cities.
                           If seed=None, cities are different every run.
                           IMPORTANT: Use a fixed seed during demos so your
                           results look the same each time!

    Returns:
        list: a list of (x, y) tuples, e.g. [(23.1, 55.7), (10.4, 88.2), ...]

    Example:
        cities = generate_random_cities(5, seed=42)
        # → [(63.9, 2.6), (24.9, 92.3), (22.3, 36.4), (73.4, 59.6), (59.6, 29.1)]
    """
    if seed is not None:
        random.seed(seed)   # fix the random number generator so results are repeatable

    cities = []
    for _ in range(num_cities):
        x = random.uniform(0, grid_size)   # random float between 0 and grid_size
        y = random.uniform(0, grid_size)
        cities.append((x, y))

    return cities


def create_tsp_problem(num_cities, grid_size=100, seed=None):
    """
    The main setup function. Call this once before running any algorithm.

    It generates the cities AND builds the distance matrix, returning
    everything the algorithms need in one convenient dictionary.

    Parameters:
        num_cities (int):  number of cities
        grid_size  (int):  map size (default 100)
        seed       (int or None): random seed

    Returns:
        dict with keys:
            "cities"       → list of (x, y) tuples
            "dist_matrix"  → 2D list of distances between every city pair
            "num_cities"   → integer, same as the input (convenient to pass around)

    Example:
        problem = create_tsp_problem(5, seed=42)
        problem["num_cities"]       # → 5
        problem["cities"][0]        # → (63.9, 2.6)   ← first city's position
        problem["dist_matrix"][0][1]# → distance from city 0 to city 1
    """
    cities = generate_random_cities(num_cities, grid_size, seed)
    dist_matrix = build_distance_matrix(cities)

    return {
        "cities":      cities,
        "dist_matrix": dist_matrix,
        "num_cities":  num_cities
    }


def load_csv_problem(filepath="data/locations.csv", num_customers=None):
    """
    Load synthetic sample delivery locations from a CSV file (10 km x 10 km grid)
    and build a TSP problem using straight-line Euclidean distance in km.

    The warehouse row is always placed at index 0 so it serves as the
    start and end point of the round-trip tour.

    Parameters:
        filepath (str):      path to CSV with columns:
                             location_id, name, type, x_km, y_km
        num_customers (int): optional number of customers to include (e.g. 3 to 10).
                             If None, includes all customers in the file.

    Returns:
        dict with keys:
            "cities"          -> list of (x_km, y_km) tuples
            "names"           -> list of location names ("Warehouse", "C1", ...)
            "types"           -> list of location types ("warehouse" / "customer")
            "dist_matrix"     -> 2D list of straight-line distances in km
            "num_cities"      -> integer count of locations (1 + customers)
            "warehouse_index" -> 0
            "unit"            -> "km"
            "is_synthetic"    -> True
    """
    rows = []
    with open(filepath, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)

    # Ensure warehouse is first (index 0) so it is the start and end
    warehouses = [r for r in rows if r["type"].strip().lower() == "warehouse"]
    customers = [r for r in rows if r["type"].strip().lower() != "warehouse"]

    if num_customers is not None:
        customers = customers[:num_customers]

    ordered_rows = warehouses + customers

    cities = [(float(r["x_km"]), float(r["y_km"])) for r in ordered_rows]
    names = [r["name"].strip() for r in ordered_rows]
    types = [r["type"].strip().lower() for r in ordered_rows]
    dist_matrix = build_distance_matrix(cities)

    return {
        "cities":          cities,
        "names":           names,
        "types":           types,
        "dist_matrix":     dist_matrix,
        "num_cities":      len(cities),
        "warehouse_index": 0,
        "unit":            "km",
        "is_synthetic":    True,
    }


def rotate_route_to_warehouse(route, warehouse_index=0):
    """
    Rotate a closed TSP route list so the warehouse is always first.
    Does not change the circular order or total trip distance.
    """
    if warehouse_index not in route:
        return route[:]
    pos = route.index(warehouse_index)
    return route[pos:] + route[:pos]


def verify_route(route, num_cities, warehouse_index=0):
    """
    Check that a route visits every location exactly once and starts at Warehouse.
    Returns True if valid, False otherwise.
    """
    return (
        len(route) == num_cities
        and sorted(route) == list(range(num_cities))
        and route[0] == warehouse_index
    )


def generate_initial_route(num_cities):
    """
    Create a random starting route that visits every city exactly once.

    A route is just a shuffled list of city indices.
    For 5 cities: [0, 1, 2, 3, 4] shuffled might become [3, 0, 2, 4, 1]
    This means: visit city3 → city0 → city2 → city4 → city1 → back to city3.

    WHY DO WE NEED THIS?
      Hill Climbing and Simulated Annealing both start from a random route
      and try to improve it. This function creates that starting point.
      Genetic Algorithm creates MANY random routes (a population) by
      calling this function multiple times.

    Parameters:
        num_cities (int): total number of cities

    Returns:
        list: a shuffled list of indices from 0 to num_cities-1

    Example:
        route = generate_initial_route(5)
        # might return → [3, 0, 2, 4, 1]
    """
    route = list(range(num_cities))   # [0, 1, 2, 3, 4]
    random.shuffle(route)             # shuffle in place → [3, 0, 2, 4, 1]
    return route


def swap_two_cities(route):
    """
    Create a NEIGHBOUR route by swapping two randomly chosen cities.

    This is the core "move" operation used by Hill Climbing and
    Simulated Annealing. Given a route, it picks two positions at
    random and swaps the cities at those positions.

    WHY NOT MODIFY THE ORIGINAL?
      We return a NEW route. We don't change the original. This way,
      if the new route is worse, we simply throw it away and keep the
      original. This is the standard "copy-then-modify" pattern.

    Parameters:
        route (list): the current route (list of city indices)

    Returns:
        list: a new route with two cities swapped

    Example:
        original = [3, 0, 2, 4, 1]
        new_route = swap_two_cities(original)
        # positions 1 and 3 chosen → [3, 4, 2, 0, 1]
        # original is unchanged    → [3, 0, 2, 4, 1]
    """
    # Make a copy so we don't modify the original
    new_route = route[:]

    # Pick two DIFFERENT random positions in the route
    n = len(route)
    i = random.randint(0, n - 1)
    j = random.randint(0, n - 1)

    # Keep picking j until it's different from i
    while j == i:
        j = random.randint(0, n - 1)

    # Swap the cities at positions i and j
    new_route[i], new_route[j] = new_route[j], new_route[i]

    return new_route


# ── Latitude/longitude dataset + road-distance problem ───────────────────
def load_latlon_locations(filepath="data/locations.csv"):
    """
    Read the synthetic delivery dataset (columns: location_id, name, type,
    latitude, longitude). The warehouse is always returned first (index 0),
    so every route starts and ends there.

    Returns a list of dicts: {"name", "type", "lat", "lon"}.
    """
    with open(filepath, "r", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    required = {"location_id", "name", "type", "latitude", "longitude"}
    if not rows or not required.issubset(rows[0].keys()):
        raise ValueError(f"{filepath} must have the columns: {', '.join(sorted(required))}")

    warehouses = [r for r in rows if r["type"].strip().lower() == "warehouse"]
    customers = [r for r in rows if r["type"].strip().lower() != "warehouse"]
    if len(warehouses) != 1:
        raise ValueError("The dataset must contain exactly one warehouse.")

    return [
        {
            "name": r["name"].strip(),
            "type": r["type"].strip().lower(),
            "lat": float(r["latitude"]),
            "lon": float(r["longitude"]),
        }
        for r in warehouses + customers
    ]


def build_problem_from_matrix(locations, dist_matrix, distance_method):
    """
    Package locations and ONE distance matrix into the problem dict that all
    three algorithms receive. Because they all get this same dict, they are
    compared fairly on identical input.
    """
    return {
        "cities":          [(loc["lat"], loc["lon"]) for loc in locations],
        "names":           [loc["name"] for loc in locations],
        "types":           [loc["type"] for loc in locations],
        "dist_matrix":     dist_matrix,
        "num_cities":      len(locations),
        "warehouse_index": 0,
        "unit":            "km",
        "distance_method": distance_method,
        "is_synthetic":    True,
    }


def build_straight_line_matrix(locations):
    """Great-circle (straight-line) km between every pair. Used only as a labelled backup."""
    points = [(loc["lat"], loc["lon"]) for loc in locations]
    return build_distance_matrix(points, distance_fn=haversine_distance_km)


# ── Custom points entered in the app ───────────────────────────────────────
SYLHET_AREA = {"lat_min": 24.86, "lat_max": 24.94, "lon_min": 91.82, "lon_max": 91.92}
MIN_CUSTOMERS, MAX_CUSTOMERS = 3, 12


def validate_custom_locations(rows, area=SYLHET_AREA,
                              min_customers=MIN_CUSTOMERS, max_customers=MAX_CUSTOMERS):
    """
    Check points typed in the app. rows = list of {"name", "lat", "lon"}; the
    FIRST row is the warehouse, the rest are customers. Returns the location
    list used by the rest of the app, or raises ValueError with a clear message.
    """
    clean = []
    for i, row in enumerate(rows, start=1):
        name = str(row.get("name") or "").strip()
        lat, lon = row.get("lat"), row.get("lon")
        if not name and lat in (None, "") and lon in (None, ""):
            continue  # ignore completely empty rows
        if not name:
            raise ValueError(f"Row {i}: please give the location a name.")
        try:
            lat, lon = float(lat), float(lon)
        except (TypeError, ValueError):
            raise ValueError(f"{name}: latitude and longitude must be numbers.") from None
        if lat != lat or lon != lon:  # NaN from an empty cell
            raise ValueError(f"{name}: latitude and longitude must be filled in.")
        if not (area["lat_min"] <= lat <= area["lat_max"] and area["lon_min"] <= lon <= area["lon_max"]):
            raise ValueError(
                f"{name} is outside the Sylhet demo area (latitude {area['lat_min']}–{area['lat_max']}, "
                f"longitude {area['lon_min']}–{area['lon_max']})."
            )
        clean.append({"name": name, "lat": lat, "lon": lon})

    if not clean:
        raise ValueError("Add a warehouse (first row) and some customers.")
    n_customers = len(clean) - 1
    if not (min_customers <= n_customers <= max_customers):
        raise ValueError(f"Use between {min_customers} and {max_customers} customers "
                         f"(you have {n_customers}).")
    names = [c["name"] for c in clean]
    if len(set(names)) != len(names):
        raise ValueError("Every location needs a different name.")

    return [{"name": c["name"], "type": "warehouse" if i == 0 else "customer",
             "lat": c["lat"], "lon": c["lon"]} for i, c in enumerate(clean)]


# ── Picking points by clicking on the map ──────────────────────────────────
def point_in_area(lat, lon, area=SYLHET_AREA):
    return area["lat_min"] <= lat <= area["lat_max"] and area["lon_min"] <= lon <= area["lon_max"]


def add_customer_point(points, lat, lon, max_customers=MAX_CUSTOMERS):
    """Return a NEW list with one more customer. points[0] is always the warehouse."""
    if len(points) - 1 >= max_customers:
        raise ValueError(f"The maximum is {max_customers} customers. Remove one first.")
    numbers = [int(p["name"].split()[-1]) for p in points[1:]
               if p["name"].startswith("Customer ") and p["name"].split()[-1].isdigit()]
    name = f"Customer {max(numbers, default=0) + 1}"
    return points + [{"name": name, "type": "customer", "lat": lat, "lon": lon}]


def move_warehouse_point(points, lat, lon):
    """Return a NEW list with the warehouse moved."""
    return [{"name": "Warehouse", "type": "warehouse", "lat": lat, "lon": lon}] + points[1:]


def remove_nearest_customer(points, lat, lon, max_km=0.4):
    """Remove the customer closest to the click (within max_km). Returns (new list, name)."""
    best, best_km = None, max_km
    for i, p in enumerate(points[1:], start=1):
        km = haversine_distance_km((lat, lon), (p["lat"], p["lon"]))
        if km <= best_km:
            best, best_km = i, km
    if best is None:
        raise ValueError("No customer pin near that spot. Click on (or right next to) a pin.")
    return points[:best] + points[best + 1:], points[best]["name"]
