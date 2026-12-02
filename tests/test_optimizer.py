"""
tests/test_optimizer.py
-----------------------
Integration & unit tests for core/optimizer.py

HOW TO RUN:
    cd "C:/Delivery Route Optimizer"
    python -m pytest tests/test_optimizer.py -v
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
from core.tsp import create_tsp_problem
from core.optimizer import (
    ALGORITHMS,
    run_single_algorithm,
    compare_all_algorithms,
    get_comparison_summary,
)
from utils.metrics import calculate_route_distance


@pytest.fixture
def sample_problem():
    return create_tsp_problem(num_cities=10, seed=42)


class TestRunSingleAlgorithm:

    @pytest.mark.parametrize("algo_name", list(ALGORITHMS.keys()))
    def test_runs_each_algorithm_with_standard_output(self, sample_problem, algo_name):
        result = run_single_algorithm(algo_name, sample_problem, seed=42)
        assert result["algorithm"] == algo_name
        assert sorted(result["best_route"]) == list(range(10))
        assert isinstance(result["best_distance"], float)
        assert result["best_distance"] == pytest.approx(
            calculate_route_distance(result["best_route"], sample_problem["dist_matrix"])
        )
        assert isinstance(result["history"], list) and len(result["history"]) > 0
        assert isinstance(result["elapsed_time"], float) and result["elapsed_time"] >= 0.0

    def test_passes_custom_params(self, sample_problem):
        result = run_single_algorithm(
            "Hill Climbing",
            sample_problem,
            params={"max_iterations": 250},
            seed=1,
        )
        assert len(result["history"]) == 251

    def test_invalid_algorithm_raises_value_error(self, sample_problem):
        with pytest.raises(ValueError, match="Unknown algorithm"):
            run_single_algorithm("Random Walk", sample_problem)


class TestCompareAllAlgorithms:

    def test_runs_all_three_algorithms(self, sample_problem):
        results = compare_all_algorithms(
            sample_problem,
            params_by_algo={
                "Hill Climbing": {"max_iterations": 500},
                "Simulated Annealing": {"initial_temperature": 500.0, "cooling_rate": 0.99},
                "Genetic Algorithm": {"population_size": 20, "generations": 30},
            },
            seed=42,
        )
        assert set(results.keys()) == {
            "Hill Climbing",
            "Simulated Annealing",
            "Genetic Algorithm",
        }
        for name, res in results.items():
            assert res["algorithm"] == name
            assert sorted(res["best_route"]) == list(range(10))

    def test_comparison_summary_is_sorted_by_distance(self, sample_problem):
        results = compare_all_algorithms(
            sample_problem,
            params_by_algo={
                "Hill Climbing": {"max_iterations": 300},
                "Simulated Annealing": {"initial_temperature": 300.0, "cooling_rate": 0.98},
                "Genetic Algorithm": {"population_size": 20, "generations": 25},
            },
            seed=42,
        )
        summary = get_comparison_summary(results)
        assert len(summary) == 3
        for i in range(1, len(summary)):
            assert summary[i - 1]["best_distance"] <= summary[i]["best_distance"]
        for row in summary:
            assert "algorithm" in row
            assert "best_distance" in row
            assert "elapsed_time" in row
            assert "iterations" in row


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
