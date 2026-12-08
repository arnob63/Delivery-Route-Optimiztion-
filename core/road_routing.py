"""
core/road_routing.py
--------------------
Road distances and road route shapes from OSRM (Open Source Routing Machine).

WHY THIS FILE EXISTS
  A straight line between two customers ignores streets. To plan a real
  delivery route we need:
    1. a ROAD-DISTANCE MATRIX  -> how many km by road from every stop to
       every other stop. All three algorithms optimise using this matrix.
    2. a ROAD GEOMETRY         -> the list of points along the streets, so
       the map can draw the route on the actual roads.

  OSRM's free public demo server (router.project-osrm.org) gives both,
  needs NO API key, and is built on OpenStreetMap road data.
  It asks for light use (about 1 request per second), so every answer is
  saved in a small JSON cache file and re-used. After the first run the
  app works even if the server is slow or offline.

IMPORTANT
  If OSRM cannot be reached and there is no cached answer, we raise
  RoutingError. We NEVER quietly draw straight lines instead and call them
  roads. The app shows a clear error message instead.

Only the Python standard library is used (urllib + json), so no new
dependency is needed.
"""

import json
import os
import socket
import ssl
import time
import urllib.error
import urllib.request

OSRM_BASE_URL = os.environ.get("OSRM_URL", "https://router.project-osrm.org")
CACHE_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "osrm_cache.json")
if os.environ.get("OSRM_CACHE", "").lower() == "off":   # used to test failure handling
    CACHE_PATH = None
REQUEST_TIMEOUT_S = 20


class RoutingError(Exception):
    """Raised when road distances or road geometry cannot be obtained."""


# ── Small JSON cache: {request URL path -> OSRM JSON answer} ──────────────
def _load_cache(cache_path):
    if cache_path and os.path.exists(cache_path):
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}
    return {}


def _save_cache(cache, cache_path):
    if not cache_path:
        return
    try:
        os.makedirs(os.path.dirname(cache_path), exist_ok=True)
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump(cache, f)
    except OSError:
        pass  # caching is only an optimisation


def _make_ssl_context():
    """
    HTTPS certificate check that also works on macOS.
    Python from python.org on a Mac often has no root certificates, so every
    HTTPS request fails with CERTIFICATE_VERIFY_FAILED. The `certifi` package
    (already installed together with Streamlit) ships a trusted certificate
    list, so we use it when it is there. Verification always stays ON.
    """
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except (ImportError, OSError, ssl.SSLError):
        return ssl.create_default_context()


SSL_CONTEXT = _make_ssl_context()


def _http_get_json(url):
    """Download a URL and parse it as JSON. Separate function so tests can replace it."""
    request = urllib.request.Request(url, headers={"User-Agent": "delivery-route-optimizer-student-demo"})
    with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_S, context=SSL_CONTEXT) as response:
        return json.loads(response.read().decode("utf-8"))


def _network_error_message(err):
    """Turn a network exception into a message that names the real cause."""
    reason = getattr(err, "reason", err)
    if isinstance(reason, ssl.SSLError) or isinstance(err, ssl.SSLError):
        return ("Could not open a secure (HTTPS) connection to the road-routing service (OSRM): "
                f"the certificate check failed ({reason}). On a Mac, run "
                "'Install Certificates.command' from the Python folder in Applications, "
                "or run: pip install --upgrade certifi. Then restart the app.")
    if isinstance(reason, (TimeoutError, socket.timeout)) or "timed out" in str(reason).lower():
        return ("The road-routing service (OSRM) did not answer in time. "
                "The free server may be busy: wait a few seconds and try again.")
    return ("Could not reach the road-routing service (OSRM). "
            f"Check the internet connection and try again. (Details: {reason})")


def _osrm_request(path, base_url=None, cache_path=CACHE_PATH, use_cache=True):
    """
    Ask OSRM for `path` (e.g. "/table/v1/driving/..."), using the cache first.
    Raises RoutingError with a readable message on any failure.
    """
    use_cache = use_cache and bool(cache_path)
    cache = _load_cache(cache_path) if use_cache else {}
    if use_cache and path in cache:
        return cache[path]

    url = (base_url or OSRM_BASE_URL).rstrip("/") + path
    try:
        try:
            data = _http_get_json(url)
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(1.0)              # the free server is sometimes busy: retry once
            data = _http_get_json(url)
    except urllib.error.HTTPError as err:
        raise RoutingError(f"The routing service answered with HTTP error {err.code}.") from err
    except (urllib.error.URLError, TimeoutError, OSError) as err:
        raise RoutingError(_network_error_message(err)) from err
    except ValueError as err:
        raise RoutingError("The routing service sent an unreadable answer.") from err

    if data.get("code") != "Ok":
        raise RoutingError(f"The routing service could not route these points ({data.get('code')}).")

    if use_cache:
        cache[path] = data
        _save_cache(cache, cache_path)
    return data


def _coords_text(latlon_points):
    """OSRM wants 'lon,lat;lon,lat;...' with longitude FIRST."""
    return ";".join(f"{lon:.6f},{lat:.6f}" for lat, lon in latlon_points)


def get_road_distance_matrix(latlon_points, **kwargs):
    """
    Return an N x N list of ROAD distances in km.
    matrix[i][j] = driving distance from stop i to stop j.
    (It can differ from matrix[j][i] because of one-way streets.)
    """
    path = f"/table/v1/driving/{_coords_text(latlon_points)}?annotations=distance"
    data = _osrm_request(path, **kwargs)
    distances = data.get("distances")
    n = len(latlon_points)
    if not distances or len(distances) != n:
        raise RoutingError("The routing service returned an incomplete distance matrix.")
    matrix = []
    for i, row in enumerate(distances):
        if any(value is None for value in row):
            raise RoutingError("Some stops cannot be reached by road from each other.")
        matrix.append([0.0 if i == j else value / 1000.0 for j, value in enumerate(row)])
    return matrix


def get_road_route(latlon_points_in_order, **kwargs):
    """
    Get the road shape for visiting the points in the given order.

    Pass the closed route (Warehouse ... Warehouse). Returns:
        {"geometry": [(lat, lon), ...]  points along the streets,
         "distance_km": total road km of this shape,
         "legs_km": [km of each leg]}
    """
    path = (f"/route/v1/driving/{_coords_text(latlon_points_in_order)}"
            "?overview=full&geometries=geojson&continue_straight=false")
    data = _osrm_request(path, **kwargs)
    try:
        route = data["routes"][0]
        geometry = [(lat, lon) for lon, lat in route["geometry"]["coordinates"]]
        legs_km = [leg["distance"] / 1000.0 for leg in route["legs"]]
    except (KeyError, IndexError, TypeError) as err:
        raise RoutingError("The routing service returned no usable road route.") from err
    if len(geometry) < 2:
        raise RoutingError("The routing service returned an empty road route.")
    return {"geometry": geometry, "distance_km": route["distance"] / 1000.0, "legs_km": legs_km}


def snap_to_road(lat, lon, **kwargs):
    """Move a point onto the nearest drivable road (used once, to build the dataset)."""
    data = _osrm_request(f"/nearest/v1/driving/{lon:.6f},{lat:.6f}?number=1", **kwargs)
    snapped_lon, snapped_lat = data["waypoints"][0]["location"]
    return snapped_lat, snapped_lon


def get_all_pair_routes(latlon_points, **kwargs):
    """
    Road path between EVERY pair of stops (i < j): the whole network of possible
    legs the algorithms choose from. Returns {(i, j): {"geometry", "distance_km"}}.
    Each pair is one OSRM request, cached like all other answers.
    """
    pairs = {}
    n = len(latlon_points)
    for i in range(n):
        for j in range(i + 1, n):
            pairs[(i, j)] = get_road_route([latlon_points[i], latlon_points[j]], **kwargs)
    return pairs
