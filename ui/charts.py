"""
ui/charts.py
------------
Matplotlib Charts for Route & Convergence Visualization
"""

import matplotlib.pyplot as plt
from ui.map_view import ALGO_COLORS


def plot_route_2d(cities, route, title="Optimized Delivery Route", algorithm_name=None):
    """
    Draw the 2D (x, y) stop positions and the round-trip route,
    using the algorithm's signature color and numbering stops 1, 2, 3...
    """
    fig, ax = plt.subplots(figsize=(6, 4.5))

    line_color = ALGO_COLORS.get(algorithm_name, "#2563eb")

    tour_x = [cities[i][0] for i in route] + [cities[route[0]][0]]
    tour_y = [cities[i][1] for i in route] + [cities[route[0]][1]]

    ax.plot(tour_x, tour_y, color=line_color, linewidth=2.2, zorder=1, label="Route")

    other_x = [cities[i][0] for i in route[1:]]
    other_y = [cities[i][1] for i in route[1:]]
    ax.scatter(other_x, other_y, color="#1e40af", s=70, zorder=2, label="Delivery Stop")

    start_x, start_y = cities[route[0]]
    ax.scatter([start_x], [start_y], color="#16a34a", s=130, marker="s", zorder=3, label="Stop 1 (Start)")

    # Label each stop by visit order (1, 2, 3...)
    for visit_order, city_idx in enumerate(route, start=1):
        x, y = cities[city_idx]
        ax.annotate(str(visit_order), (x, y), textcoords="offset points", xytext=(6, 6), fontsize=8, fontweight="bold")

    ax.set_title(title)
    ax.set_xlabel("East–West Position")
    ax.set_ylabel("North–South Position")
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="best", fontsize=8)
    fig.tight_layout()
    return fig


def plot_convergence(histories_dict, title="How Routes Improved Over Attempts"):
    """
    Plot one or more convergence curves using consistent algorithm colors.
    """
    fig, ax = plt.subplots(figsize=(6.5, 4.5))

    for name, history in histories_dict.items():
        color = ALGO_COLORS.get(name, "#2563eb")
        ax.plot(history, linewidth=2.2, color=color, label=name)

    ax.set_title(title)
    ax.set_xlabel("Attempts")
    ax.set_ylabel("Best Trip Distance")
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="best")
    fig.tight_layout()
    return fig


def plot_comparison_bar(summary):
    """
    Plot side-by-side bar charts comparing Final Distance and Runtime (seconds)
    using consistent algorithm colors.
    """
    names = [row["algorithm"] for row in summary]
    distances = [row["best_distance"] for row in summary]
    times = [row["elapsed_time"] for row in summary]
    colors = [ALGO_COLORS.get(name, "#64748b") for name in names]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))

    bars1 = ax1.bar(names, distances, color=colors)
    ax1.set_title("Total Trip Distance (Lower = Better)")
    ax1.set_ylabel("Distance")
    ax1.tick_params(axis="x", rotation=12)
    for bar, val in zip(bars1, distances):
        ax1.text(bar.get_x() + bar.get_width() / 2, val, f"{val:.1f}",
                 ha="center", va="bottom", fontsize=9)

    bars2 = ax2.bar(names, times, color=colors)
    ax2.set_title("Time Taken in Seconds (Lower = Faster)")
    ax2.set_ylabel("Seconds")
    ax2.tick_params(axis="x", rotation=12)
    for bar, val in zip(bars2, times):
        ax2.text(bar.get_x() + bar.get_width() / 2, val, f"{val:.3f}s",
                 ha="center", va="bottom", fontsize=9)

    fig.tight_layout()
    return fig
