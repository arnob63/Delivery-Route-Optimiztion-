"""
app.py
------
Main Streamlit Application for Delivery Route Optimizer – Sylhet City (TSP)

HOW TO RUN:
    cd "C:/Delivery Route Optimizer"
    streamlit run app.py
"""

import random
import matplotlib.pyplot as plt
import streamlit as st
from streamlit_folium import st_folium

from core.tsp import create_tsp_problem
from core.optimizer import (
    run_single_algorithm,
    compare_all_algorithms,
    get_comparison_summary,
)
from utils.metrics import calculate_route_distance
from ui.sidebar import render_sidebar, ALGO_DESCRIPTIONS
from ui.map_view import build_route_map, SYLHET_AREAS
from ui.charts import plot_route_2d, plot_convergence, plot_comparison_bar


WIN_REASONS = {
    "Hill Climbing": (
        "Hill Climbing won because for this set of stops, simple downhill steps "
        "reached a great route very quickly without getting stuck."
    ),
    "Simulated Annealing": (
        "Simulated Annealing won because it started bold—accepting a few longer "
        "detours early on to escape dead ends—before settling into the shortest loop."
    ),
    "Genetic Algorithm": (
        "Genetic Algorithm won because it tested a whole group of routes at once "
        "and combined their best segments over multiple rounds."
    ),
}


def compute_random_baseline(problem, seed):
    """Compute a single unoptimized random route distance as a fair baseline."""
    rng = random.Random(seed)
    route = list(range(problem["num_cities"]))
    rng.shuffle(route)
    return calculate_route_distance(route, problem["dist_matrix"])


def format_numbered_route(route):
    """Format a route as a clear numbered list: Stop 1 -> Stop 2 -> ..."""
    parts = []
    for idx, city_idx in enumerate(route, start=1):
        area = SYLHET_AREAS[city_idx] if city_idx < len(SYLHET_AREAS) else f"Area {city_idx}"
        if idx == 1:
            parts.append(f"**Stop 1 (Start):** {area}")
        else:
            parts.append(f"**Stop {idx}:** {area}")
    start_area = SYLHET_AREAS[route[0]] if route[0] < len(SYLHET_AREAS) else f"Area {route[0]}"
    parts.append(f"**Return:** {start_area}")
    return " → ".join(parts)


def percent_shorter(best_dist, baseline_dist):
    """Return percentage improvement over the random baseline."""
    if baseline_dist <= 0:
        return 0.0
    return max(0.0, ((baseline_dist - best_dist) / baseline_dist) * 100.0)


def main():
    st.set_page_config(
        page_title="Delivery Route Optimizer – Sylhet City",
        page_icon="🚚",
        layout="wide",
    )

    st.title("Delivery Route Optimizer – Sylhet City (TSP)")
    st.caption(
        "Find the shortest round-trip delivery route across **Sylhet City** "
        "and compare three smart route-finding methods."
    )

    # ── What is this app? ──────────────────────────────────────────────────
    with st.expander("What is this app? (Click to read)", expanded=False):
        st.write(
            "A delivery driver in Sylhet needs to visit several neighborhoods once and "
            "return to the starting depot. Testing every possible order by hand is "
            "almost impossible as stops grow, so we use three smart methods to find "
            "a short trip quickly."
        )
        st.markdown(
            "**How to use this app:**\n"
            "1. Pick the **Number of Delivery Stops** and a **Scenario Number** on the left.\n"
            "2. Choose **Compare All Three** (or test one method) in **How to Run**.\n"
            "3. Check the shortest distance, the **Sylhet Map**, and the charts below."
        )

    # ── 1. Read user settings ──────────────────────────────────────────────
    config = render_sidebar()
    explain_mode = config["explain_mode"]
    num_cities = config["num_cities"]
    seed = config["seed"]
    mode = config["mode"]
    selected_algorithm = config["selected_algorithm"]
    params_by_algo = config["params_by_algo"]

    # ── 2. Build problem & random baseline ─────────────────────────────────
    problem = create_tsp_problem(num_cities=num_cities, seed=seed)
    baseline_distance = compute_random_baseline(problem, seed)

    # ── 3. Run optimization ────────────────────────────────────────────────
    if mode == "Single Algorithm":
        with st.spinner(f"Finding the best route using {selected_algorithm}..."):
            result = run_single_algorithm(
                algorithm_name=selected_algorithm,
                problem=problem,
                params=params_by_algo.get(selected_algorithm),
                seed=seed,
            )

        improvement = percent_shorter(result["best_distance"], baseline_distance)

        st.subheader(f"Result: {selected_algorithm}")
        st.caption(ALGO_DESCRIPTIONS[selected_algorithm])

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Best Trip Distance", f"{result['best_distance']:.2f}")
        col2.metric("Random Route (Baseline)", f"{baseline_distance:.2f}")
        col3.metric("Saved vs Random", f"{improvement:.1f}% shorter")
        col4.metric("Time Taken", f"{result['elapsed_time']:.4f} s")

        if explain_mode:
            st.info(
                f"**Plain-English Summary:** {selected_algorithm} cut the trip distance "
                f"by **{improvement:.1f}%** compared to visiting stops in a random order."
            )

        st.markdown(f"**Visit Order:** {format_numbered_route(result['best_route'])}")

        st.subheader("Sylhet Delivery Map")
        route_map = build_route_map(
            problem["cities"],
            result["best_route"],
            algorithm_name=selected_algorithm,
        )
        st_folium(route_map, width=None, height=430, returned_objects=[])

        left_col, right_col = st.columns(2)
        with left_col:
            fig_route = plot_route_2d(
                problem["cities"],
                result["best_route"],
                title=f"{selected_algorithm} — Stop Layout",
                algorithm_name=selected_algorithm,
            )
            st.pyplot(fig_route)
            plt.close(fig_route)
            st.caption(
                "**What does this mean?** Each number (1, 2, 3...) shows the visit order. "
                "A good route looks like a clean loop without crossing lines."
            )

        with right_col:
            fig_conv = plot_convergence(
                {selected_algorithm: result["history"]},
                title=f"{selected_algorithm} — Progress Over Attempts",
            )
            st.pyplot(fig_conv)
            plt.close(fig_conv)
            st.caption(
                "**What does this mean?** Lines going down = the algorithm finding better routes. "
                "A flat line means it has settled on its best answer."
            )

    else:
        with st.spinner("Racing all three methods on the same Sylhet stops..."):
            results = compare_all_algorithms(
                problem=problem,
                params_by_algo=params_by_algo,
                seed=seed,
            )
            summary = get_comparison_summary(results)

        winner = summary[0]
        fastest = min(summary, key=lambda row: row["elapsed_time"])
        improvement = percent_shorter(winner["best_distance"], baseline_distance)

        # Best Solution Banner
        st.success(
            f"**Best Solution:** **{winner['algorithm']}** found the shortest route "
            f"(**{winner['best_distance']:.2f}** in {winner['elapsed_time']:.4f} s). "
            f"It is **{improvement:.1f}% shorter** than a random route (baseline: {baseline_distance:.2f})."
        )

        if explain_mode:
            st.info(f"**Why did {winner['algorithm']} win?** {WIN_REASONS[winner['algorithm']]}")

        # Comparison Summary Table with Shortest & Fastest badges
        st.subheader("Scoreboard")
        table_rows = []
        for idx, row in enumerate(summary, start=1):
            badges = []
            if row["algorithm"] == winner["algorithm"]:
                badges.append("🏆 Shortest")
            if row["algorithm"] == fastest["algorithm"]:
                badges.append("⚡ Fastest")
            table_rows.append({
                "Rank": idx,
                "Method": row["algorithm"],
                "Badges": " | ".join(badges) if badges else "—",
                "Trip Distance": round(row["best_distance"], 2),
                "vs Random": f"{percent_shorter(row['best_distance'], baseline_distance):.1f}% shorter",
                "Time (s)": round(row["elapsed_time"], 4),
                "Attempts": row["iterations"],
            })

        table_rows.append({
            "Rank": "—",
            "Method": "Random Route (Baseline)",
            "Badges": "Baseline",
            "Trip Distance": round(baseline_distance, 2),
            "vs Random": "0.0%",
            "Time (s)": 0.0,
            "Attempts": 0,
        })
        st.dataframe(table_rows, use_container_width=True, hide_index=True)

        if explain_mode:
            st.caption(
                "**How to read the scoreboard:** Lower **Trip Distance** is better. "
                "**Random Route** shows how long the trip would be without any optimization."
            )

        # Charts side by side
        left_col, right_col = st.columns(2)
        with left_col:
            fig_bar = plot_comparison_bar(summary)
            st.pyplot(fig_bar)
            plt.close(fig_bar)
            st.caption(
                "**What does this mean?** Left: lower bar = shorter trip = better. "
                "Right: lower bar = faster result."
            )

        with right_col:
            histories = {name: data["history"] for name, data in results.items()}
            fig_conv = plot_convergence(histories, title="How Routes Improved Over Attempts")
            st.pyplot(fig_conv)
            plt.close(fig_conv)
            st.caption(
                "**What does this mean?** Lines going down = the algorithm finding better routes. "
                "The lowest line at the right edge won."
            )

        # Route Maps & 2D Plots per Algorithm
        st.subheader("Inspect Each Method's Sylhet Route")
        tabs = st.tabs(list(results.keys()))
        for tab, (name, data) in zip(tabs, results.items()):
            with tab:
                st.caption(ALGO_DESCRIPTIONS[name])
                tab_imp = percent_shorter(data["best_distance"], baseline_distance)
                st.write(
                    f"**Trip Distance:** {data['best_distance']:.2f} "
                    f"({tab_imp:.1f}% shorter than random) | "
                    f"**Time Taken:** {data['elapsed_time']:.4f} s"
                )
                st.markdown(f"**Visit Order:** {format_numbered_route(data['best_route'])}")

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
                        title=f"{name} — Stop Layout",
                        algorithm_name=name,
                    )
                    st.pyplot(fig_route)
                    plt.close(fig_route)
                    st.caption(
                        "**What does this mean?** Numbers 1, 2, 3... show the exact stop order."
                    )


if __name__ == "__main__":
    main()
