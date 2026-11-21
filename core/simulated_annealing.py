"""
core/simulated_annealing.py
----------------------------
Simulated Annealing Algorithm for TSP

WHAT IS SIMULATED ANNEALING?
  It is inspired by the metallurgy process of heating metal and slowly
  cooling it. When metal is HOT, its atoms move freely and randomly.
  As it COOLS, the atoms gradually settle into a stable, low-energy
  crystal structure — a near-optimal arrangement.

  For TSP:
    - HOT temperature   → algorithm freely accepts worse routes (explores broadly)
    - COLD temperature  → algorithm rarely accepts worse routes (exploits best found)

HOW IT FIXES HILL CLIMBING'S WEAKNESS:
  Hill Climbing NEVER accepts a worse route → gets stuck at local optima.
  Simulated Annealing SOMETIMES accepts a worse route → can escape local optima.

  The key insight: at HIGH temperature, bad moves are accepted often.
  At LOW temperature, bad moves are almost never accepted.
  This "controlled randomness" lets the algorithm jump over small hills
  to eventually settle into a deeper valley (better solution).

THE ACCEPTANCE FORMULA:
  When a new route is WORSE (neighbour_dist > current_dist), we accept it
  with probability:

      P = e^( -(neighbour_dist - current_dist) / temperature )

  - If temperature is HIGH → the exponent is a small negative number → P is close to 1
    (almost certainly accept the worse route)
  - If temperature is LOW  → the exponent is a large negative number → P is close to 0
    (almost never accept the worse route)
  - If the difference in distance is SMALL → P is higher (small bad moves accepted more)
  - If the difference in distance is LARGE → P is lower (big bad moves rarely accepted)

THE COOLING SCHEDULE:
  After each iteration, temperature is reduced:
      temperature = temperature × cooling_rate

  cooling_rate is typically between 0.99 and 0.9999.
  At 0.995: temperature drops by 0.5% each iteration.
"""

import math
import random
from utils.metrics import calculate_route_distance, record_history
from core.tsp import generate_initial_route, swap_two_cities


def run(dist_matrix, num_cities,
        initial_temperature=1000.0,
        cooling_rate=0.995,
        min_temperature=1e-3,
        seed=None):
    """
    Run the Simulated Annealing algorithm on a TSP problem.

    PARAMETERS:
        dist_matrix (list of lists):
            The N x N distance grid. Same format as Hill Climbing.

        num_cities (int):
            Total number of cities.

        initial_temperature (float):
            Starting temperature. Default: 1000.0
            Higher = more random exploration at the start.
            Rule of thumb: set it high enough that ~80% of bad moves
            are accepted at the beginning (broad initial search).

        cooling_rate (float):
            Multiplier applied to temperature each iteration. Default: 0.995
            Must be between 0 and 1 (exclusive).
            - Closer to 1 (e.g. 0.9999) → cools slowly → more exploration → slower
            - Closer to 0 (e.g. 0.9)    → cools fast  → less exploration → faster but
                                           may miss good solutions

        min_temperature (float):
            The algorithm stops when temperature drops below this. Default: 0.001
            This prevents the temperature from shrinking to essentially zero
            and wasting iterations doing pure Hill Climbing.

        seed (int or None):
            Random seed for reproducibility.

    RETURNS:
        Same standard dictionary as Hill Climbing:
        {
            "best_route":    list of city indices
            "best_distance": float
            "history":       list of floats (best distance per iteration)
        }
    """
    if seed is not None:
        random.seed(seed)

    # ── Step 1: Start with a random route ─────────────────────────────────
    current_route    = generate_initial_route(num_cities)
    current_distance = calculate_route_distance(current_route, dist_matrix)

    # Track the BEST solution found anywhere during the entire run
    # (SA can temporarily move to worse solutions, so current isn't always best)
    best_route    = current_route[:]
    best_distance = current_distance

    history = []
    record_history(history, best_distance)

    # ── Step 2: Set starting temperature ──────────────────────────────────
    temperature = initial_temperature

    # ── Step 3: Main loop — run until temperature is too cold ─────────────
    while temperature > min_temperature:

        # Create a neighbour route by swapping two cities
        neighbour_route    = swap_two_cities(current_route)
        neighbour_distance = calculate_route_distance(neighbour_route, dist_matrix)

        # Calculate the change in distance
        delta = neighbour_distance - current_distance

        # ── The core SA decision ──────────────────────────────────────────
        if delta < 0:
            # Neighbour is BETTER → always accept it (same as Hill Climbing)
            current_route    = neighbour_route
            current_distance = neighbour_distance

        else:
            # Neighbour is WORSE → accept it WITH A PROBABILITY
            # Probability = e^(-delta / temperature)
            acceptance_probability = math.exp(-delta / temperature)

            # random.random() returns a float between 0.0 and 1.0
            # If the random number is less than our probability, we accept
            if random.random() < acceptance_probability:
                current_route    = neighbour_route
                current_distance = neighbour_distance
            # Otherwise: do nothing — stay on the current route

        # Update the global best if we found something better
        if current_distance < best_distance:
            best_route    = current_route[:]
            best_distance = current_distance

        # Record for the convergence chart
        record_history(history, best_distance)

        # ── Cool down the temperature ─────────────────────────────────────
        temperature *= cooling_rate

    # ── Step 4: Return in the standard format ─────────────────────────────
    return {
        "best_route":    best_route,
        "best_distance": best_distance,
        "history":       history,
    }
