"""
tests/test_road_routing.py
--------------------------
Tests for core/road_routing.py and the lat/lon dataset, WITHOUT internet:
the HTTP call is replaced by a fake function.
"""

import os
import sys
import urllib.error

import folium
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import core.road_routing as rr
from core.optimizer import ALGORITHMS, run_single_algorithm
from core.tsp import (build_problem_from_matrix, build_straight_line_matrix,
                      load_latlon_locations, rotate_route_to_warehouse, verify_route)
from ui.map_view import build_road_route_map

CSV = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "locations.csv"))
POINTS = [(48.20, 16.36), (48.21, 16.37), (48.19, 16.35)]


def fake_table(url):
    return {"code": "Ok", "distances": [[0, 1500, 2500], [1600, 0, 900], [2400, 1000, 0]]}


def fake_route(url):
    return {"code": "Ok", "routes": [{
        "distance": 5000.0,
        "geometry": {"coordinates": [[16.36, 48.20], [16.365, 48.205], [16.37, 48.21], [16.36, 48.20]]},
        "legs": [{"distance": 1500.0}, {"distance": 900.0}, {"distance": 2600.0}],
    }]}


def fail(url):
    raise urllib.error.URLError("no network")


def test_distance_matrix_converted_to_km(monkeypatch):
    monkeypatch.setattr(rr, "_http_get_json", fake_table)
    m = rr.get_road_distance_matrix(POINTS, cache_path=None)
    assert m[0][1] == 1.5 and m[1][0] == 1.6 and m[0][0] == 0.0


def test_route_geometry_is_lat_lon(monkeypatch):
    monkeypatch.setattr(rr, "_http_get_json", fake_route)
    r = rr.get_road_route(POINTS + [POINTS[0]], cache_path=None)
    assert r["geometry"][1] == (48.205, 16.365)
    assert r["distance_km"] == 5.0 and len(r["legs_km"]) == 3


def test_failure_raises_routing_error_not_straight_lines(monkeypatch):
    monkeypatch.setattr(rr, "_http_get_json", fail)
    with pytest.raises(rr.RoutingError):
        rr.get_road_distance_matrix(POINTS, cache_path=None)
    with pytest.raises(rr.RoutingError):
        rr.get_road_route(POINTS, cache_path=None)


def test_unreachable_stop_raises(monkeypatch):
    monkeypatch.setattr(rr, "_http_get_json",
                        lambda url: {"code": "Ok", "distances": [[0, None], [1, 0]]})
    with pytest.raises(rr.RoutingError):
        rr.get_road_distance_matrix(POINTS[:2], cache_path=None)


def test_cache_used_when_service_down(monkeypatch, tmp_path):
    cache = str(tmp_path / "cache.json")
    monkeypatch.setattr(rr, "_http_get_json", fake_table)
    first = rr.get_road_distance_matrix(POINTS, cache_path=cache)
    monkeypatch.setattr(rr, "_http_get_json", fail)
    assert rr.get_road_distance_matrix(POINTS, cache_path=cache) == first


def test_dataset_has_one_warehouse_ten_customers():
    locs = load_latlon_locations(CSV)
    assert len(locs) == 11 and locs[0]["type"] == "warehouse"
    assert all(l["type"] == "customer" for l in locs[1:])
    for l in locs:   # inside the fixed Sylhet demo area
        assert 24.88 < l["lat"] < 24.92 and 91.84 < l["lon"] < 91.90


def test_all_algorithms_same_matrix_valid_routes():
    locs = load_latlon_locations(CSV)
    problem = build_problem_from_matrix(locs, build_straight_line_matrix(locs), "straight")
    from utils.metrics import calculate_route_distance
    for name in ALGORITHMS:
        res = run_single_algorithm(name, problem, seed=42)
        route = rotate_route_to_warehouse(res["best_route"])
        assert verify_route(route, 11)
        assert res["best_distance"] == pytest.approx(calculate_route_distance(route, problem["dist_matrix"]))


def test_road_map_builds_with_and_without_route():
    locs = load_latlon_locations(CSV)
    assert isinstance(build_road_route_map(locs), folium.Map)
    route = list(range(11))
    geo = [(l["lat"], l["lon"]) for l in locs]
    html = build_road_route_map(locs, route, geo, "Genetic Algorithm", 12.34).get_root().render()
    assert "Map legend" in html and "12.34 km" in html and "WAREHOUSE" in html
    assert "setText" in html and "u25b6" in html  # direction arrows
    html2 = build_road_route_map(locs, route, None, "Hill Climbing", 9.0, straight_line=True).get_root().render()
    assert "NOT roads" in html2


def test_all_pair_routes_and_overlay_map(monkeypatch):
    monkeypatch.setattr(rr, "_http_get_json", fake_route)
    pairs = rr.get_all_pair_routes(POINTS, cache_path=None)
    assert sorted(pairs) == [(0, 1), (0, 2), (1, 2)]
    locs = load_latlon_locations(CSV)
    geo = [(l["lat"], l["lon"]) for l in locs]
    html = build_road_route_map(
        locs, list(range(11)), geo, "Genetic Algorithm", 12.0,
        other_routes={"Hill Climbing": (geo, 15.5), "Genetic Algorithm": (geo, 12.0)},
        connections=[p["geometry"] for p in pairs.values()],
    ).get_root().render()
    assert "Hill Climbing (15.50 km)" in html and "All possible road connections" in html


def test_validate_custom_locations():
    from core.tsp import validate_custom_locations
    rows = [{"name": "Warehouse", "lat": 24.899, "lon": 91.870}] + [
        {"name": f"C{i}", "lat": 24.89 + i * 0.002, "lon": 91.86} for i in range(1, 5)]
    locs = validate_custom_locations(rows + [{"name": None, "lat": None, "lon": None}])
    assert len(locs) == 5 and locs[0]["type"] == "warehouse" and locs[1]["type"] == "customer"
    with pytest.raises(ValueError, match="outside"):
        validate_custom_locations(rows + [{"name": "Far", "lat": 48.2, "lon": 16.3}])
    with pytest.raises(ValueError, match="between"):
        validate_custom_locations(rows[:3])
    with pytest.raises(ValueError, match="different name"):
        validate_custom_locations(rows + [dict(rows[1])])
    with pytest.raises(ValueError, match="numbers"):
        validate_custom_locations(rows + [{"name": "X", "lat": "abc", "lon": 91.86}])


def test_map_picking_helpers():
    from core.tsp import add_customer_point, move_warehouse_point, remove_nearest_customer, point_in_area
    pts = [{"name": "Warehouse", "type": "warehouse", "lat": 24.899, "lon": 91.870},
           {"name": "Customer 1", "type": "customer", "lat": 24.905, "lon": 91.851},
           {"name": "Customer 3", "type": "customer", "lat": 24.895, "lon": 91.858}]
    pts2 = add_customer_point(pts, 24.90, 91.86)
    assert pts2[-1]["name"] == "Customer 4" and len(pts) == 3
    pts3, name = remove_nearest_customer(pts2, 24.9051, 91.8511)
    assert name == "Customer 1" and len(pts3) == 3
    with pytest.raises(ValueError):
        remove_nearest_customer(pts3, 24.93, 91.90)
    with pytest.raises(ValueError):
        add_customer_point(pts, 24.9, 91.86, max_customers=2)
    moved = move_warehouse_point(pts, 24.90, 91.88)
    assert moved[0]["lon"] == 91.88 and moved[1:] == pts[1:]
    assert point_in_area(24.9, 91.87) and not point_in_area(48.2, 16.3)


# ── Clear network error messages (e.g. macOS certificate problem) ─────────
def _failing_fetch(exc):
    def fetch(url):
        raise exc
    return fetch


@pytest.mark.parametrize("exc, expected", [
    (urllib.error.URLError(__import__("ssl").SSLCertVerificationError("CERTIFICATE_VERIFY_FAILED")),
     "certificate check failed"),
    (urllib.error.URLError(TimeoutError("timed out")), "did not answer in time"),
    (urllib.error.URLError(OSError("Name or service not known")), "Check the internet connection"),
])
def test_network_errors_name_the_real_cause(monkeypatch, exc, expected):
    monkeypatch.setattr(rr, "_http_get_json", _failing_fetch(exc))
    monkeypatch.setattr(rr.time, "sleep", lambda s: None)
    with pytest.raises(rr.RoutingError, match=expected):
        rr._osrm_request("/nearest/v1/driving/91.87,24.9", use_cache=False)


def test_https_verification_stays_on():
    import ssl
    assert rr.SSL_CONTEXT.verify_mode == ssl.CERT_REQUIRED
    assert rr.SSL_CONTEXT.check_hostname
