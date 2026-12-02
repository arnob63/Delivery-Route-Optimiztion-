"""
ui/charts.py
------------
Matplotlib Charts for Route & Convergence Visualization

WHAT THIS MODULE DOES:
  Provides three clean chart functions:
    1. plot_route_2d()       — 2D scatter + path plot of a delivery route
    2. plot_convergence()    — line chart of best distance vs iteration/generation
    3. plot_comparison_bar() — bar chart comparing final distance & runtime
"""

import matplotlib.pyplot as plt


def plot_route_2d(cities, route, title="Optimized Delivery Route"):
    """
    Draw the 2D (x, y) city positions and the round-trip route.

    Returns:
        matplotlib.figure.Figure
    """
    fig, ax = plt.subplots(figsize=(6, 4.5))

    # Build closed tour coordinates
    tour_x = [cities[i][0] for i in route] + [cities[route[0]][0]]
    tour_y = [cities[i][1] for i in route] + [cities[route[0]][1]]

    # Plot route lines
    ax.plot(tour_x, tour_y, color="#2563eb", linewidth=2, zorder=1, label="Route")

    # Plot all stops
    other_x = [cities[i][0] for i in route[1:]]
    other_y = [cities[i][1] for i in route[1:]]
    ax.scatter(other_x, other_y, color="#1e40af", s=65, zorder=2, label="Delivery Stop")

    # Highlight starting depot
    start_x, start_y = cities[route[0]]
    ax.scatter([start_x], [start_y], color="#16a34a", s=120, marker="s", zorder=3, label="Depot (Start)")

    # Label each city with its index
    for idx, (x, y) in enumerate(cities):
        ax.annotate(str(idx), (x, y), textcoords="offset points", xytext=(5, 5), fontsize=8)

    ax.set_title(title)
    ax.set_xlabel("X Coordinate")
    ax.set_ylabel("Y Coordinate")
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="best", fontsize=8)
    fig.tight_layout()
    return fig


def plot_convergence(histories_dict, title="Convergence Curve (Best Distance Over Time)"):
    """
    Plot one or more convergence curves.

    Parameters:
        histories_dict (dict): {algorithm_name: [dist_0, dist_1, ...]}

    Returns:
        matplotlib.figure.Figure
    """
    fig, ax = plt.subplots(figsize=(6.5, 4.5))

    for name, history in histories_dict.items():
        ax.plot(history, linewidth=2, label=name)

    ax.set_title(title)
    ax.set_xlabel("Iteration / Generation")
    ax.set_ylabel("Best Route Distance")
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="best")
    fig.tight_layout()
    return fig


def plot_comparison_bar(summary):
    """
    Plot side-by-side bar charts comparing Final Distance and Runtime (seconds).

    Parameters:
        summary (list of dicts): output from get_comparison_summary()

    Returns:
        matplotlib.figure.Figure
    """
    names = [row["algorithm"] for row in summary]
    distances = [row["best_distance"] for row in summary]
    times = [row["elapsed_time"] for row in summary]
    colors = ["#16a34a", "#2563eb", "#f59e0b"][:len(names)]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))

    # Left: Best Distance (lower is better)
    bars1 = ax1.bar(names, distances, color=colors)
    ax1.set_title("Final Best Distance (Lower is Better)")
    ax1.set_ylabel("Total Distance")
    ax1.tick_params(axis="x", rotation=15)
    for bar, val in zip(bars1, distances):
        ax1.text(bar.get_x() + bar.get_width() / 2, val, f"{val:.1f}",
                 ha="center", va="bottom", fontsize=9)

    # Right: Runtime in seconds
    bars2 = ax2.bar(names, times, color=colors)
    ax2.set_title("Execution Time (Seconds)")
    ax2.set_ylabel("Time (s)")
    ax2.tick_params(axis="x", rotation=15)
    for bar, val in zip(bars2, times):
        ax2.text(bar.get_x() + bar.get_width() / 2, val, f"{val:.3f}s",
                 ha="center", va="bottom", fontsize=9)

    fig.tight_layout()
    return fig
