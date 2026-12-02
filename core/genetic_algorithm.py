"""
core/genetic_algorithm.py
-------------------------
Genetic Algorithm (GA) for TSP

WHAT IS A GENETIC ALGORITHM?
  It is inspired by Charles Darwin's theory of natural selection ("survival of
  the fittest"). Instead of improving ONE route at a time (like Hill Climbing
  and Simulated Annealing), a Genetic Algorithm maintains a POPULATION of many
  routes at the same time and evolves them over many GENERATIONS.

  In biology:
    - Each route is an INDIVIDUAL (or chromosome).
    - Each city in the route is a GENE.
    - Shorter distance = higher FITNESS (better chance of surviving & reproducing).

  Each generation follows 4 steps:
    1. EVALUATION  — Score every route in the population by its total distance.
    2. SELECTION   — Pick the fittest routes to be "parents" (Tournament Selection).
    3. CROSSOVER   — Combine two parent routes to create a child route (Order Crossover).
    4. MUTATION    — Randomly swap two cities in some children to keep diversity.

  We also use ELITISM: the very best routes from the current generation are
  copied directly into the next generation unchanged, so we never lose our
  best solution so far.

WHY ORDER CROSSOVER (OX1)?
  For TSP, you cannot just cut two routes in half and glue them together,
  because you might get duplicate cities or missing cities!
  Order Crossover (OX1) copies a slice from Parent 1, then fills the remaining
  positions in order from Parent 2 (skipping cities already copied). This
  GUARANTEES every child is a valid TSP tour.

INTERFACE CONTRACT:
  Same input/output format as Hill Climbing and Simulated Annealing:
    run(dist_matrix, num_cities, ..., seed=None)
    returns {"best_route": [...], "best_distance": float, "history": [...]}
"""

import random
from utils.metrics import calculate_route_distance, record_history
from core.tsp import generate_initial_route


def create_initial_population(population_size, num_cities):
    """
    Create the starting population of random routes.

    Parameters:
        population_size (int): how many routes in the population
        num_cities (int):      number of cities in each route

    Returns:
        list of lists: e.g. [[0, 2, 1], [1, 0, 2], ...]
    """
    population = []
    for _ in range(population_size):
        route = generate_initial_route(num_cities)
        population.append(route)
    return population


def rank_population(population, dist_matrix):
    """
    Score every route in the population and sort from best (shortest) to worst.

    Parameters:
        population (list of lists): list of routes
        dist_matrix (list of lists): N x N distance grid

    Returns:
        list of tuples: [(route, distance), ...] sorted by distance ascending.
                        ranked[0] is always the best route in the population.
    """
    scored = []
    for route in population:
        dist = calculate_route_distance(route, dist_matrix)
        scored.append((route, dist))

    # Sort by distance (index 1 of each tuple), smallest first
    scored.sort(key=lambda item: item[1])
    return scored


def tournament_selection(ranked_population, tournament_size=5):
    """
    Select one parent route using Tournament Selection.

    HOW IT WORKS:
      Pick `tournament_size` routes at random from the population, and
      return the one with the shortest distance.
      This gives better routes a higher chance to become parents, while still
      allowing some variety (unlike always picking the #1 route).

    Parameters:
        ranked_population (list): list of (route, distance) tuples
        tournament_size (int):    number of candidates in each tournament

    Returns:
        list: a copy of the winning parent route
    """
    k = min(tournament_size, len(ranked_population))
    contenders = random.sample(ranked_population, k)

    # Pick the contender with the smallest distance (item[1])
    winner_route, _ = min(contenders, key=lambda item: item[1])
    return winner_route[:]


def ordered_crossover(parent1, parent2):
    """
    Create a valid child route by combining two parents (Order Crossover / OX1).

    HOW IT WORKS (example with 6 cities):
      parent1 = [0, 1, 2, 3, 4, 5]
      parent2 = [3, 5, 1, 4, 0, 2]

      1. Pick a random slice from parent1, e.g. indices 1..3 → [1, 2, 3]
         child = [None, 1, 2, 3, None, None]

      2. Loop through parent2 in order:
         - 3 is already in child → skip
         - 5 is not in child → place at first None (index 0)
         - 1 is already in child → skip
         - 4 is not in child → place at next None (index 4)
         - 0 is not in child → place at next None (index 5)
         - 2 is already in child → skip

      Result: child = [5, 1, 2, 3, 4, 0]  ← valid route, no duplicates!

    Parameters:
        parent1 (list): first parent route
        parent2 (list): second parent route

    Returns:
        list: a new valid child route
    """
    n = len(parent1)
    if n < 2:
        return parent1[:]

    # Pick two random cut points and make sure start <= end
    idx1 = random.randint(0, n - 1)
    idx2 = random.randint(0, n - 1)
    start = min(idx1, idx2)
    end = max(idx1, idx2)

    # Step 1: Copy the slice [start : end + 1] from parent1 into child
    child = [None] * n
    for i in range(start, end + 1):
        child[i] = parent1[i]

    # Keep a set of cities already in child for fast lookup
    copied_cities = set(child[start : end + 1])

    # Step 2: Fill remaining None slots using cities from parent2 in order
    fill_pos = 0
    for city in parent2:
        if city not in copied_cities:
            # Move fill_pos to the next empty (None) slot
            while child[fill_pos] is not None:
                fill_pos += 1
            child[fill_pos] = city

    return child


def mutate(route, mutation_rate=0.02):
    """
    Randomly swap cities in a route to maintain genetic diversity.

    For each position in the route, with probability `mutation_rate`,
    swap it with another randomly chosen position.
    Returns a new route without modifying the input list.

    Parameters:
        route (list):          a route (list of city indices)
        mutation_rate (float): probability (0.0 to 1.0) of mutating each position

    Returns:
        list: the mutated (or unchanged) copy of the route
    """
    mutated = route[:]
    n = len(mutated)

    if n < 2:
        return mutated

    for i in range(n):
        if random.random() < mutation_rate:
            # Pick a different position j to swap with
            j = random.randint(0, n - 1)
            while j == i:
                j = random.randint(0, n - 1)
            mutated[i], mutated[j] = mutated[j], mutated[i]

    return mutated


def run(dist_matrix, num_cities,
        population_size=50,
        generations=200,
        mutation_rate=0.02,
        elite_size=5,
        tournament_size=5,
        seed=None):
    """
    Run the Genetic Algorithm on a TSP problem.

    PARAMETERS:
        dist_matrix (list of lists):
            The N x N distance grid. Same format as HC and SA.

        num_cities (int):
            Total number of cities.

        population_size (int):
            Number of routes in each generation. Default: 50.
            Larger = better exploration, but slower per generation.

        generations (int):
            How many generations to evolve. Default: 200.

        mutation_rate (float):
            Probability of swapping a city at each position. Default: 0.02 (2%).
            Too high = random search; too low = population gets stuck.

        elite_size (int):
            Number of top routes copied directly to the next generation. Default: 5.
            Guarantees the best route is never lost.

        tournament_size (int):
            Number of routes compared when picking a parent. Default: 5.

        seed (int or None):
            Random seed for reproducibility.

    RETURNS:
        Same standard dictionary as Hill Climbing and Simulated Annealing:
        {
            "best_route":    list of city indices
            "best_distance": float
            "history":       list of floats (best distance per generation)
        }
    """
    if seed is not None:
        random.seed(seed)

    # ── Step 1: Create and evaluate the initial population ────────────────
    population = create_initial_population(population_size, num_cities)
    ranked = rank_population(population, dist_matrix)

    best_route = ranked[0][0][:]
    best_distance = ranked[0][1]

    history = []
    record_history(history, best_distance)

    # Make sure elite_size never exceeds population_size
    actual_elite_size = min(elite_size, population_size)

    # ── Step 2: Evolve for `generations` generations ──────────────────────
    for _ in range(generations):
        new_population = []

        # Elitism: copy the top `actual_elite_size` routes unchanged
        for i in range(actual_elite_size):
            elite_route = ranked[i][0][:]
            new_population.append(elite_route)

        # Fill the rest of the new population using selection, crossover, mutation
        while len(new_population) < population_size:
            parent1 = tournament_selection(ranked, tournament_size)
            parent2 = tournament_selection(ranked, tournament_size)
            child = ordered_crossover(parent1, parent2)
            child = mutate(child, mutation_rate)
            new_population.append(child)

        # Evaluate the new generation
        population = new_population
        ranked = rank_population(population, dist_matrix)

        # Update global best if this generation produced a shorter route
        if ranked[0][1] < best_distance:
            best_route = ranked[0][0][:]
            best_distance = ranked[0][1]

        record_history(history, best_distance)

    # ── Step 3: Return in the standard format ─────────────────────────────
    return {
        "best_route":    best_route,
        "best_distance": best_distance,
        "history":       history,
    }
