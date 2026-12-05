"""
ui/sidebar.py
-------------
Streamlit Sidebar Controls (Plain-English & Beginner-Friendly)
"""

import streamlit as st

ALGO_DESCRIPTIONS = {
    "Hill Climbing": (
        "Like walking downhill in fog — only takes steps that immediately "
        "shorten the trip."
    ),
    "Simulated Annealing": (
        "Like cooling hot metal — starts bold (trying riskier routes) and "
        "gradually settles on the best."
    ),
    "Genetic Algorithm": (
        "Like natural selection — combines the best parts of many routes "
        "over generations."
    ),
}


def render_sidebar():
    """
    Render the Streamlit sidebar and return all user-selected settings
    in a single dictionary.
    """
    st.sidebar.header("Trip Settings")

    explain_mode = st.sidebar.toggle(
        "Explain Mode",
        value=True,
        help="Show simple explanations next to charts, tables, and results.",
    )

    # ── 1. Problem Setup ───────────────────────────────────────────────────
    st.sidebar.subheader("1. Delivery Stops")
    num_cities = st.sidebar.slider(
        "Number of Delivery Stops",
        min_value=5,
        max_value=30,
        value=12,
        step=1,
        help="Choose how many places in Sylhet the driver must visit.",
    )
    seed = st.sidebar.number_input(
        "Scenario Number (same number = same stops)",
        min_value=0,
        max_value=9999,
        value=42,
        step=1,
        help="Using the same number keeps the exact same Sylhet stops for a fair comparison.",
    )

    # ── 2. Mode & Algorithm Choice ─────────────────────────────────────────
    st.sidebar.subheader("2. How to Run")
    mode = st.sidebar.radio(
        "Choose Mode",
        options=["Single Algorithm", "Compare All Three"],
        index=1,
        help="Test one method in detail, or race all three methods side by side.",
    )

    selected_algorithm = "Hill Climbing"
    if mode == "Single Algorithm":
        selected_algorithm = st.sidebar.selectbox(
            "Choose Method",
            options=["Hill Climbing", "Simulated Annealing", "Genetic Algorithm"],
            help="Pick which route-finding method to run.",
        )
        st.sidebar.caption(ALGO_DESCRIPTIONS[selected_algorithm])

    # ── 3. Algorithm Parameters ────────────────────────────────────────────
    st.sidebar.subheader("3. Fine-Tune Settings")

    hc_params = {}
    sa_params = {}
    ga_params = {}

    if mode == "Compare All Three" or selected_algorithm == "Hill Climbing":
        with st.sidebar.expander(
            "Hill Climbing Settings",
            expanded=(selected_algorithm == "Hill Climbing"),
        ):
            st.caption(ALGO_DESCRIPTIONS["Hill Climbing"])
            hc_max_iter = st.slider(
                "Attempts",
                min_value=500,
                max_value=20000,
                value=5000,
                step=500,
                help="How many route swaps to try before stopping.",
            )
            hc_params = {"max_iterations": hc_max_iter}

    if mode == "Compare All Three" or selected_algorithm == "Simulated Annealing":
        with st.sidebar.expander(
            "Simulated Annealing Settings",
            expanded=(selected_algorithm == "Simulated Annealing"),
        ):
            st.caption(ALGO_DESCRIPTIONS["Simulated Annealing"])
            sa_temp = st.slider(
                "Starting Boldness (Temperature)",
                min_value=100.0,
                max_value=5000.0,
                value=1000.0,
                step=100.0,
                help="Higher values let the method try riskier routes early on to escape dead ends.",
            )
            sa_cooling = st.select_slider(
                "Cooling Speed",
                options=[0.90, 0.95, 0.98, 0.99, 0.995, 0.999],
                value=0.995,
                help="Controls how slowly it settles down; closer to 1.0 searches more thoroughly.",
            )
            sa_params = {
                "initial_temperature": float(sa_temp),
                "cooling_rate": float(sa_cooling),
            }

    if mode == "Compare All Three" or selected_algorithm == "Genetic Algorithm":
        with st.sidebar.expander(
            "Genetic Algorithm Settings",
            expanded=(selected_algorithm == "Genetic Algorithm"),
        ):
            st.caption(ALGO_DESCRIPTIONS["Genetic Algorithm"])
            ga_pop = st.slider(
                "Group Size (Routes per Round)",
                min_value=10,
                max_value=150,
                value=50,
                step=10,
                help="How many candidate routes compete in each round.",
            )
            ga_gens = st.slider(
                "Attempts (Rounds)",
                min_value=20,
                max_value=500,
                value=200,
                step=20,
                help="How many rounds of combining and improving routes to run.",
            )
            ga_mut = st.slider(
                "Random Change Rate",
                min_value=0.0,
                max_value=0.20,
                value=0.02,
                step=0.01,
                help="Small chance of shuffling a stop to keep fresh ideas in the group.",
            )
            ga_elite = st.slider(
                "Top Routes Kept Safe",
                min_value=0,
                max_value=20,
                value=5,
                step=1,
                help="Number of best routes copied unchanged into the next round.",
            )
            ga_params = {
                "population_size": ga_pop,
                "generations": ga_gens,
                "mutation_rate": float(ga_mut),
                "elite_size": ga_elite,
            }

    return {
        "explain_mode": bool(explain_mode),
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
