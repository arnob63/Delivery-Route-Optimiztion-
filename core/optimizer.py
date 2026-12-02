"""
core/optimizer.py
-----------------
Unified Algorithm Runner & Comparison Module

WHAT THIS MODULE DOES:
  Connects all three optimization algorithms (Hill Climbing, Simulated Annealing,
  and Genetic Algorithm) behind ONE clean interface.

WHY WE NEED IT:
  Instead of the Streamlit UI importing and calling three separate modules with
  different function names and timing logic, the UI simply calls:
    - run_single_algorithm(name, problem, params, seed)
    - compare_all_algorithms(problem, params_by_algo, seed)

  This keeps the UI clean and guarantees all three algorithms are tested on the
  EXACT SAME TSP problem when comparing them.
"""

import time
from core.hill_climbing import run as run_hill_climbing
from core.simulated_annealing import run as run_simulated_annealing
from core.genetic_algorithm import run as run_genetic_algorithm


# Mapping from display name -> algorithm run() function
ALGORITHMS = {
    "Hill Climbing":       run_hill_climbing,
    "Simulated Annealing": run_simulated_annealing,
    "Genetic Algorithm":   run_genetic_algorithm,
}


def run_single_algorithm(algorithm_name, problem, params=None, seed=None):
    """
    Run one chosen algorithm on a TSP problem and measure its execution time.

    Parameters:
        algorithm_name (str):
            Must be one of: "Hill Climbing", "Simulated Annealing",
            "Genetic Algorithm".
        problem (dict):
            Dictionary from create_tsp_problem() containing "dist_matrix"
            and "num_cities".
        params (dict or None):
            Optional algorithm-specific parameters (e.g. {"max_iterations": 5000}).
        seed (int or None):
            Random seed for reproducibility.

    Returns:
        dict with keys:
            "algorithm"     -> str, algorithm name
            "best_route"    -> list of city indices
            "best_distance" -> float, total route distance
            "history"       -> list of floats, best distance per step
            "elapsed_time"  -> float, runtime in seconds
    """
    if algorithm_name not in ALGORITHMS:
        valid_names = ", ".join(ALGORITHMS.keys())
        raise ValueError(
            f"Unknown algorithm '{algorithm_name}'. Choose from: {valid_names}"
        )

    algo_func = ALGORITHMS[algorithm_name]
    algo_params = dict(params) if params else {}

    start_time = time.perf_counter()
    result = algo_func(
        dist_matrix=problem["dist_matrix"],
        num_cities=problem["num_cities"],
        seed=seed,
        **algo_params,
    )
    elapsed_time = time.perf_counter() - start_time

    return {
        "algorithm":     algorithm_name,
        "best_route":    result["best_route"],
        "best_distance": result["best_distance"],
        "history":       result["history"],
        "elapsed_time":  elapsed_time,
    }


def compare_all_algorithms(problem, params_by_algo=None, seed=None):
    """
    Run ALL three algorithms on the exact same TSP problem for a fair comparison.

    Parameters:
        problem (dict):
            Dictionary from create_tsp_problem().
        params_by_algo (dict or None):
            Optional mapping of algorithm_name -> params dict.
            Example: {"Hill Climbing": {"max_iterations": 5000}}
        seed (int or None):
            Random seed passed to each algorithm.

    Returns:
        dict: {
            "Hill Climbing":       {...result...},
            "Simulated Annealing": {...result...},
            "Genetic Algorithm":   {...result...},
        }
    """
    params_by_algo = params_by_algo or {}
    results = {}

    for name in ALGORITHMS:
        algo_params = params_by_algo.get(name)
        results[name] = run_single_algorithm(
            algorithm_name=name,
            problem=problem,
            params=algo_params,
            seed=seed,
        )

    return results


def get_comparison_summary(results):
    """
    Create a ranked summary list from compare_all_algorithms() output.
    Sorted from shortest best_distance (rank 1 = winner) to longest.

    Parameters:
        results (dict): output from compare_all_algorithms()

    Returns:
        list of dicts: sorted summary rows ready for tables and charts.
    """
    summary = []
    for name, data in results.items():
        summary.append({
            "algorithm":     name,
            "best_distance": data["best_distance"],
            "elapsed_time":  data["elapsed_time"],
            "iterations":    len(data["history"]) - 1,
        })

    summary.sort(key=lambda row: row["best_distance"])
    return summary
