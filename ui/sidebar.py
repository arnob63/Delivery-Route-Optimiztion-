"""
ui/sidebar.py
-------------
Streamlit Sidebar Controls (Synthetic 10 km x 10 km City)
"""

import streamlit as st

ALGO_DESCRIPTIONS = {
    "Hill Climbing": (
        "Like walking downhill in fog — only takes steps that immediately "
        "shorten the trip."
    ),
    "Simulated Annealing": (
        "Like cooling hot metal — starts bold (trying riskier detours) and "
        "gradually settles on the best route."
    ),
    "Genetic Algorithm": (
        "Like natural selection — combines the best parts of many routes "
        "over multiple rounds."
    ),
}


def render_sidebar():
    """
    Render the Streamlit sidebar and return user-selected settings.
    """
    st.sidebar.header("Delivery Settings")

    # ── 1. Synthetic City Setup ────────────────────────────────────────────
    st.sidebar.subheader("1. Customers")
    num_customers = st.sidebar.slider(
        "Number of customers",
        min_value=3,
        max_value=25,
        value=10,
        step=1,
        help="Choose how many customers (C1 to C25) to visit from the Warehouse.",
    )

    # ── 2. Mode & Algorithm Choice ─────────────────────────────────────────
    st.sidebar.subheader("2. How to Run")
    mode = st.sidebar.radio(
        "Choose Mode",
        options=["Run All", "Single Algorithm"],
        index=0,
        help="Run all three algorithms side by side, or test one algorithm at a time.",
    )

    selected_algorithm = "Hill Climbing"
    if mode == "Single Algorithm":
        selected_algorithm = st.sidebar.selectbox(
            "Algorithm",
            options=["Hill Climbing", "Simulated Annealing", "Genetic Algorithm"],
            help="Pick which optimization algorithm to run.",
        )
        st.sidebar.caption(ALGO_DESCRIPTIONS[selected_algorithm])

    # ── 3. Fine-Tune Settings ──────────────────────────────────────────────
    st.sidebar.subheader("3. Algorithm Parameters")

    hc_params = {}
    sa_params = {}
    ga_params = {}

    if mode == "Run All" or selected_algorithm == "Hill Climbing":
        with st.sidebar.expander(
            "Hill Climbing Settings",
            expanded=(mode == "Single Algorithm" and selected_algorithm == "Hill Climbing"),
        ):
            st.caption(ALGO_DESCRIPTIONS["Hill Climbing"])
            hc_max_iter = st.slider(
                "Attempts",
                min_value=500,
                max_value=20000,
                value=5000,
                step=500,
                help="How many two-stop swaps to try before stopping.",
            )
            hc_params = {"max_iterations": hc_max_iter}

    if mode == "Run All" or selected_algorithm == "Simulated Annealing":
        with st.sidebar.expander(
            "Simulated Annealing Settings",
            expanded=(mode == "Single Algorithm" and selected_algorithm == "Simulated Annealing"),
        ):
            st.caption(ALGO_DESCRIPTIONS["Simulated Annealing"])
            sa_temp = st.slider(
                "Starting Temperature",
                min_value=100.0,
                max_value=5000.0,
                value=1000.0,
                step=100.0,
                help="Higher temperature lets the search try worse detours early to escape dead ends.",
            )
            sa_cooling = st.select_slider(
                "Cooling Rate",
                options=[0.90, 0.95, 0.98, 0.99, 0.995, 0.999],
                value=0.995,
                help="Closer to 1.0 cools more slowly and explores more routes.",
            )
            sa_params = {
                "initial_temperature": float(sa_temp),
                "cooling_rate": float(sa_cooling),
            }

    if mode == "Run All" or selected_algorithm == "Genetic Algorithm":
        with st.sidebar.expander(
            "Genetic Algorithm Settings",
            expanded=(mode == "Single Algorithm" and selected_algorithm == "Genetic Algorithm"),
        ):
            st.caption(ALGO_DESCRIPTIONS["Genetic Algorithm"])
            ga_pop = st.slider(
                "Population Size",
                min_value=10,
                max_value=150,
                value=50,
                step=10,
                help="Number of candidate routes competing in each generation.",
            )
            ga_gens = st.slider(
                "Generations",
                min_value=20,
                max_value=500,
                value=200,
                step=20,
                help="Number of rounds to evolve better routes.",
            )
            ga_mut = st.slider(
                "Mutation Rate",
                min_value=0.0,
                max_value=0.20,
                value=0.02,
                step=0.01,
                help="Small probability of swapping stops to keep route variety.",
            )
            ga_elite = st.slider(
                "Elite Size",
                min_value=0,
                max_value=20,
                value=5,
                step=1,
                help="How many top routes are copied unchanged into the next generation.",
            )
            ga_params = {
                "population_size": ga_pop,
                "generations": ga_gens,
                "mutation_rate": float(ga_mut),
                "elite_size": ga_elite,
            }

    return {
        "num_customers": int(num_customers),
        "mode": mode,
        "selected_algorithm": selected_algorithm,
        "params_by_algo": {
            "Hill Climbing": hc_params,
            "Simulated Annealing": sa_params,
            "Genetic Algorithm": ga_params,
        },
    }


# ── Advanced settings shown inside an expander on the main page ──────────
ALGO_CARD_TEXT = {
    "Hill Climbing": "Improves the current route by checking nearby alternatives.",
    "Simulated Annealing": "Sometimes accepts worse routes to escape local optima.",
    "Genetic Algorithm": "Evolves multiple candidate routes using selection, crossover and mutation.",
}
ALGO_ICONS = {"Hill Climbing": "⛰️", "Simulated Annealing": "🔥", "Genetic Algorithm": "🧬"}


def render_algorithm_settings():
    """
    Draw the 'Advanced settings' expander and return the parameters for each
    algorithm. The defaults are tuned for road distances of a few km.
    """
    with st.expander("⚙️ Advanced settings (optional — defaults work well)"):
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown("**⛰️ Hill Climbing**")
            hc_iters = st.number_input("Attempts (swaps to try)", 500, 50000, 5000, 500)
        with c2:
            st.markdown("**🔥 Simulated Annealing**")
            sa_temp = st.number_input("Starting temperature", 1.0, 500.0, 20.0, 1.0,
                                      help="Higher = accepts worse routes more often at the start.")
            sa_cool = st.select_slider("Cooling rate", [0.95, 0.98, 0.99, 0.995, 0.998, 0.999], 0.995,
                                       help="Closer to 1 = cools slower and searches longer.")
        with c3:
            st.markdown("**🧬 Genetic Algorithm**")
            ga_pop = st.number_input("Population size", 10, 300, 50, 10)
            ga_gens = st.number_input("Generations", 10, 1000, 200, 10)
            ga_mut = st.number_input("Mutation rate", 0.0, 0.5, 0.02, 0.01, format="%.2f")
            ga_elite = st.number_input("Elite size", 0, 50, 5, 1)
        st.caption("Random seed is fixed at 42, so the same settings always give the same result.")

    return {
        "Hill Climbing": {"max_iterations": int(hc_iters)},
        "Simulated Annealing": {"initial_temperature": float(sa_temp), "cooling_rate": float(sa_cool)},
        "Genetic Algorithm": {
            "population_size": int(ga_pop),
            "generations": int(ga_gens),
            "mutation_rate": float(ga_mut),
            "elite_size": int(min(ga_elite, ga_pop - 1)),
        },
    }
