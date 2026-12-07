"""
ui/charts.py
------------
Matplotlib Charts for Synthetic 10 km x 10 km Route & Comparison Visualization
"""

import matplotlib.pyplot as plt
from ui.map_view import ALGO_COLORS


def plot_synthetic_route(cities, names, route, algorithm_name, title=None):
    """
    Draw a large, clean 10 km x 10 km route plot:
      - Warehouse = big square
      - Customers = dots labeled C1, C2...
      - Arrows along the route in visit order, returning to Warehouse
      - Consistent algorithm color everywhere
    """
    fig, ax = plt.subplots(figsize=(6.2, 5.8))
    algo_color = ALGO_COLORS.get(algorithm_name, "#2563eb")

    # Closed route: Warehouse -> ... -> Warehouse
    closed_route = route + [route[0]]

    # Draw arrows along each leg in visit order
    for step_idx in range(len(closed_route) - 1):
        u = closed_route[step_idx]
        v = closed_route[step_idx + 1]
        x1, y1 = cities[u]
        x2, y2 = cities[v]
        ax.annotate(
            "",
            xy=(x2, y2),
            xytext=(x1, y1),
            arrowprops=dict(
                arrowstyle="-|>,head_width=0.35,head_length=0.55",
                color=algo_color,
                lw=2.2,
                shrinkA=9,
                shrinkB=9,
            ),
            zorder=2,
        )

    # Plot customers (all indices except 0) as dots
    cust_x = [cities[i][0] for i in range(1, len(cities))]
    cust_y = [cities[i][1] for i in range(1, len(cities))]
    ax.scatter(
        cust_x,
        cust_y,
        color="#1e293b",
        s=95,
        marker="o",
        zorder=3,
        label="Customer",
    )

    # Plot Warehouse (index 0) as a big square
    wh_x, wh_y = cities[0]
    ax.scatter(
        [wh_x],
        [wh_y],
        color="#15803d",
        edgecolors="black",
        linewidths=1.2,
        s=240,
        marker="s",
        zorder=4,
        label="Warehouse",
    )

    # Label every location ("Warehouse", "C1", "C2", ...)
    for idx, (x, y) in enumerate(cities):
        label = names[idx] if idx < len(names) else f"P{idx}"
        offset = (8, 8) if idx == 0 else (6, 6)
        weight = "bold" if idx == 0 else "normal"
        ax.annotate(
            label,
            (x, y),
            textcoords="offset points",
            xytext=offset,
            fontsize=9.5,
            fontweight=weight,
            color="#0f172a",
            zorder=5,
        )

    ax.set_title(title or algorithm_name, fontsize=13, fontweight="bold", color=algo_color)
    ax.set_xlabel("X (km)")
    ax.set_ylabel("Y (km)")
    ax.set_xlim(-0.2, 10.2)
    ax.set_ylim(-0.2, 10.2)
    ax.set_aspect("equal", adjustable="box")
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="upper right", fontsize=8.5)
    fig.tight_layout()
    return fig


def plot_route_2d(cities, route, title="Optimized Delivery Route", algorithm_name=None):
    """
    Draw the 2D (x, y) stop positions and the round-trip route.
    Kept for backward compatibility with existing tests.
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
    ax.scatter([start_x], [start_y], color="#16a34a", s=130, marker="s", zorder=3, label="Warehouse")

    for visit_order, city_idx in enumerate(route, start=1):
        x, y = cities[city_idx]
        ax.annotate(str(visit_order), (x, y), textcoords="offset points", xytext=(6, 6), fontsize=8, fontweight="bold")

    ax.set_title(title)
    ax.set_xlabel("X (km)")
    ax.set_ylabel("Y (km)")
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="best", fontsize=8)
    fig.tight_layout()
    return fig


def plot_convergence(histories_dict, title="Convergence Curve"):
    """
    Plot one or more convergence curves using consistent algorithm colors.
    """
    fig, ax = plt.subplots(figsize=(6.5, 4.5))

    for name, history in histories_dict.items():
        color = ALGO_COLORS.get(name, "#2563eb")
        ax.plot(history, linewidth=2.2, color=color, label=name)

    ax.set_title(title)
    ax.set_xlabel("Attempts")
    ax.set_ylabel("Best Distance (km)")
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="best")
    fig.tight_layout()
    return fig


def plot_comparison_bar(summary):
    """
    Plot side-by-side bar charts comparing Final Distance (km) and Time (s)
    using consistent algorithm colors.
    """
    names = [row["algorithm"] for row in summary]
    distances = [row["best_distance"] for row in summary]
    times = [row["elapsed_time"] for row in summary]
    colors = [ALGO_COLORS.get(name, "#64748b") for name in names]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))

    bars1 = ax1.bar(names, distances, color=colors)
    ax1.set_title("Truck Route Length (km, Lower = Shorter)")
    ax1.set_ylabel("Truck route length (km)")
    ax1.tick_params(axis="x", rotation=12)
    for bar, val in zip(bars1, distances):
        ax1.text(bar.get_x() + bar.get_width() / 2, val, f"{val:.2f}",
                 ha="center", va="bottom", fontsize=9)

    bars2 = ax2.bar(names, times, color=colors)
    ax2.set_title("Computer Thinking Time (s, Lower = Faster)")
    ax2.set_ylabel("Thinking time (s)")
    ax2.tick_params(axis="x", rotation=12)
    for bar, val in zip(bars2, times):
        ax2.text(bar.get_x() + bar.get_width() / 2, val, f"{val:.4f}s",
                 ha="center", va="bottom", fontsize=9)

    fig.tight_layout()
    return fig
