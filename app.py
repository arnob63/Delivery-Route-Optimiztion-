"""
app.py
------
Main Streamlit Application for Delivery Route Optimizer (Synthetic 10 km x 10 km City)

HOW TO RUN:
    cd "C:/Delivery Route Optimizer"
    streamlit run app.py
"""

import os
import matplotlib.pyplot as plt
import streamlit as st

from core.tsp import (
    load_csv_problem,
    rotate_route_to_warehouse,
    verify_route,
)
from core.optimizer import (
    run_single_algorithm,
    compare_all_algorithms,
    get_comparison_summary,
)
from ui.sidebar import render_sidebar, ALGO_DESCRIPTIONS
from ui.charts import plot_synthetic_route, plot_comparison_bar

DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "locations.csv")
DEFAULT_SEED = 42


def format_route_text(route, names):
    """Format a rotated route as: Warehouse -> C3 -> C7 -> ... -> Warehouse."""
    closed = route + [route[0]]
    return " -> ".join(names[idx] for idx in closed)


def render_algorithm_card(name, data, problem, num_customers):
    """Render one big Matplotlib route plot, result card, and route check."""
    rotated_route = rotate_route_to_warehouse(
        data["best_route"],
        warehouse_index=problem["warehouse_index"],
    )
    is_valid = verify_route(
        rotated_route,
        num_cities=problem["num_cities"],
        warehouse_index=problem["warehouse_index"],
    )

    fig = plot_synthetic_route(
        cities=problem["cities"],
        names=problem["names"],
        route=rotated_route,
        algorithm_name=name,
        title=name,
    )
    st.pyplot(fig)
    plt.close(fig)

    with st.container(border=True):
        st.markdown(f"**Truck route length:** `{data['best_distance']:.2f} km`")
        st.markdown(f"**Computer thinking time:** `{data['elapsed_time']:.4f} s`")
        st.markdown(f"**Route:** {format_route_text(rotated_route, problem['names'])}")

    if is_valid:
        st.success(
            f"Route check: All {num_customers} customers visited once. "
            "Starts and ends at Warehouse."
        )
    else:
        st.error("Route check failed: invalid route order.")


def main():
    st.set_page_config(
        page_title="Delivery Route Optimizer (TSP)",
        page_icon="🚚",
        layout="wide",
    )

    st.title("Delivery Route Optimizer (TSP)")
    st.caption(
        "Synthetic sample data on a **10 km × 10 km** city grid "
        "(1 Warehouse + up to 25 Customers, generated with seed 42)."
    )
    st.info("Distance = straight line between two points, in km. Not road distance.")

    # ── How Does It Work? ──────────────────────────────────────────────────
    with st.expander("How Does It Work?", expanded=False):
        st.write(
            "A delivery driver starts at the **Warehouse**, visits every customer "
            "exactly once, and returns to the **Warehouse**. Trying every order by "
            "hand gets slow quickly, so we compare three AI search methods:"
        )
        st.markdown(
            f"- **Hill Climbing:** {ALGO_DESCRIPTIONS['Hill Climbing']}\n"
            f"- **Simulated Annealing:** {ALGO_DESCRIPTIONS['Simulated Annealing']}\n"
            f"- **Genetic Algorithm:** {ALGO_DESCRIPTIONS['Genetic Algorithm']}\n\n"
            "*Note: All locations in `data/locations.csv` are synthetic sample data.*"
        )

    # ── 1. Read sidebar settings & load CSV ────────────────────────────────
    config = render_sidebar()
    num_customers = config["num_customers"]
    mode = config["mode"]
    selected_algorithm = config["selected_algorithm"]
    params_by_algo = config["params_by_algo"]

    problem = load_csv_problem(DATA_PATH, num_customers=num_customers)

    # ── 2. Run chosen mode ─────────────────────────────────────────────────
    if mode == "Single Algorithm":
        with st.spinner(f"Running {selected_algorithm}..."):
            result = run_single_algorithm(
                algorithm_name=selected_algorithm,
                problem=problem,
                params=params_by_algo.get(selected_algorithm),
                seed=DEFAULT_SEED,
            )

        st.subheader(f"Route Result — {selected_algorithm}")
        st.caption(ALGO_DESCRIPTIONS[selected_algorithm])
        render_algorithm_card(selected_algorithm, result, problem, num_customers)

    else:
        with st.spinner("Running all three algorithms..."):
            results = compare_all_algorithms(
                problem=problem,
                params_by_algo=params_by_algo,
                seed=DEFAULT_SEED,
            )
            summary = get_comparison_summary(results)

        winner = summary[0]
        fastest = min(summary, key=lambda row: row["elapsed_time"])

        # One big route plot at a time using tabs (identical size across all 3)
        st.subheader("Route Plots")
        tab_names = list(results.keys())
        tabs = st.tabs(tab_names)
        for tab, name in zip(tabs, tab_names):
            with tab:
                render_algorithm_card(name, results[name], problem, num_customers)

        # One comparison table with Shortest & Fastest badges
        st.subheader("Comparison Table")
        table_rows = []
        for row in summary:
            badges = []
            if row["algorithm"] == winner["algorithm"]:
                badges.append("🏆 Shortest")
            if row["algorithm"] == fastest["algorithm"]:
                badges.append("⚡ Fastest")
            table_rows.append({
                "Algorithm": row["algorithm"],
                "Truck route length (km)": round(row["best_distance"], 2),
                "Computer thinking time (s)": round(row["elapsed_time"], 4),
                "Badges": " | ".join(badges) if badges else "—",
            })
        st.dataframe(table_rows, width="stretch", hide_index=True)
        st.caption(
            "Thinking time = how long the algorithm took to find the route. "
            "It is not the delivery time."
        )

        # One comparison bar chart
        st.subheader("Route Length & Thinking Time Comparison")
        fig_bar = plot_comparison_bar(summary)
        st.pyplot(fig_bar)
        plt.close(fig_bar)


if __name__ == "__main__":
    main()
