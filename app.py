"""
app.py
------
Delivery Route Optimizer — Streamlit dashboard.

HOW TO RUN:
    cd "C:/Delivery Route Optimizer"
    streamlit run app.py

WORKFLOW (what happens, step by step):
  1. Load the fixed synthetic dataset (data/locations.csv): 1 warehouse + 10 customers.
  2. Ask OSRM for the ROAD distance (km) between every pair of stops -> distance matrix.
  3. Give that SAME matrix to Hill Climbing, Simulated Annealing and Genetic Algorithm.
  4. Each algorithm returns its best visiting order and its total road distance.
  5. Ask OSRM for the street-by-street shape of the chosen order and draw it on the map.
"""

import os

import matplotlib.pyplot as plt
import streamlit as st
from streamlit_folium import st_folium

from core.optimizer import ALGORITHMS, run_single_algorithm
from core.road_routing import (RoutingError, get_all_pair_routes, get_road_distance_matrix,
                                get_road_route, snap_to_road)
from core.tsp import (
    build_problem_from_matrix,
    build_straight_line_matrix,
    MAX_CUSTOMERS,
    MIN_CUSTOMERS,
    SYLHET_AREA,
    add_customer_point,
    load_latlon_locations,
    move_warehouse_point,
    point_in_area,
    remove_nearest_customer,
    rotate_route_to_warehouse,
    validate_custom_locations,
    verify_route,
)
from ui.charts import plot_comparison_bar
from ui.map_view import ALGO_COLORS, build_pick_map, build_road_route_map
from ui.sidebar import ALGO_CARD_TEXT, ALGO_ICONS, render_algorithm_settings

DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "locations.csv")
SEED = 42
DEMO_AREA = "Sylhet City, Bangladesh (fixed demo area)"
VIEW_SELECTED = "Selected route"
VIEW_ALL_ALGOS = "All algorithms' routes"
VIEW_ALL_LEGS = "All possible road connections"

CSS = """
<style>
.block-container {padding-top: 1.6rem; max-width: 1350px;}
h1 {font-weight: 800 !important; letter-spacing: -0.5px;}
.step-title {font-size: 1.35rem; font-weight: 700; margin: 1.2rem 0 .3rem 0;}
.step-num {display:inline-block; background:#2563eb; color:#fff; border-radius:50%;
           width:30px; height:30px; line-height:30px; text-align:center; margin-right:8px; font-size:1rem;}
.seq-item {padding: 5px 0; border-bottom: 1px solid rgba(148,163,184,.25); font-size: .95rem;}
.seq-badge {display:inline-block; min-width:26px; height:26px; line-height:26px; border-radius:50%;
            color:#fff; text-align:center; font-weight:700; font-size:.8rem; margin-right:8px;}
.seq-wh {border-radius:6px; background:#0f172a;}
.seq-leg {float:right; color:#64748b; font-size:.85rem;}
</style>
"""


def step_title(number, text):
    st.markdown(f'<div class="step-title"><span class="step-num">{number}</span>{text}</div>',
                unsafe_allow_html=True)


# ── Cached data access (avoids repeated file reads and OSRM requests) ─────
@st.cache_data(show_spinner=False)
def cached_locations(path):
    return load_latlon_locations(path)


@st.cache_data(show_spinner=False)
def cached_road_matrix(points):
    return get_road_distance_matrix(list(points))


@st.cache_data(show_spinner=False)
def cached_road_route(points_in_order):
    return get_road_route(list(points_in_order))


@st.cache_data(show_spinner=False)
def cached_all_pairs(points):
    return get_all_pair_routes(list(points))


def reset_results():
    st.session_state.results = {}
    st.session_state.shown = None


def init_state():
    defaults = {"dataset_loaded": False, "distance_mode": "road", "results": {},
                "shown": None, "last_params": None, "routing_error": None,
                "custom_locations": None}
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


# ── Section 1: dataset ─────────────────────────────────────────────────────
def restore_sample():
    cached_locations.clear()
    st.session_state.custom_locations = None
    st.session_state.distance_mode = "road"
    st.session_state.routing_error = None
    st.session_state.pop("draft_points", None)
    st.session_state.pop("show_editor", None)
    reset_results()


def locations_csv(locations):
    lines = ["location_id,name,type,latitude,longitude"]
    lines += [f'{i},"{loc["name"]}",{loc["type"]},{loc["lat"]:.6f},{loc["lon"]:.6f}'
              for i, loc in enumerate(locations)]
    return "\n".join(lines).encode("utf-8")


PICK_ADD = "➕ Add a customer"
PICK_REMOVE = "➖ Remove a customer"
PICK_WAREHOUSE = "🏭 Move the warehouse"


def handle_map_click(click, action):
    """Apply ONE click on the picking map to the draft points (snapped to a road)."""
    lat, lon = click["lat"], click["lng"]
    draft = st.session_state.draft_points
    try:
        if action == PICK_REMOVE:
            draft, name = remove_nearest_customer(draft, lat, lon)
            st.session_state.pick_msg = ("success", f"Removed {name}.")
        else:
            if not point_in_area(lat, lon):
                raise ValueError("That spot is outside the Sylhet demo area (dashed box).")
            with st.spinner("Placing the point on the nearest road..."):
                lat, lon = snap_to_road(lat, lon)
            if action == PICK_ADD:
                draft = add_customer_point(draft, lat, lon)
                st.session_state.pick_msg = ("success", f"Added {draft[-1]['name']}.")
            else:
                draft = move_warehouse_point(draft, lat, lon)
                st.session_state.pick_msg = ("success", "Moved the warehouse.")
    except ValueError as err:
        st.session_state.pick_msg = ("warning", str(err))
        return
    except RoutingError as err:
        st.session_state.pick_msg = ("error", f"Could not place the point on a road. {err}")
        return
    st.session_state.draft_points = draft


def custom_points_editor(sample):
    """Choose your own warehouse and customers by clicking on the map."""
    if not st.toggle("✏️ Use your own points (pick them on the map)", key="show_editor"):
        st.session_state.pop("draft_points", None)
        return
    if st.session_state.get("draft_points") is None:
        st.session_state.draft_points = [dict(p) for p in (st.session_state.custom_locations or sample)]
        st.session_state.seen_clicks = set()
        st.session_state.pick_fresh = True   # ignore any click left over from earlier
        st.session_state.pick_msg = None

    with st.container(border=True):
        st.markdown(
            f"**Choose an action, then click on the map.** Each new point is moved onto the nearest "
            f"road. Use {MIN_CUSTOMERS}–{MAX_CUSTOMERS} customers inside the dashed box. "
            "When you are happy, press **Use these points** (needs internet)."
        )
        action = st.radio("Click on the map to:", [PICK_ADD, PICK_REMOVE, PICK_WAREHOUSE],
                          horizontal=True, key="pick_action")
        draft = st.session_state.draft_points
        out = st_folium(build_pick_map(draft, SYLHET_AREA), height=480, use_container_width=True,
                        returned_objects=["last_clicked", "last_object_clicked"], key="pick_map")

        # Handle each NEW click exactly once (st_folium keeps returning the last click)
        seen = st.session_state.seen_clicks
        candidates = []
        if out:
            if action == PICK_REMOVE and out.get("last_object_clicked"):
                candidates.append(out["last_object_clicked"])
            if out.get("last_clicked"):
                candidates.append(out["last_clicked"])
        new_click = next((c for c in candidates if (c["lat"], c["lng"]) not in seen), None)
        if st.session_state.pick_fresh:
            new_click, st.session_state.pick_fresh = None, False
        for c in candidates:
            seen.add((c["lat"], c["lng"]))
        if new_click:
            handle_map_click(new_click, action)
            st.rerun()

        if st.session_state.pick_msg:
            kind, text = st.session_state.pick_msg
            getattr(st, kind)(text)

        n_cust = len(draft) - 1
        st.caption(f"Picked: 1 warehouse + {n_cust} customers.")
        with st.expander("Show picked coordinates (read-only)"):
            st.dataframe([{"Name": p["name"], "Latitude": round(p["lat"], 6),
                           "Longitude": round(p["lon"], 6)} for p in draft],
                         hide_index=True, width="stretch")

        c1, c2, _ = st.columns([1, 1, 2])
        if c1.button("✅ Use these points", type="primary"):
            try:
                locs = validate_custom_locations(
                    [{"name": p["name"], "lat": p["lat"], "lon": p["lon"]} for p in draft])
            except ValueError as err:
                st.error(f"⚠️ {err}")
                return
            st.session_state.custom_locations = locs
            st.session_state.distance_mode = "road"
            reset_results()
            st.toast(f"Using your {len(locs) - 1} customers. Road distances will be rebuilt.")
            st.rerun()
        if c2.button("↺ Start again from sample"):
            st.session_state.draft_points = [dict(p) for p in sample]
            st.session_state.pick_msg = None
            st.rerun()


def section_dataset():
    step_title(1, "Delivery Dataset")
    if not st.session_state.dataset_loaded:
        with st.container(border=True):
            st.write("Start by loading the sample dataset: **1 warehouse and 10 customers** "
                     "(synthetic sample data, not real people or addresses).")
            if st.button("📂 Load sample dataset", type="primary"):
                st.session_state.dataset_loaded = True
                st.rerun()
        return None

    try:
        sample = cached_locations(DATA_PATH)
    except (OSError, ValueError) as err:
        st.error(f"Could not read the dataset file `data/locations.csv`: {err}")
        return None

    custom = st.session_state.custom_locations
    locations = custom or sample
    n_customers = sum(1 for loc in locations if loc["type"] == "customer")
    road_mode = st.session_state.distance_mode == "road"
    with st.container(border=True):
        if custom:
            st.info("✏️ **Using your own points.** Press *Restore sample dataset* to go back.")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("🏭 Warehouses", 1)
        c2.metric("📦 Customers", n_customers)
        c3.metric("📍 Demo area", "Sylhet City")
        c4.metric("📏 Distance", "Road (OSRM)" if road_mode else "Straight line")

        left, right = st.columns([3, 2])
        with left:
            st.dataframe(
                [{"ID": i, "Name": loc["name"], "Type": loc["type"].capitalize(),
                  "Latitude": round(loc["lat"], 6), "Longitude": round(loc["lon"], 6)}
                 for i, loc in enumerate(locations)],
                hide_index=True, width="stretch", height=250,
            )
        with right:
            source = ("your own points, snapped to the nearest road with OSRM" if custom else
                      "synthetic sample data (random seed 42), points snapped to the nearest road with OSRM")
            st.markdown(
                f"- **Source:** {source}\n"
                f"- **File:** {'not saved (in this session only)' if custom else '`data/locations.csv`'}\n"
                f"- **Area:** {DEMO_AREA}\n"
                f"- **Coordinates:** latitude / longitude (WGS84, decimal degrees)\n"
                f"- **Distance method:** "
                + ("driving distance along roads in km, from OSRM (OpenStreetMap data)"
                   if road_mode else "**straight-line km (backup mode, not roads)**")
            )
            b1, b2 = st.columns(2)
            b1.download_button("⬇️ Download CSV", locations_csv(locations),
                               "custom_locations.csv" if custom else "locations.csv", "text/csv")
            if b2.button("↺ Restore sample dataset"):
                restore_sample()
                st.toast("Sample dataset restored.")
                st.rerun()
        custom_points_editor(sample)
    return locations


def build_problem(locations):
    """Build the ONE distance matrix that all three algorithms share."""
    points = tuple((loc["lat"], loc["lon"]) for loc in locations)
    if st.session_state.distance_mode == "road":
        try:
            with st.spinner("Getting road distances between all stops from OSRM..."):
                matrix = cached_road_matrix(points)
            st.session_state.routing_error = None
            return build_problem_from_matrix(locations, matrix, "road")
        except RoutingError as err:
            st.session_state.routing_error = str(err)
            st.error(f"🚧 **Road distances are not available.** {err}")
            st.write("You can try again, or continue in a clearly labelled straight-line mode "
                     "(the map will then show dashed straight lines, NOT roads).")
            c1, c2, _ = st.columns([1, 2, 3])
            if c1.button("🔄 Try again"):
                cached_road_matrix.clear()
                st.rerun()
            if c2.button("Use straight-line distances instead"):
                st.session_state.distance_mode = "straight"
                reset_results()
                st.rerun()
            return None
    return build_problem_from_matrix(locations, build_straight_line_matrix(locations), "straight")


# ── Section 2: algorithms ──────────────────────────────────────────────────
def run_algorithms(names, problem, params):
    for name in names:
        with st.spinner(f"Running {name}..."):
            result = run_single_algorithm(name, problem, params.get(name), seed=SEED)
        result["route"] = rotate_route_to_warehouse(result["best_route"], warehouse_index=0)
        result["valid"] = verify_route(result["route"], problem["num_cities"], warehouse_index=0)
        st.session_state.results[name] = result
    st.session_state.shown = names[0] if len(names) == 1 else min(
        st.session_state.results, key=lambda n: st.session_state.results[n]["best_distance"])


def section_algorithms(problem):
    step_title(2, "Choose Optimization")
    params = render_algorithm_settings()
    if st.session_state.last_params is not None and params != st.session_state.last_params \
            and st.session_state.results:
        reset_results()
        st.info("Settings changed — previous results were cleared. Run the algorithms again.")
    st.session_state.last_params = params

    cols = st.columns(3)
    for col, name in zip(cols, ALGORITHMS):
        with col, st.container(border=True):
            st.markdown(f"#### {ALGO_ICONS[name]} {name}")
            st.caption(ALGO_CARD_TEXT[name])
            done = name in st.session_state.results
            if st.button(f"Run {name}", key=f"run_{name}", width="stretch",
                         type="secondary"):
                run_algorithms([name], problem, params)
                st.rerun()
            if done:
                st.markdown(f"✅ **{st.session_state.results[name]['best_distance']:.2f} km**")

    if st.button("🚀 Run All Algorithms", type="primary", width="stretch"):
        run_algorithms(list(ALGORITHMS), problem, params)
        st.success("All three algorithms finished on the same distance matrix.")
        st.rerun()


# ── Section 3: map + sequence ──────────────────────────────────────────────
def section_route(locations, problem):
    step_title(3, "Optimized Route")
    results = st.session_state.results
    road_mode = problem["distance_method"] == "road"

    if not road_mode:
        st.warning("⚠️ **Straight-line backup mode:** dashed lines connect stops directly. "
                   "They are NOT roads, and distances are straight-line km.")

    if not results:
        st.info("The map shows the warehouse and customers. Run an algorithm above to see the "
                "optimized delivery route.")
        st_folium(build_road_route_map(locations), height=560, use_container_width=True,
                  returned_objects=[], key="map_empty")
        return

    names = [n for n in ALGORITHMS if n in results]
    if st.session_state.shown not in names:
        st.session_state.shown = names[0]
    shown = st.radio("Show the route found by:", names, horizontal=True,
                     index=names.index(st.session_state.shown),
                     format_func=lambda n: f"{ALGO_ICONS[n]} {n}")
    st.session_state.shown = shown
    result = results[shown]
    route = result["route"]
    closed = route + [route[0]]
    color = ALGO_COLORS[shown]

    geometry, road_km = None, None
    if road_mode:
        try:
            with st.spinner("Getting the street-by-street route from OSRM..."):
                road = cached_road_route(tuple(problem["cities"][i] for i in closed))
            geometry, road_km = road["geometry"], road["distance_km"]
        except RoutingError as err:
            st.error(f"🚧 **Could not draw the road route on the map.** {err} "
                     "The stop order and distance below are still correct; no straight lines "
                     "are drawn in place of roads.")

    # Map view option: one route (default), every algorithm's route, or every possible road leg
    view_options = [VIEW_SELECTED]
    if road_mode and len(names) > 1:
        view_options.append(VIEW_ALL_ALGOS)
    if road_mode:
        view_options.append(VIEW_ALL_LEGS)
    view = st.radio("Map view", view_options, horizontal=True, key="map_view",
                    help="Highlight more routes on the same map area.")         if len(view_options) > 1 else VIEW_SELECTED

    other_routes, connections = None, None
    if view == VIEW_ALL_ALGOS and geometry:
        other_routes = {}
        for name in names:
            r = results[name]["route"]
            try:
                road = cached_road_route(tuple(problem["cities"][i] for i in r + [r[0]]))
                other_routes[name] = (road["geometry"], results[name]["best_distance"])
            except RoutingError as err:
                st.error(f"🚧 Could not get the road route for {name}: {err}")
        st.caption("All algorithms' routes: the selected one is solid with numbered stops; "
                   "the others are dashed in their own colours.")
    elif view == VIEW_ALL_LEGS:
        try:
            with st.spinner("Getting the road path between every pair of stops "
                            "(first time only, then saved)..."):
                pairs = cached_all_pairs(tuple(problem["cities"]))
            connections = [p["geometry"] for p in pairs.values()]
            st.caption(f"Grey lines = the road path between every pair of stops "
                       f"({len(connections)} possible legs). These are all the legs the algorithms "
                       f"can choose from; the coloured route is the order chosen by {shown}.")
        except RoutingError as err:
            st.error(f"🚧 **Could not get all possible road connections.** {err}")

    map_col, info_col = st.columns([7, 3])
    with map_col:
        fmap = build_road_route_map(locations, route=route, geometry=geometry,
                                    algorithm_name=shown, total_km=result["best_distance"],
                                    straight_line=not road_mode, other_routes=other_routes,
                                    connections=connections)
        st_folium(fmap, height=600, use_container_width=True, returned_objects=[],
                  key=f"map_{shown}_{problem['distance_method']}_{view}")

    with info_col, st.container(border=True):
        st.markdown(f"<h4 style='color:{color};margin:0'>{ALGO_ICONS[shown]} {shown}</h4>",
                    unsafe_allow_html=True)
        unit = "km by road" if road_mode else "km straight-line"
        st.metric("Total route distance", f"{result['best_distance']:.2f} km", help=unit)
        st.metric("Algorithm execution time", f"{result['elapsed_time']:.4f} s",
                  help="Computer time to find the route — NOT the driver's travel time.")
        if result["valid"]:
            st.success("Valid route: every customer visited once, starts and ends at the warehouse.")
        else:
            st.error("Route check failed.")

        st.markdown("**Delivery sequence**")
        names_list = problem["names"]
        dm = problem["dist_matrix"]
        html = ['<div>']
        for pos, idx in enumerate(closed):
            leg = f'<span class="seq-leg">+{dm[closed[pos-1]][idx]:.2f} km</span>' if pos else ""
            if idx == 0:
                label = "Start" if pos == 0 else "Return"
                html.append(f'<div class="seq-item"><span class="seq-badge seq-wh">W</span>'
                            f'{label}: Warehouse{leg}</div>')
            else:
                html.append(f'<div class="seq-item"><span class="seq-badge" style="background:{color}">'
                            f'{pos}</span>{names_list[idx]}{leg}</div>')
        html.append("</div>")
        st.markdown("".join(html), unsafe_allow_html=True)

    if road_km is not None:
        st.caption(
            f"Optimised distance (sum of the OSRM road-distance matrix): **{result['best_distance']:.2f} km**. "
            f"Length of the drawn road route from OSRM: **{road_km:.2f} km**. "
            "These are the same road network, so they agree closely."
        )


# ── Section 4: comparison ──────────────────────────────────────────────────
def section_compare(problem):
    step_title(4, "Compare Results")
    results = st.session_state.results
    if not results:
        st.info("Run the algorithms to compare them. **Run All Algorithms** gives the full comparison.")
        return
    road_mode = problem["distance_method"] == "road"
    names = [n for n in ALGORITHMS if n in results]
    shortest = min(names, key=lambda n: results[n]["best_distance"])
    fastest = min(names, key=lambda n: results[n]["elapsed_time"])

    rows = []
    for n in names:
        r = results[n]
        badge = " ".join(b for b, ok in (("🏆 Shortest", n == shortest), ("⚡ Fastest", n == fastest)) if ok)
        rows.append({
            "Algorithm": f"{ALGO_ICONS[n]} {n}",
            "Total distance (km)": round(r["best_distance"], 2),
            "Execution time (s)": round(r["elapsed_time"], 4),
            "Delivery locations": f"1 warehouse + {problem['num_cities'] - 1} customers",
            "Valid route": "✅" if r["valid"] else "❌",
            "Result": badge if len(names) > 1 else "—",
        })
    st.dataframe(rows, hide_index=True, width="stretch")
    st.caption(("Distance = road km from OSRM. " if road_mode else "Distance = straight-line km. ")
               + "Execution time = how long the computer took to search, not delivery time. "
               "These are heuristic searches: they find good routes but do not guarantee the best possible one.")

    if len(names) > 1:
        summary = [{"algorithm": n, "best_distance": results[n]["best_distance"],
                    "elapsed_time": results[n]["elapsed_time"]} for n in names]
        fig = plot_comparison_bar(summary)
        st.pyplot(fig)
        plt.close(fig)
    else:
        st.caption("Run the other algorithms (or Run All) to see a comparison chart.")


def how_it_works():
    with st.expander("❓ How Does It Work?"):
        st.markdown(
            """
**The problem (TSP).** The *Travelling Salesman Problem* asks: in what order should one
driver visit every customer exactly once and come back to the start, so that the total
distance is as short as possible?

**Where the locations come from.** `data/locations.csv` holds 1 warehouse and 10 customers.
You can also pick your own points on a map under *Use your own points*.
They are synthetic: random points (seed 42) in a fixed area of Sylhet City, moved onto the nearest
road. They are not real customers or addresses.

**The distance matrix.** Before searching, the app asks OSRM (a free routing engine built on
OpenStreetMap) for the *driving* distance from every stop to every other stop. This table
(11 × 11 for the sample) is the distance matrix. All three algorithms use exactly this table.

**How optimization works.** A route is just an order of stops. An algorithm tries many orders,
adds up the matrix distances of each, and keeps the shortest one it finds.

- ⛰️ **Hill Climbing** swaps two stops; it keeps the change only if the route gets shorter.
  Fast, but it can get stuck in a "local optimum".
- 🔥 **Simulated Annealing** also swaps stops, but sometimes accepts a longer route on purpose
  (more often at a high "temperature" at the start) to escape getting stuck.
- 🧬 **Genetic Algorithm** keeps a population of routes, picks good ones (selection), mixes
  them (crossover) and makes small random changes (mutation), over many generations.

**Total distance** is the driving distance in km of the whole loop: warehouse → all
customers → warehouse.

**Execution time** is how long the computer took to search. It is *not* the driver's travel time.

**Why results differ.** Each algorithm explores different routes with different randomness,
so they can stop at different answers. None of them guarantees the perfect route.

**The map** asks OSRM for the street-by-street path of the chosen order, so the coloured line
follows real roads.
"""
        )


def main():
    st.set_page_config(page_title="Delivery Route Optimizer", page_icon="🚚", layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    init_state()

    st.title("🚚 Delivery Route Optimizer")
    st.caption("Plan the shortest delivery loop for one driver — from the warehouse, through every "
               "customer, and back — using three AI search algorithms on real road distances.")
    how_it_works()

    locations = section_dataset()
    if locations is None:
        return
    problem = build_problem(locations)
    if problem is None:
        return
    section_algorithms(problem)
    section_route(locations, problem)
    section_compare(problem)


if __name__ == "__main__":
    main()
