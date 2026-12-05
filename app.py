"""
app.py
------
Main Streamlit Application for Delivery Route Optimizer

HOW TO RUN:
    cd "C:/Delivery Route Optimizer"
    streamlit run app.py
"""

import matplotlib.pyplot as plt
import streamlit as st
from streamlit_folium import st_folium

from core.tsp import create_tsp_problem
from core.optimizer import (
    run_single_algorithm,
    compare_all_algorithms,
    get_comparison_summary,
)
from ui.sidebar import render_sidebar
from ui.map_view import build_route_map, SYLHET_AREAS
from ui.charts import plot_route_2d, plot_convergence, plot_comparison_bar


def format_route_names(route):
    """Return a readable string of Sylhet area names for a route."""
    closed_route = route + [route[0]]
    names = [
        SYLHET_AREAS[i] if i < len(SYLHET_AREAS) else f"Stop {i}"
        for i in closed_route
    ]
    return " → ".join(names)


def main():
    st.set_page_config(
        page_title="Delivery Route Optimizer — Sylhet City",
        page_icon="🚚",
        layout="wide",
    )

    st.title("Delivery Route Optimizer — Sylhet City (TSP)")
    st.caption(
        "Optimizing delivery routes across **Sylhet City** using **Hill Climbing**, "
        "**Simulated Annealing**, and **Genetic Algorithm**."
    )

    # ── 1. Read user settings from sidebar ─────────────────────────────────
    config = render_sidebar()
    num_cities = config["num_cities"]
    seed = config["seed"]
    mode = config["mode"]
    selected_algorithm = config["selected_algorithm"]
    params_by_algo = config["params_by_algo"]

    # ── 2. Build the TSP problem ───────────────────────────────────────────
    problem = create_tsp_problem(num_cities=num_cities, seed=seed)

    # ── 3. Run optimization ────────────────────────────────────────────────
    if mode == "Single Algorithm":
        with st.spinner(f"Running {selected_algorithm}..."):
            result = run_single_algorithm(
                algorithm_name=selected_algorithm,
                problem=problem,
                params=params_by_algo.get(selected_algorithm),
                seed=seed,
            )

        # Key metrics row
        col1, col2, col3 = st.columns(3)
        col1.metric("Algorithm", selected_algorithm)
        col2.metric("Best Distance", f"{result['best_distance']:.2f}")
        col3.metric("Runtime", f"{result['elapsed_time']:.4f} s")

        st.write("**Best Route Order (Sylhet):**", format_route_names(result["best_route"]))

        # Interactive Folium Map
        st.subheader("Interactive Delivery Map — Sylhet City")
        route_map = build_route_map(
            problem["cities"],
            result["best_route"],
            algorithm_name=selected_algorithm,
        )
        st_folium(route_map, width=None, height=430, returned_objects=[])

        # 2D Route + Convergence Charts
        left_col, right_col = st.columns(2)
        with left_col:
            fig_route = plot_route_2d(
                problem["cities"],
                result["best_route"],
                title=f"{selected_algorithm} — 2D Route",
            )
            st.pyplot(fig_route)
            plt.close(fig_route)

        with right_col:
            fig_conv = plot_convergence(
                {selected_algorithm: result["history"]},
                title=f"{selected_algorithm} — Convergence",
            )
            st.pyplot(fig_conv)
            plt.close(fig_conv)

    else:
        with st.spinner("Running all three algorithms..."):
            results = compare_all_algorithms(
                problem=problem,
                params_by_algo=params_by_algo,
                seed=seed,
            )
            summary = get_comparison_summary(results)

        winner = summary[0]
        st.success(
            f"Best Solution: **{winner['algorithm']}** with distance "
            f"**{winner['best_distance']:.2f}** (in {winner['elapsed_time']:.4f} s)"
        )

        # Summary Table
        st.subheader("Algorithm Comparison Summary")
        table_rows = [
            {
                "Rank": idx,
                "Algorithm": row["algorithm"],
                "Best Distance": round(row["best_distance"], 2),
                "Runtime (s)": round(row["elapsed_time"], 4),
                "Iterations / Generations": row["iterations"],
            }
            for idx, row in enumerate(summary, start=1)
        ]
        st.dataframe(table_rows, use_container_width=True, hide_index=True)

        # Bar Chart + Overlaid Convergence Chart
        left_col, right_col = st.columns(2)
        with left_col:
            fig_bar = plot_comparison_bar(summary)
            st.pyplot(fig_bar)
            plt.close(fig_bar)

        with right_col:
            histories = {name: data["history"] for name, data in results.items()}
            fig_conv = plot_convergence(histories, title="Convergence Comparison")
            st.pyplot(fig_conv)
            plt.close(fig_conv)

        # Route Maps & 2D Plots per Algorithm
        st.subheader("Inspect Routes by Algorithm")
        tabs = st.tabs(list(results.keys()))
        for tab, (name, data) in zip(tabs, results.items()):
            with tab:
                st.write(
                    f"**Distance:** {data['best_distance']:.2f} | "
                    f"**Runtime:** {data['elapsed_time']:.4f} s | "
                    f"**Order (Sylhet):** {format_route_names(data['best_route'])}"
                )
                map_col, plot_col = st.columns([3, 2])
                with map_col:
                    route_map = build_route_map(
                        problem["cities"],
                        data["best_route"],
                        algorithm_name=name,
                    )
                    st_folium(
                        route_map,
                        width=None,
                        height=380,
                        returned_objects=[],
                        key=f"map_{name}",
                    )
                with plot_col:
                    fig_route = plot_route_2d(
                        problem["cities"],
                        data["best_route"],
                        title=f"{name} — 2D Route",
                    )
                    st.pyplot(fig_route)
                    plt.close(fig_route)


if __name__ == "__main__":
    main()
