"""
ui/charts.py
------------
Matplotlib Charts for Synthetic 10 km x 10 km Route & Comparison Visualization
"""

import math
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
from ui.map_view import ALGO_COLORS


def _pick_warehouse_tag_pos(wh_x, wh_y, cities):
    """
    Pick a clean position for the WAREHOUSE tag outside the customer cluster
    so it never covers customer markers or labels.
    """
    customers = cities[1:]
    if not customers:
        return (wh_x, min(9.8, wh_y + 1.1))

    xs = [c[0] for c in customers]
    ys = [c[1] for c in customers]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)

    candidates = [
        (wh_x, min(10.05, max_y + 0.85)),
        (wh_x, max(-0.05, min_y - 0.85)),
        (min(9.4, max_x + 0.95), wh_y),
        (max(0.6, min_x - 0.95), wh_y),
        (1.15, 10.05),
        (5.0, 10.05),
        (8.85, 10.05),
        (1.15, -0.05),
        (5.0, -0.05),
        (8.85, -0.05),
        (0.25, 5.0),
        (9.75, 5.0),
    ]

    valid = [(lx, ly) for lx, ly in candidates if -0.1 <= lx <= 10.1 and -0.25 <= ly <= 10.25]

    def _point_to_seg_dist(px, py, x1, y1, x2, y2):
        dx, dy = x2 - x1, y2 - y1
        seg_sq = dx * dx + dy * dy
        if seg_sq == 0:
            return math.hypot(px - x1, py - y1)
        t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / seg_sq))
        return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))

    best_pos = valid[0]
    best_score = -1e9
    for lx, ly in valid:
        min_cust_dist = min(math.hypot(lx - cx, ly - cy) for cx, cy in customers)
        min_line_dist = min(_point_to_seg_dist(cx, cy, wh_x, wh_y, lx, ly) for cx, cy in customers)
        wh_dist = math.hypot(lx - wh_x, ly - wh_y)
        # Keep both the tag AND its leader line clear of customer dots
        score = min(min_cust_dist, 2.0) * 3.0 + min(min_line_dist, 1.2) * 3.5 - wh_dist * 0.25
        if score > best_score:
            best_score = score
            best_pos = (lx, ly)

    return best_pos


def _pick_customer_label_pos(x, y, occupied):
    """
    Pick a non-overlapping (tx, ty) label position right beside a customer dot.
    """
    directions = [
        (1.0, 0.7), (-1.0, 0.7), (1.0, -0.7), (-1.0, -0.7),
        (0.0, 1.0), (0.0, -1.0), (1.15, 0.0), (-1.15, 0.0),
    ]
    radii = [0.42, 0.58, 0.78]

    best_pos = (min(10.1, x + 0.42), min(10.1, y + 0.30))
    best_score = -1e9

    for r in radii:
        for dx, dy in directions:
            tx = x + dx * r
            ty = y + dy * r
            if not (-0.2 <= tx <= 10.2 and -0.15 <= ty <= 10.15):
                continue
            min_dist = min(math.hypot(tx - ox, ty - oy) for ox, oy in occupied)
            # Prefer clear separation first, then staying close to the dot
            score = min(min_dist, 0.95) * 4.0 - r * 0.35
            if score > best_score:
                best_score = score
                best_pos = (tx, ty)

    return best_pos


def plot_synthetic_route(cities, names, route, algorithm_name, title=None):
    """
    Draw one large, city-street-styled 10 km x 10 km route plot:
      - Light gray background with faint street-style grid
      - Thick route line + big clear directional arrows
      - Warehouse = big dark blue square with external WAREHOUSE tag
      - Customers = round markers with VISIT NUMBER (1, 2, 3...) inside
      - Non-overlapping C1, C2... name tags beside each customer
      - Fixed size & safe margins so title and axis labels are never cut off
    """
    fig, ax = plt.subplots(figsize=(8.6, 6.4))
    fig.patch.set_facecolor("#f8fafc")
    ax.set_facecolor("#dde3ea")

    algo_color = ALGO_COLORS.get(algorithm_name, "#2563eb")

    # Faint city-street grid (major blocks + minor streets)
    ax.xaxis.set_major_locator(MultipleLocator(2.0))
    ax.yaxis.set_major_locator(MultipleLocator(2.0))
    ax.xaxis.set_minor_locator(MultipleLocator(0.5))
    ax.yaxis.set_minor_locator(MultipleLocator(0.5))
    ax.grid(True, which="major", color="white", linewidth=1.7, alpha=0.85, zorder=0)
    ax.grid(True, which="minor", color="#eef2f6", linewidth=0.85, alpha=0.70, zorder=0)

    # Closed route: Warehouse -> Stop 1 -> ... -> Warehouse
    closed_route = route + [route[0]]
    route_x = [cities[idx][0] for idx in closed_route]
    route_y = [cities[idx][1] for idx in closed_route]

    # Thick route line with soft white halo underneath
    ax.plot(route_x, route_y, color="white", linewidth=6.2, alpha=0.65, solid_capstyle="round", zorder=2)
    ax.plot(route_x, route_y, color=algo_color, linewidth=3.4, solid_capstyle="round", zorder=3)

    # Big clear directional arrows along each leg
    for step_idx in range(len(closed_route) - 1):
        u = closed_route[step_idx]
        v = closed_route[step_idx + 1]
        x1, y1 = cities[u]
        x2, y2 = cities[v]
        seg_len = math.hypot(x2 - x1, y2 - y1)
        if seg_len < 0.05:
            continue
        # Place arrowhead cleanly along the segment without colliding with circles
        t_start = 0.35 if seg_len > 0.7 else 0.15
        t_end = 0.68 if seg_len > 0.7 else 0.85
        ax.annotate(
            "",
            xy=(x1 + (x2 - x1) * t_end, y1 + (y2 - y1) * t_end),
            xytext=(x1 + (x2 - x1) * t_start, y1 + (y2 - y1) * t_start),
            arrowprops=dict(
                arrowstyle="-|>,head_width=0.45,head_length=0.75",
                color=algo_color,
                lw=2.8,
            ),
            zorder=4,
        )

    # Warehouse: big dark blue square at index 0
    wh_x, wh_y = cities[0]
    ax.scatter(
        [wh_x],
        [wh_y],
        color="#1e3a8a",
        edgecolors="white",
        linewidths=2.0,
        s=340,
        marker="s",
        zorder=6,
    )

    # Place WAREHOUSE tag outside the cluster
    wh_tag_x, wh_tag_y = _pick_warehouse_tag_pos(wh_x, wh_y, cities)
    ax.annotate(
        "WAREHOUSE",
        xy=(wh_x, wh_y),
        xytext=(wh_tag_x, wh_tag_y),
        ha="center",
        va="center",
        fontsize=8.5,
        fontweight="bold",
        color="white",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#1e3a8a", edgecolor="white", lw=1.2),
        arrowprops=dict(arrowstyle="-", color="#1e3a8a", lw=1.3, shrinkA=4, shrinkB=11),
        zorder=8,
    )

    # Track occupied positions to prevent overlapping customer labels
    occupied = list(cities) + [(wh_tag_x, wh_tag_y)]

    # Customers: round markers with VISIT NUMBER (1, 2, 3...) inside + C1, C2... beside
    for visit_num, city_idx in enumerate(route[1:], start=1):
        cx, cy = cities[city_idx]
        ax.scatter(
            [cx],
            [cy],
            s=270,
            marker="o",
            facecolor=algo_color,
            edgecolor="white",
            linewidths=1.8,
            zorder=6,
        )
        ax.text(
            cx,
            cy,
            str(visit_num),
            ha="center",
            va="center",
            fontsize=8.5,
            fontweight="bold",
            color="white",
            zorder=7,
        )

        cust_name = names[city_idx] if city_idx < len(names) else f"C{city_idx}"
        lx, ly = _pick_customer_label_pos(cx, cy, occupied)
        occupied.append((lx, ly))

        ax.annotate(
            cust_name,
            xy=(cx, cy),
            xytext=(lx, ly),
            ha="center",
            va="center",
            fontsize=8.0,
            fontweight="bold",
            color="#0f172a",
            bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="#94a3b8", lw=0.8, alpha=0.92),
            arrowprops=dict(arrowstyle="-", color="#64748b", lw=0.7, alpha=0.65, shrinkA=2, shrinkB=8),
            zorder=7,
        )

    ax.set_title(title or algorithm_name, fontsize=14, fontweight="bold", color=algo_color, pad=12)
    ax.set_xlabel("X (km)", fontsize=10.5, labelpad=8)
    ax.set_ylabel("Y (km)", fontsize=10.5, labelpad=8)
    ax.set_xlim(-0.7, 10.7)
    ax.set_ylim(-0.6, 10.7)
    ax.set_aspect("equal", adjustable="box")
    ax.tick_params(labelsize=9)

    # Fixed subplot margins so all 3 algorithm plots stay identical in size and never clip labels
    fig.subplots_adjust(left=0.10, right=0.97, top=0.90, bottom=0.11)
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
