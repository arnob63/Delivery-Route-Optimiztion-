"""
tests/test_tsp.py
-----------------
Unit tests for core/tsp.py and utils/metrics.py

HOW TO RUN:
    Open a terminal in C:\Delivery Route Optimizer\ and run:
        python -m pytest tests/test_tsp.py -v

    You should see all tests PASSED before moving to the next stage.

WHAT IS A UNIT TEST?
    A unit test checks ONE small thing: "does this function return what
    we expect?" We write tests BEFORE we trust the code. If a test fails,
    we know exactly which function is broken.
"""

import sys
import os

# Add the project root to the path so Python can find our modules
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import math
import pytest

from utils.metrics import (
    euclidean_distance,
    haversine_distance_km,
    build_distance_matrix,
    calculate_route_distance,
    record_history,
)
from core.tsp import (
    generate_random_cities,
    create_tsp_problem,
    load_csv_problem,
    rotate_route_to_warehouse,
    verify_route,
    generate_initial_route,
    swap_two_cities,
)


# ─────────────────────────────────────────────────────────────
# Tests for utils/metrics.py
# ─────────────────────────────────────────────────────────────

class TestEuclideanDistance:

    def test_basic_345_triangle(self):
        """Classic 3-4-5 right triangle: distance should be exactly 5."""
        result = euclidean_distance((0, 0), (3, 4))
        assert result == pytest.approx(5.0), "3-4-5 triangle distance must be 5.0"

    def test_same_city_is_zero(self):
        """Distance from a city to itself must always be 0."""
        result = euclidean_distance((7, 7), (7, 7))
        assert result == 0.0

    def test_horizontal_distance(self):
        """Two cities on the same horizontal line."""
        result = euclidean_distance((0, 5), (10, 5))
        assert result == pytest.approx(10.0)

    def test_vertical_distance(self):
        """Two cities on the same vertical line."""
        result = euclidean_distance((3, 0), (3, 8))
        assert result == pytest.approx(8.0)

    def test_symmetry(self):
        """Distance from A to B must equal distance from B to A."""
        a, b = (1.5, 2.5), (4.0, 6.0)
        assert euclidean_distance(a, b) == pytest.approx(euclidean_distance(b, a))


class TestBuildDistanceMatrix:

    def test_matrix_size(self):
        """Matrix must be N x N for N cities."""
        cities = [(0, 0), (1, 0), (0, 1)]   # 3 cities
        matrix = build_distance_matrix(cities)
        assert len(matrix) == 3
        assert all(len(row) == 3 for row in matrix)

    def test_diagonal_is_zero(self):
        """Every diagonal entry (i, i) must be 0."""
        cities = [(0, 0), (3, 4), (6, 0)]
        matrix = build_distance_matrix(cities)
        for i in range(len(cities)):
            assert matrix[i][i] == 0.0, f"Diagonal at [{i}][{i}] must be 0"

    def test_symmetry(self):
        """matrix[i][j] must equal matrix[j][i]."""
        cities = [(0, 0), (3, 4), (6, 0)]
        matrix = build_distance_matrix(cities)
        n = len(cities)
        for i in range(n):
            for j in range(n):
                assert matrix[i][j] == pytest.approx(matrix[j][i])

    def test_known_distance(self):
        """Spot-check: cities at (0,0) and (3,4) must be 5.0 apart."""
        cities = [(0, 0), (3, 4)]
        matrix = build_distance_matrix(cities)
        assert matrix[0][1] == pytest.approx(5.0)
        assert matrix[1][0] == pytest.approx(5.0)


class TestCalculateRouteDistance:

    def test_simple_square(self):
        """
        Four cities at corners of a 10x10 square.
        Route visits all corners and returns to start.
        Perimeter = 10 + 10 + 10 + 10 = 40.0
        """
        cities = [(0, 0), (10, 0), (10, 10), (0, 10)]
        matrix = build_distance_matrix(cities)
        route = [0, 1, 2, 3]   # visit in order around the square
        total = calculate_route_distance(route, matrix)
        assert total == pytest.approx(40.0)

    def test_different_route_orders_give_different_distances(self):
        """A bad route should have a longer distance than the optimal square route."""
        cities = [(0, 0), (10, 0), (10, 10), (0, 10)]
        matrix = build_distance_matrix(cities)

        good_route = [0, 1, 2, 3]       # follows the square perimeter = 40
        bad_route  = [0, 2, 1, 3]       # criss-crosses = longer

        good_dist = calculate_route_distance(good_route, matrix)
        bad_dist  = calculate_route_distance(bad_route, matrix)
        assert bad_dist > good_dist

    def test_route_wraps_back_to_start(self):
        """The last city connects back to the first (round trip)."""
        cities = [(0, 0), (10, 0), (10, 10)]
        matrix = build_distance_matrix(cities)
        route = [0, 1, 2]
        # 0→1 = 10, 1→2 = 10, 2→0 = sqrt(200) ≈ 14.14
        expected = 10 + 10 + math.sqrt(200)
        result = calculate_route_distance(route, matrix)
        assert result == pytest.approx(expected)


class TestRecordHistory:

    def test_appends_to_list(self):
        """record_history should add one item to the list."""
        history = []
        record_history(history, 123.4)
        assert history == [123.4]

    def test_multiple_records(self):
        """Calling multiple times builds up the full history."""
        history = []
        for dist in [100.0, 90.0, 85.5, 80.1]:
            record_history(history, dist)
        assert history == [100.0, 90.0, 85.5, 80.1]


# ─────────────────────────────────────────────────────────────
# Tests for core/tsp.py
# ─────────────────────────────────────────────────────────────

class TestGenerateRandomCities:

    def test_correct_number_of_cities(self):
        """Should return exactly num_cities cities."""
        cities = generate_random_cities(10)
        assert len(cities) == 10

    def test_cities_are_tuples(self):
        """Each city should be a tuple of two numbers."""
        cities = generate_random_cities(5, seed=42)
        for city in cities:
            assert isinstance(city, tuple)
            assert len(city) == 2

    def test_cities_within_grid(self):
        """All (x, y) values must be within [0, grid_size]."""
        grid = 100
        cities = generate_random_cities(50, grid_size=grid, seed=7)
        for x, y in cities:
            assert 0 <= x <= grid
            assert 0 <= y <= grid

    def test_seed_gives_reproducible_results(self):
        """Same seed → same cities every time."""
        cities1 = generate_random_cities(10, seed=99)
        cities2 = generate_random_cities(10, seed=99)
        assert cities1 == cities2

    def test_different_seeds_give_different_results(self):
        """Different seeds → different cities (almost certainly)."""
        cities1 = generate_random_cities(10, seed=1)
        cities2 = generate_random_cities(10, seed=2)
        assert cities1 != cities2


class TestCreateTSPProblem:

    def test_returns_dict_with_correct_keys(self):
        """The returned dict must have exactly these three keys."""
        problem = create_tsp_problem(5, seed=42)
        assert "cities" in problem
        assert "dist_matrix" in problem
        assert "num_cities" in problem

    def test_num_cities_matches_request(self):
        for n in [5, 10, 20]:
            problem = create_tsp_problem(n, seed=0)
            assert problem["num_cities"] == n
            assert len(problem["cities"]) == n

    def test_dist_matrix_is_square(self):
        """Distance matrix must be N x N."""
        n = 7
        problem = create_tsp_problem(n, seed=0)
        matrix = problem["dist_matrix"]
        assert len(matrix) == n
        assert all(len(row) == n for row in matrix)


class TestGenerateInitialRoute:

    def test_contains_all_cities(self):
        """Route must contain every city index exactly once."""
        n = 8
        route = generate_initial_route(n)
        assert sorted(route) == list(range(n))

    def test_correct_length(self):
        """Route length must equal num_cities."""
        route = generate_initial_route(12)
        assert len(route) == 12

    def test_is_a_list(self):
        route = generate_initial_route(5)
        assert isinstance(route, list)


class TestSwapTwoCities:

    def test_same_length(self):
        """Swapped route must have same length as original."""
        original = [0, 1, 2, 3, 4]
        new_route = swap_two_cities(original)
        assert len(new_route) == len(original)

    def test_contains_same_cities(self):
        """Swapped route must contain exactly the same cities."""
        original = [0, 1, 2, 3, 4]
        new_route = swap_two_cities(original)
        assert sorted(new_route) == sorted(original)

    def test_original_is_unchanged(self):
        """The original route must NOT be modified."""
        original = [0, 1, 2, 3, 4]
        original_copy = original[:]
        swap_two_cities(original)
        assert original == original_copy

    def test_exactly_two_positions_differ(self):
        """
        After a swap, exactly 2 positions should differ (unless the two
        swapped positions happened to have the same value, which can't
        happen since all city indices are unique).
        """
        original = [0, 1, 2, 3, 4]
        # Run many times to avoid lucky matches
        differences_found = False
        for _ in range(20):
            new_route = swap_two_cities(original)
            diff_count = sum(1 for a, b in zip(original, new_route) if a != b)
            assert diff_count == 2, f"Expected 2 differences, got {diff_count}"
            differences_found = True
        assert differences_found


class TestHaversineAndCSVLoader:

    def test_haversine_known_pair(self):
        """1 degree of latitude on a sphere of radius 6371 km is ~111.19 km."""
        dist = haversine_distance_km((0.0, 0.0), (1.0, 0.0))
        assert dist == pytest.approx(111.1949, rel=1e-3)
        assert haversine_distance_km((24.8949, 91.8687), (24.8949, 91.8687)) == 0.0

    def test_load_csv_problem_26_rows(self):
        """data/grid_locations.csv must load 26 rows (Warehouse + C1..C25) on a 10 km x 10 km grid."""
        csv_path = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "data", "grid_locations.csv")
        )
        problem = load_csv_problem(csv_path)
        assert problem["num_cities"] == 26
        assert problem["names"][0] == "Warehouse"
        assert problem["names"][1:] == [f"C{i}" for i in range(1, 26)]
        assert problem["types"][0] == "warehouse"
        assert problem["unit"] == "km"
        assert problem["is_synthetic"] is True
        assert len(problem["dist_matrix"]) == 26
        for x_km, y_km in problem["cities"]:
            assert 0.0 <= x_km <= 10.0
            assert 0.0 <= y_km <= 10.0

    def test_load_csv_subset_and_rotate_verify(self):
        """Slicing 5 customers returns 6 rows, and rotation preserves a valid Warehouse tour."""
        csv_path = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "data", "grid_locations.csv")
        )
        problem = load_csv_problem(csv_path, num_customers=5)
        assert problem["num_cities"] == 6
        rotated = rotate_route_to_warehouse([3, 1, 0, 4, 2, 5], warehouse_index=0)
        assert rotated == [0, 4, 2, 5, 3, 1]
        assert verify_route(rotated, num_cities=6, warehouse_index=0) is True


# ─────────────────────────────────────────────────────────────
# Entry point: run with  python tests/test_tsp.py
# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
