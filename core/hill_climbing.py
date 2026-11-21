"""
core/hill_climbing.py
----------------------
Hill Climbing Algorithm for TSP

WHAT IS HILL CLIMBING?
  Imagine you are blindfolded on a hilly landscape and your goal is to
  reach the highest point. You feel the ground around you, take a step
  in whichever direction goes UP, and repeat. You stop when every
  direction around you goes DOWN — you are at a local peak.

  For TSP, we flip this: we want the LOWEST distance (shortest route),
  so we always step DOWNHILL (towards shorter routes).

  Steps:
    1. Start with a random route.
    2. Create a neighbour route (swap two cities).
    3. If the neighbour is SHORTER → move to it (keep it).
    4. If the neighbour is LONGER or EQUAL → discard it.
    5. Repeat until no swap improves the route.
    6. Return the best route found.

THE PROBLEM WITH HILL CLIMBING:
  It gets stuck at LOCAL OPTIMA — a route that is better than all its
  immediate neighbours but NOT the globally best route. It can never
  escape because it refuses to accept any worse move.
  Simulated Annealing (Stage 3) fixes this problem.

INTERFACE CONTRACT:
  This module's run() function follows the exact same input/output
  format as Simulated Annealing and Genetic Algorithm, so the UI
  can call any of the three algorithms identically.
"""

import random
from utils.metrics import calculate_route_distance, record_history
from core.tsp import generate_initial_route, swap_two_cities


def run(dist_matrix, num_cities, max_iterations=10000, seed=None):
    """
    Run the Hill Climbing algorithm on a TSP problem.

    PARAMETERS:
        dist_matrix (list of lists):
            The N x N distance grid built by build_distance_matrix().
            dist_matrix[i][j] = distance from city i to city j.

        num_cities (int):
            The total number of cities (N).

        max_iterations (int):
            Maximum number of swap attempts before we stop.
            Default: 10000. This prevents an infinite loop.
            Even if the algorithm finds a local optimum at iteration 500,
            it keeps trying new random swaps up to max_iterations.

        seed (int or None):
            Random seed for reproducibility.
            Use the same seed as create_tsp_problem() so the
            starting route is predictable during demos.

    RETURNS:
        A dictionary with exactly these keys (same format for all 3 algorithms):
        {
            "best_route":    list of city indices  e.g. [0, 3, 1, 4, 2]
            "best_distance": float  — total distance of best_route
            "history":       list of floats — best distance at each iteration
                             Used to draw the convergence chart.
        }
    """
    if seed is not None:
        random.seed(seed)

    # ── Step 1: Generate a random starting route ───────────────────────────
    current_route = generate_initial_route(num_cities)
    current_distance = calculate_route_distance(current_route, dist_matrix)

    # These will track the best solution found across ALL iterations
    best_route = current_route[:]         # copy of the current route
    best_distance = current_distance

    # history records the best distance at each iteration for the chart
    history = []
    record_history(history, best_distance)

    # ── Step 2: Iterate ────────────────────────────────────────────────────
    for iteration in range(max_iterations):

        # Create a neighbour by swapping two cities in the current route
        neighbour_route = swap_two_cities(current_route)
        neighbour_distance = calculate_route_distance(neighbour_route, dist_matrix)

        # ── The core Hill Climbing decision ───────────────────────────────
        # Only accept the neighbour if it is STRICTLY BETTER (shorter).
        # If it's the same or worse, we throw it away.
        if neighbour_distance < current_distance:
            current_route = neighbour_route
            current_distance = neighbour_distance

            # Also update the global best if this is the best we've ever seen
            if current_distance < best_distance:
                best_route = current_route[:]
                best_distance = current_distance

        # Record the best distance found so far (for the convergence chart)
        record_history(history, best_distance)

    # ── Step 3: Return results in the standard format ──────────────────────
    return {
        "best_route":    best_route,
        "best_distance": best_distance,
        "history":       history,
    }
