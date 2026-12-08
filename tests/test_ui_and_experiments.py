"""
tests/test_ui_and_experiments.py
--------------------------------
Unit tests for ui/map_view.py and ui/charts.py

HOW TO RUN:
    cd "C:/Delivery Route Optimizer"
    python -m pytest tests/test_ui_and_experiments.py -v
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import folium
import matplotlib
matplotlib.use("Agg")   # non-interactive backend for testing without a window
import matplotlib.pyplot as plt
from matplotlib.figure import Figure

from core.tsp import create_tsp_problem
from core.optimizer import compare_all_algorithms, get_comparison_summary
from ui.map_view import grid_to_latlon, build_route_map, SYLHET_AREAS
from ui.charts import plot_synthetic_route, plot_route_2d, plot_convergence, plot_comparison_bar


class TestMapView:

    def test_grid_to_latlon_preserves_count_and_centers_on_sylhet(self):
        cities = [(0, 0), (50, 50), (100, 100)]
        coords = grid_to_latlon(cities)
        assert len(coords) == 3
        for lat, lon in coords:
            assert isinstance(lat, float)
            assert isinstance(lon, float)
        # Center point (50, 50) must map to Sylhet center (24.8949, 91.8687)
        assert coords[1][0] == 24.8949
        assert coords[1][1] == 91.8687
        assert len(SYLHET_AREAS) == 30

    def test_build_route_map_returns_folium_map(self):
        problem = create_tsp_problem(6, seed=42)
        route = [0, 1, 2, 3, 4, 5]
        route_map = build_route_map(problem["cities"], route, algorithm_name="Hill Climbing")
        assert isinstance(route_map, folium.Map)


class TestCharts:

    def test_plot_synthetic_route_returns_figure(self):
        cities = [(5.0, 5.0), (2.0, 3.0), (8.0, 7.0), (6.0, 1.0)]
        names = ["Warehouse", "C1", "C2", "C3"]
        fig = plot_synthetic_route(cities, names, [0, 1, 2, 3], algorithm_name="Genetic Algorithm")
        assert isinstance(fig, Figure)
        plt.close(fig)

    def test_plot_synthetic_route_25_customers_same_size(self):
        from core.tsp import load_csv_problem
        csv_path = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "data", "grid_locations.csv")
        )
        problem = load_csv_problem(csv_path, num_customers=25)
        route = list(range(problem["num_cities"]))
        fig_hc = plot_synthetic_route(problem["cities"], problem["names"], route, "Hill Climbing")
        fig_sa = plot_synthetic_route(problem["cities"], problem["names"], route, "Simulated Annealing")
        assert list(fig_hc.get_size_inches()) == list(fig_sa.get_size_inches())
        plt.close(fig_hc)
        plt.close(fig_sa)

    def test_plot_route_2d_returns_figure(self):
        problem = create_tsp_problem(6, seed=42)
        fig = plot_route_2d(problem["cities"], [0, 1, 2, 3, 4, 5], title="Test Route")
        assert isinstance(fig, Figure)
        plt.close(fig)

    def test_plot_convergence_returns_figure(self):
        fig = plot_convergence({
            "Hill Climbing": [100.0, 90.0, 85.0],
            "Simulated Annealing": [105.0, 88.0, 80.0],
        })
        assert isinstance(fig, Figure)
        plt.close(fig)

    def test_plot_comparison_bar_returns_figure(self):
        problem = create_tsp_problem(8, seed=42)
        results = compare_all_algorithms(
            problem,
            params_by_algo={
                "Hill Climbing": {"max_iterations": 200},
                "Simulated Annealing": {"initial_temperature": 200.0, "cooling_rate": 0.98},
                "Genetic Algorithm": {"population_size": 15, "generations": 20},
            },
            seed=42,
        )
        summary = get_comparison_summary(results)
        fig = plot_comparison_bar(summary)
        assert isinstance(fig, Figure)
        plt.close(fig)


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])


class TestKmRouteMap:

    def test_km_grid_to_latlon_center_and_scale(self):
        from ui.map_view import km_grid_to_latlon, KM_GRID_ORIGIN
        from utils.metrics import haversine_distance_km
        coords = km_grid_to_latlon([(5.0, 5.0), (8.0, 9.0)])
        assert coords[0] == KM_GRID_ORIGIN
        # 3-4-5 triangle: map distance should match the 5 km grid distance
        assert abs(haversine_distance_km(coords[0], coords[1]) - 5.0) < 0.05

    def test_build_km_route_map_uses_actual_route(self):
        from core.tsp import load_csv_problem, rotate_route_to_warehouse
        from core.optimizer import run_single_algorithm
        from ui.map_view import build_km_route_map
        csv_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "grid_locations.csv"))
        problem = load_csv_problem(csv_path, num_customers=10)
        for name in ["Hill Climbing", "Simulated Annealing", "Genetic Algorithm"]:
            result = run_single_algorithm(name, problem, seed=42)
            route = rotate_route_to_warehouse(result["best_route"])
            m = build_km_route_map(problem["cities"], problem["names"], route, name,
                                   total_distance=result["best_distance"],
                                   dist_matrix=problem["dist_matrix"])
            assert isinstance(m, folium.Map)
            html = m.get_root().render()
            assert f"{result['best_distance']:.2f} km" in html
            assert "Stop 10:" in html and "Warehouse (start and end)" in html
