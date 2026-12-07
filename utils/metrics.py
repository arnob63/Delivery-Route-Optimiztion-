"""
utils/metrics.py
----------------
Shared helper functions used by ALL three algorithms.

WHY THIS FILE EXISTS:
  Instead of copy-pasting the same distance formula into every algorithm,
  we write it once here and import it everywhere. If we ever need to change
  how distance is calculated, we change it in ONE place.
"""

import math


def euclidean_distance(city_a, city_b):
    """
    Calculate the straight-line distance between two cities.

    Each city is a tuple: (x, y)  — think of these as coordinates on a map.

    Formula: sqrt( (x2-x1)^2 + (y2-y1)^2 )
    This is the standard Euclidean (straight-line) distance formula.

    Example:
        city_a = (0, 0)
        city_b = (3, 4)
        distance = sqrt(9 + 16) = sqrt(25) = 5.0

    Parameters:
        city_a (tuple): (x, y) coordinates of the first city
        city_b (tuple): (x, y) coordinates of the second city

    Returns:
        float: the distance between the two cities
    """
    dx = city_b[0] - city_a[0]   # horizontal difference
    dy = city_b[1] - city_a[1]   # vertical difference
    return math.sqrt(dx * dx + dy * dy)


def haversine_distance_km(coord_a, coord_b):
    """
    Calculate the straight-line (great-circle) distance in kilometers between
    two (latitude, longitude) points on Earth using the Haversine formula.

    Note: This is straight-line distance in km, NOT road distance.

    Parameters:
        coord_a (tuple): (latitude, longitude) in decimal degrees
        coord_b (tuple): (latitude, longitude) in decimal degrees

    Returns:
        float: straight-line distance in kilometers
    """
    earth_radius_km = 6371.0
    lat1, lon1 = math.radians(coord_a[0]), math.radians(coord_a[1])
    lat2, lon2 = math.radians(coord_b[0]), math.radians(coord_b[1])

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return earth_radius_km * c


def build_distance_matrix(cities, distance_fn=None):
    """
    Build a 2D table (matrix) of distances between every pair of cities.

    WHY A MATRIX?
      Imagine 5 cities. During the algorithm we ask "how far is city 2 from
      city 4?" thousands of times. If we recalculate it every time, it's slow.
      Instead, we calculate ALL distances ONCE and store them in a grid.
      Then looking up a distance is instant: dist_matrix[2][4]

    The matrix is SYMMETRIC: dist_matrix[i][j] == dist_matrix[j][i]
    The diagonal is ZERO:    dist_matrix[i][i] == 0  (a city is 0 away from itself)

    Example for 3 cities at (0,0), (3,4), (6,0):
        dist_matrix =
              city0   city1   city2
        city0 [ 0.0,   5.0,   6.0 ]
        city1 [ 5.0,   0.0,   5.0 ]
        city2 [ 6.0,   5.0,   0.0 ]

    Parameters:
        cities (list): list of (x, y) tuples, one per city

    Returns:
        list of lists: a 2D grid where [i][j] = distance from city i to city j
    """
    if distance_fn is None:
        distance_fn = euclidean_distance

    n = len(cities)

    # Create an n x n grid filled with zeros
    # We use a list comprehension: for each row i, make a list of n zeros
    matrix = [[0.0] * n for _ in range(n)]

    # Fill in the distances
    for i in range(n):
        for j in range(n):
            if i != j:   # skip the diagonal — a city is 0 away from itself
                matrix[i][j] = distance_fn(cities[i], cities[j])

    return matrix


def calculate_route_distance(route, dist_matrix):
    """
    Calculate the TOTAL distance of a complete route (tour).

    A route is a list of city indices visited IN ORDER.
    We always return back to the starting city at the end (it's a round trip).

    Example:
        route = [0, 2, 1, 3]   means: visit city0 → city2 → city1 → city3 → back to city0
        total = dist[0][2] + dist[2][1] + dist[1][3] + dist[3][0]

    Parameters:
        route (list):       list of city indices, e.g. [0, 3, 1, 2]
        dist_matrix (list): 2D distance grid from build_distance_matrix()

    Returns:
        float: total round-trip distance of the route
    """
    total = 0.0
    n = len(route)

    for i in range(n):
        from_city = route[i]
        # Use modulo (%) so the last city wraps back to the first city
        to_city = route[(i + 1) % n]
        total += dist_matrix[from_city][to_city]

    return total


def record_history(history_list, distance):
    """
    Append the current best distance to the history list.

    WHY?
      After the algorithm finishes, we want to draw a chart showing how
      the best distance improved over time. Each algorithm calls this once
      per iteration to build that record.

    Parameters:
        history_list (list): the running list we append to
        distance (float):    the best distance found so far at this iteration

    Returns:
        None  (modifies history_list in place)
    """
    history_list.append(distance)
