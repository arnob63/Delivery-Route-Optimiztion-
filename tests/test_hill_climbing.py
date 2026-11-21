"""
tests/test_hill_climbing.py
----------------------------
Unit tests for core/hill_climbing.py

HOW TO RUN:
    cd "C:/Delivery Route Optimizer"
    python -m pytest tests/test_hill_climbing.py -v

WHAT WE ARE TESTING:
    1. The function returns the correct dictionary structure.
    2. The best_route is a valid tour (all cities, no repeats).
    3. The best_distance actually matches the returned best_route.
    4. History is recorded (one entry per iteration + 1 for the start).
    5. The algorithm always finds something better than a terrible route
       (sanity check: it should improve over max_iterations).
    6. The random seed makes results reproducible.
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
from core.tsp import create_tsp_problem
from core.hill_climbing import run
from utils.metrics import calculate_route_distance


# ── Shared fixture: a small 10-city problem used by most tests ─────────────
@pytest.fixture
def small_problem():
    """Returns a 10-city TSP problem with a fixed seed (same every run)."""
    return create_tsp_problem(num_cities=10, seed=42)


# ─────────────────────────────────────────────────────────────────────────────
# 1. Output structure
# ─────────────────────────────────────────────────────────────────────────────

class TestReturnStructure:

    def test_returns_dict(self, small_problem):
        """run() must return a dictionary."""
        result = run(small_problem["dist_matrix"], small_problem["num_cities"], seed=1)
        assert isinstance(result, dict)

    def test_has_all_required_keys(self, small_problem):
        """The dict must contain exactly: best_route, best_distance, history."""
        result = run(small_problem["dist_matrix"], small_problem["num_cities"], seed=1)
        assert "best_route"    in result
        assert "best_distance" in result
        assert "history"       in result

    def test_best_distance_is_float(self, small_problem):
        result = run(small_problem["dist_matrix"], small_problem["num_cities"], seed=1)
        assert isinstance(result["best_distance"], float)

    def test_history_is_list(self, small_problem):
        result = run(small_problem["dist_matrix"], small_problem["num_cities"], seed=1)
        assert isinstance(result["history"], list)

    def test_best_route_is_list(self, small_problem):
        result = run(small_problem["dist_matrix"], small_problem["num_cities"], seed=1)
        assert isinstance(result["best_route"], list)


# ─────────────────────────────────────────────────────────────────────────────
# 2. Route validity
# ─────────────────────────────────────────────────────────────────────────────

class TestRouteValidity:

    def test_route_has_correct_length(self, small_problem):
        """best_route must contain exactly num_cities entries."""
        n = small_problem["num_cities"]
        result = run(small_problem["dist_matrix"], n, seed=1)
        assert len(result["best_route"]) == n

    def test_route_visits_every_city_once(self, small_problem):
        """best_route must contain each city index exactly once — no skips, no repeats."""
        n = small_problem["num_cities"]
        result = run(small_problem["dist_matrix"], n, seed=1)
        assert sorted(result["best_route"]) == list(range(n))

    def test_route_contains_only_valid_indices(self, small_problem):
        """Every city index in best_route must be in the range [0, n-1]."""
        n = small_problem["num_cities"]
        result = run(small_problem["dist_matrix"], n, seed=1)
        for city in result["best_route"]:
            assert 0 <= city < n


# ─────────────────────────────────────────────────────────────────────────────
# 3. Distance consistency
# ─────────────────────────────────────────────────────────────────────────────

class TestDistanceConsistency:

    def test_best_distance_matches_best_route(self, small_problem):
        """
        The reported best_distance must equal the actual distance of best_route.
        This catches bugs where the algorithm returns mismatched route and distance.
        """
        result = run(small_problem["dist_matrix"], small_problem["num_cities"], seed=1)
        actual_distance = calculate_route_distance(
            result["best_route"],
            small_problem["dist_matrix"]
        )
        assert result["best_distance"] == pytest.approx(actual_distance)

    def test_best_distance_is_positive(self, small_problem):
        """A route between cities must always have positive total distance."""
        result = run(small_problem["dist_matrix"], small_problem["num_cities"], seed=1)
        assert result["best_distance"] > 0


# ─────────────────────────────────────────────────────────────────────────────
# 4. History / convergence tracking
# ─────────────────────────────────────────────────────────────────────────────

class TestHistory:

    def test_history_length(self, small_problem):
        """
        History records 1 entry at start + 1 per iteration.
        For max_iterations=100, history should have 101 entries.
        """
        max_iter = 100
        result = run(
            small_problem["dist_matrix"],
            small_problem["num_cities"],
            max_iterations=max_iter,
            seed=1
        )
        assert len(result["history"]) == max_iter + 1

    def test_history_is_non_increasing(self, small_problem):
        """
        Hill Climbing only accepts improvements, so history must NEVER go UP.
        Each entry must be <= the previous entry.
        """
        result = run(
            small_problem["dist_matrix"],
            small_problem["num_cities"],
            max_iterations=500,
            seed=1
        )
        history = result["history"]
        for i in range(1, len(history)):
            assert history[i] <= history[i - 1], (
                f"History went UP at step {i}: {history[i-1]:.2f} → {history[i]:.2f}"
            )

    def test_final_history_equals_best_distance(self, small_problem):
        """The last value in history must equal best_distance."""
        result = run(small_problem["dist_matrix"], small_problem["num_cities"], seed=1)
        assert result["history"][-1] == pytest.approx(result["best_distance"])

    def test_history_values_are_all_floats(self, small_problem):
        result = run(small_problem["dist_matrix"], small_problem["num_cities"], seed=1)
        for val in result["history"]:
            assert isinstance(val, float)


# ─────────────────────────────────────────────────────────────────────────────
# 5. Algorithm behaviour
# ─────────────────────────────────────────────────────────────────────────────

class TestAlgorithmBehaviour:

    def test_improves_over_random(self, small_problem):
        """
        The algorithm's best_distance should be <= the initial random route distance.
        Hill Climbing must never make things worse overall.
        """
        import random as _random
        _random.seed(99)
        from core.tsp import generate_initial_route
        from utils.metrics import calculate_route_distance
        random_route = generate_initial_route(small_problem["num_cities"])
        random_dist = calculate_route_distance(
            random_route, small_problem["dist_matrix"]
        )

        result = run(
            small_problem["dist_matrix"],
            small_problem["num_cities"],
            max_iterations=5000,
            seed=99
        )
        assert result["best_distance"] <= random_dist

    def test_larger_max_iterations_does_not_increase_distance(self, small_problem):
        """
        Running for MORE iterations should give an equal or BETTER result.
        More iterations can only help, never hurt.
        """
        result_short = run(
            small_problem["dist_matrix"],
            small_problem["num_cities"],
            max_iterations=100,
            seed=7
        )
        result_long = run(
            small_problem["dist_matrix"],
            small_problem["num_cities"],
            max_iterations=5000,
            seed=7
        )
        assert result_long["best_distance"] <= result_short["best_distance"]


# ─────────────────────────────────────────────────────────────────────────────
# 6. Reproducibility
# ─────────────────────────────────────────────────────────────────────────────

class TestReproducibility:

    def test_same_seed_same_result(self, small_problem):
        """Two runs with the same seed must produce identical results."""
        result1 = run(small_problem["dist_matrix"], small_problem["num_cities"], seed=42)
        result2 = run(small_problem["dist_matrix"], small_problem["num_cities"], seed=42)
        assert result1["best_distance"] == pytest.approx(result2["best_distance"])
        assert result1["best_route"] == result2["best_route"]


# ─────────────────────────────────────────────────────────────────────────────
# 7. Edge cases
# ─────────────────────────────────────────────────────────────────────────────

class TestEdgeCases:

    def test_two_cities(self):
        """Minimum possible TSP: 2 cities. Distance = A→B + B→A = 2 * d(A,B)."""
        from utils.metrics import build_distance_matrix, euclidean_distance
        cities = [(0, 0), (10, 0)]
        dist_matrix = build_distance_matrix(cities)
        result = run(dist_matrix, 2, seed=0)
        # Only one possible route: [0,1] or [1,0] — both have same total distance
        assert result["best_distance"] == pytest.approx(20.0)

    def test_twenty_cities(self):
        """Larger problem: should still run without error and return valid output."""
        problem = create_tsp_problem(20, seed=5)
        result = run(problem["dist_matrix"], problem["num_cities"], max_iterations=5000, seed=5)
        assert sorted(result["best_route"]) == list(range(20))
        assert result["best_distance"] > 0


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
