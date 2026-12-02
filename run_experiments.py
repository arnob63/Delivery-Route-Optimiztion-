"""
run_experiments.py
------------------
Reproducible Benchmark Experiment Script

WHAT THIS SCRIPT DOES:
  1. Saves a reproducible 15-city dataset to data/sample_cities.json.
  2. Runs Hill Climbing, Simulated Annealing, and Genetic Algorithm on
     10, 15, and 20 cities (seed=42).
  3. Prints a clean comparison table of real measured distance and runtime.

HOW TO RUN:
    cd "C:/Delivery Route Optimizer"
    python run_experiments.py
"""

import json
import os
from core.tsp import create_tsp_problem
from core.optimizer import compare_all_algorithms, get_comparison_summary


def save_sample_cities(filepath="data/sample_cities.json", num_cities=15, seed=42):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    problem = create_tsp_problem(num_cities=num_cities, seed=seed)
    payload = {
        "num_cities": problem["num_cities"],
        "seed": seed,
        "cities": problem["cities"],
    }
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    print(f"Saved {num_cities} sample cities to {filepath}\n")


def run_benchmark():
    city_counts = [10, 15, 20]
    seed = 42

    for n in city_counts:
        problem = create_tsp_problem(num_cities=n, seed=seed)
        results = compare_all_algorithms(problem, seed=seed)
        summary = get_comparison_summary(results)

        print(f"=== Benchmark: {n} Cities (seed={seed}) ===")
        print(f"{'Rank':<5} {'Algorithm':<22} {'Best Distance':<15} {'Runtime (s)':<12}")
        print("-" * 58)
        for rank, row in enumerate(summary, start=1):
            print(
                f"{rank:<5} {row['algorithm']:<22} "
                f"{row['best_distance']:<15.2f} {row['elapsed_time']:<12.4f}"
            )
        print()


if __name__ == "__main__":
    save_sample_cities()
    run_benchmark()
