"""
ui/sidebar.py
-------------
Streamlit Sidebar Controls

WHAT THIS MODULE DOES:
  Builds the left-hand sidebar in the Streamlit web app where the user
  chooses:
    - Number of cities and random seed
    - Mode: "Single Algorithm" or "Compare All Three"
    - Algorithm-specific parameters (iterations, temperature, population, etc.)

WHY A SEPARATE FILE?
  Keeping all input widgets in ui/sidebar.py keeps app.py short, clean,
  and easy to read.
"""

import streamlit as st


def render_sidebar():
    """
    Render the Streamlit sidebar and return all user-selected settings
    in a single dictionary.
    """
    st.sidebar.header("Configuration")

    # ── 1. Problem Setup ───────────────────────────────────────────────────
    st.sidebar.subheader("1. TSP Problem")
    num_cities = st.sidebar.slider(
        "Number of Cities",
        min_value=5,
        max_value=30,
        value=12,
        step=1,
        help="Total delivery stops to visit.",
    )
    seed = st.sidebar.number_input(
        "Random Seed",
        min_value=0,
        max_value=9999,
        value=42,
        step=1,
        help="Use the same seed for reproducible city layouts.",
    )

    # ── 2. Mode & Algorithm Choice ─────────────────────────────────────────
    st.sidebar.subheader("2. Optimization Mode")
    mode = st.sidebar.radio(
        "Choose Mode",
        options=["Single Algorithm", "Compare All Three"],
        index=1,
    )

    selected_algorithm = "Hill Climbing"
    if mode == "Single Algorithm":
        selected_algorithm = st.sidebar.selectbox(
            "Algorithm",
            options=["Hill Climbing", "Simulated Annealing", "Genetic Algorithm"],
        )

    # ── 3. Algorithm Parameters ────────────────────────────────────────────
    st.sidebar.subheader("3. Algorithm Parameters")

    hc_params = {}
    sa_params = {}
    ga_params = {}

    if mode == "Compare All Three" or selected_algorithm == "Hill Climbing":
        with st.sidebar.expander("Hill Climbing Settings", expanded=(selected_algorithm == "Hill Climbing")):
            hc_max_iter = st.slider(
                "HC Max Iterations",
                min_value=500,
                max_value=20000,
                value=5000,
                step=500,
            )
            hc_params = {"max_iterations": hc_max_iter}

    if mode == "Compare All Three" or selected_algorithm == "Simulated Annealing":
        with st.sidebar.expander("Simulated Annealing Settings", expanded=(selected_algorithm == "Simulated Annealing")):
            sa_temp = st.slider(
                "Initial Temperature",
                min_value=100.0,
                max_value=5000.0,
                value=1000.0,
                step=100.0,
            )
            sa_cooling = st.select_slider(
                "Cooling Rate",
                options=[0.90, 0.95, 0.98, 0.99, 0.995, 0.999],
                value=0.995,
            )
            sa_params = {
                "initial_temperature": float(sa_temp),
                "cooling_rate": float(sa_cooling),
            }

    if mode == "Compare All Three" or selected_algorithm == "Genetic Algorithm":
        with st.sidebar.expander("Genetic Algorithm Settings", expanded=(selected_algorithm == "Genetic Algorithm")):
            ga_pop = st.slider(
                "Population Size",
                min_value=10,
                max_value=150,
                value=50,
                step=10,
            )
            ga_gens = st.slider(
                "Generations",
                min_value=20,
                max_value=500,
                value=200,
                step=20,
            )
            ga_mut = st.slider(
                "Mutation Rate",
                min_value=0.0,
                max_value=0.20,
                value=0.02,
                step=0.01,
            )
            ga_elite = st.slider(
                "Elite Size",
                min_value=0,
                max_value=20,
                value=5,
                step=1,
            )
            ga_params = {
                "population_size": ga_pop,
                "generations": ga_gens,
                "mutation_rate": float(ga_mut),
                "elite_size": ga_elite,
            }

    return {
        "num_cities": int(num_cities),
        "seed": int(seed),
        "mode": mode,
        "selected_algorithm": selected_algorithm,
        "params_by_algo": {
            "Hill Climbing": hc_params,
            "Simulated Annealing": sa_params,
            "Genetic Algorithm": ga_params,
        },
    }
