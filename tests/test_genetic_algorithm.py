"""
tests/test_genetic_algorithm.py
--------------------------------
Unit tests for core/genetic_algorithm.py

HOW TO RUN:
    cd "C:/Delivery Route Optimizer"
    python -m pytest tests/test_genetic_algorithm.py -v
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import random
import pytest
from core.tsp import create_tsp_problem
from core.genetic_algorithm import (
    create_initial_population,
    rank_population,
    tournament_selection,
    ordered_crossover,
    mutate,
    run,
)
from utils.metrics import calculate_route_distance, build_distance_matrix


@pytest.fixture
def small_problem():
    """10-city TSP problem with a fixed seed."""
    return create_tsp_problem(num_cities=10, seed=42)


# ─────────────────────────────────────────────────────────────────────────────
# 1. Helper functions
# ─────────────────────────────────────────────────────────────────────────────

class TestHelpers:

    def test_create_initial_population(self):
        random.seed(1)
        pop = create_initial_population(population_size=15, num_cities=6)
        assert len(pop) == 15
        for route in pop:
            assert sorted(route) == list(range(6))

    def test_rank_population_is_sorted(self, small_problem):
        random.seed(1)
        pop = create_initial_population(20, small_problem["num_cities"])
        ranked = rank_population(pop, small_problem["dist_matrix"])
        assert len(ranked) == 20
        for i in range(1, len(ranked)):
            assert ranked[i - 1][1] <= ranked[i][1]

    def test_tournament_selection_returns_valid_copy(self, small_problem):
        random.seed(1)
        pop = create_initial_population(10, small_problem["num_cities"])
        ranked = rank_population(pop, small_problem["dist_matrix"])
        winner = tournament_selection(ranked, tournament_size=3)
        assert sorted(winner) == list(range(small_problem["num_cities"]))
        # Modifying winner must not affect ranked population
        winner[0], winner[1] = winner[1], winner[0]
        assert winner != ranked[0][0] or len(winner) < 2

    def test_ordered_crossover_produces_valid_route(self):
        random.seed(10)
        p1 = [0, 1, 2, 3, 4, 5, 6, 7]
        p2 = [7, 5, 3, 1, 6, 4, 2, 0]
        p1_copy = p1[:]
        p2_copy = p2[:]

        for _ in range(30):
            child = ordered_crossover(p1, p2)
            assert len(child) == len(p1)
            assert sorted(child) == list(range(len(p1)))

        # Parents must remain unchanged
        assert p1 == p1_copy
        assert p2 == p2_copy

    def test_mutate_zero_rate_no_change(self):
        route = [0, 1, 2, 3, 4]
        result = mutate(route, mutation_rate=0.0)
        assert result == route
        assert result is not route

    def test_mutate_preserves_valid_route(self):
        random.seed(5)
        route = [0, 1, 2, 3, 4, 5]
        original = route[:]
        for _ in range(20):
            mutated = mutate(route, mutation_rate=0.5)
            assert sorted(mutated) == list(range(6))
        assert route == original


# ─────────────────────────────────────────────────────────────────────────────
# 2. Output structure — identical contract to HC and SA
# ─────────────────────────────────────────────────────────────────────────────

class TestReturnStructure:

    def test_returns_dict(self, small_problem):
        result = run(small_problem["dist_matrix"], small_problem["num_cities"],
                     population_size=20, generations=20, seed=1)
        assert isinstance(result, dict)

    def test_has_all_required_keys(self, small_problem):
        result = run(small_problem["dist_matrix"], small_problem["num_cities"],
                     population_size=20, generations=20, seed=1)
        assert "best_route"    in result
        assert "best_distance" in result
        assert "history"       in result

    def test_types(self, small_problem):
        result = run(small_problem["dist_matrix"], small_problem["num_cities"],
                     population_size=20, generations=20, seed=1)
        assert isinstance(result["best_route"], list)
        assert isinstance(result["best_distance"], float)
        assert isinstance(result["history"], list)


# ─────────────────────────────────────────────────────────────────────────────
# 3. Route validity & distance consistency
# ─────────────────────────────────────────────────────────────────────────────

class TestRouteAndDistance:

    def test_route_visits_every_city_once(self, small_problem):
        n = small_problem["num_cities"]
        result = run(small_problem["dist_matrix"], n,
                     population_size=20, generations=30, seed=1)
        assert len(result["best_route"]) == n
        assert sorted(result["best_route"]) == list(range(n))

    def test_best_distance_matches_best_route(self, small_problem):
        result = run(small_problem["dist_matrix"], small_problem["num_cities"],
                     population_size=20, generations=30, seed=1)
        actual = calculate_route_distance(
            result["best_route"],
            small_problem["dist_matrix"]
        )
        assert result["best_distance"] == pytest.approx(actual)
        assert result["best_distance"] > 0


# ─────────────────────────────────────────────────────────────────────────────
# 4. History tracking & convergence
# ─────────────────────────────────────────────────────────────────────────────

class TestHistory:

    def test_history_length(self, small_problem):
        gens = 40
        result = run(small_problem["dist_matrix"], small_problem["num_cities"],
                     population_size=20, generations=gens, seed=1)
        assert len(result["history"]) == gens + 1

    def test_history_is_non_increasing(self, small_problem):
        result = run(small_problem["dist_matrix"], small_problem["num_cities"],
                     population_size=30, generations=50, seed=1)
        history = result["history"]
        for i in range(1, len(history)):
            assert history[i] <= history[i - 1]

    def test_final_history_equals_best_distance(self, small_problem):
        result = run(small_problem["dist_matrix"], small_problem["num_cities"],
                     population_size=20, generations=30, seed=1)
        assert result["history"][-1] == pytest.approx(result["best_distance"])

    def test_improves_over_initial_generation(self, small_problem):
        result = run(small_problem["dist_matrix"], small_problem["num_cities"],
                     population_size=40, generations=100, seed=42)
        assert result["history"][-1] <= result["history"][0]


# ─────────────────────────────────────────────────────────────────────────────
# 5. Reproducibility & edge cases
# ─────────────────────────────────────────────────────────────────────────────

class TestReproducibilityAndEdgeCases:

    def test_same_seed_same_result(self, small_problem):
        r1 = run(small_problem["dist_matrix"], small_problem["num_cities"],
                 population_size=20, generations=30, seed=7)
        r2 = run(small_problem["dist_matrix"], small_problem["num_cities"],
                 population_size=20, generations=30, seed=7)
        assert r1["best_distance"] == pytest.approx(r2["best_distance"])
        assert r1["best_route"] == r2["best_route"]

    def test_two_cities(self):
        cities = [(0, 0), (10, 0)]
        dist_matrix = build_distance_matrix(cities)
        result = run(dist_matrix, 2, population_size=10, generations=10, seed=0)
        assert result["best_distance"] == pytest.approx(20.0)

    def test_twenty_cities(self):
        problem = create_tsp_problem(20, seed=5)
        result = run(problem["dist_matrix"], problem["num_cities"],
                     population_size=30, generations=50, seed=5)
        assert sorted(result["best_route"]) == list(range(20))
        assert result["best_distance"] > 0

    def test_elite_size_zero_and_larger_than_pop(self, small_problem):
        r_zero = run(small_problem["dist_matrix"], small_problem["num_cities"],
                     population_size=10, generations=10, elite_size=0, seed=1)
        r_big = run(small_problem["dist_matrix"], small_problem["num_cities"],
                    population_size=10, generations=10, elite_size=20, seed=1)
        assert sorted(r_zero["best_route"]) == list(range(10))
        assert sorted(r_big["best_route"]) == list(range(10))


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
