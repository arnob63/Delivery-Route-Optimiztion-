# Delivery Route Optimizer

A university Artificial Intelligence project that solves the **Traveling Salesman Problem (TSP)** using three optimization algorithms:

1. **Hill Climbing** (`core/hill_climbing.py`)
2. **Simulated Annealing** (`core/simulated_annealing.py`)
3. **Genetic Algorithm** (`core/genetic_algorithm.py`)

---

## What the app does

1 warehouse + 10 synthetic customers (`data/locations.csv`, fixed demo area in central Sylhet City, seed 42).
Road distances come from the free OSRM routing service (OpenStreetMap data, no API key).
All three algorithms optimise on the same road-distance matrix, and the map draws the
chosen order along real streets. OSRM answers are cached in `data/osrm_cache.json`, so the
demo also works if the service is down. If OSRM fails with no cache, the app shows an error
and offers a clearly labelled straight-line mode (never disguised as roads).

`python generate_dataset.py` rebuilds the dataset (needs internet). The old 10 km grid data
is kept in `data/grid_locations.csv` for the tests and experiments.

---

## Setup

1. Install Python 3.11 or 3.12 from https://www.python.org/downloads/
2. Open a terminal in this folder and install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

---

## Run the Streamlit Web App

```bash
streamlit run app.py
```

---

## Troubleshooting: "certificate check failed" on a Mac

The app gets road distances from the free OSRM server over HTTPS. Python from
python.org on macOS often has no root certificates, so HTTPS fails even when the
internet works. The app already uses the `certifi` certificate list (installed
with Streamlit). If the error still appears:

1. Open **Applications > Python 3.x** and double-click **Install Certificates.command**, or run `pip install --upgrade certifi`.
2. Restart the app (`python -m streamlit run app.py`).

Certificate checking is never switched off.

## Run Benchmark Experiments

```bash
python run_experiments.py
```

---

## Run All Unit & Integration Tests

```bash
python -m pytest tests/ -v
```

---

## Project Structure

```
Delivery Route Optimizer/
├── app.py                     ← Main Streamlit entry point
├── run_experiments.py         ← Reproducible benchmark script
├── requirements.txt           ← Python dependencies
├── README.md                  ← Project documentation
├── core/
│   ├── tsp.py                 ← City generation, initial route, swap move
│   ├── hill_climbing.py       ← Hill Climbing algorithm
│   ├── simulated_annealing.py ← Simulated Annealing algorithm
│   ├── genetic_algorithm.py   ← Genetic Algorithm (OX1, tournament, elitism)
│   └── optimizer.py           ← Unified runner & comparison module
├── ui/
│   ├── sidebar.py             ← Streamlit sidebar controls
│   ├── map_view.py            ← Folium interactive route map
│   └── charts.py              ← Matplotlib 2D route, convergence & bar charts
├── utils/
│   └── metrics.py             ← Euclidean distance, distance matrix, history
├── data/
│   └── sample_cities.json     ← Saved 15-city sample dataset (seed=42)
└── tests/
    ├── test_tsp.py
    ├── test_hill_climbing.py
    ├── test_simulated_annealing.py
    ├── test_genetic_algorithm.py
    ├── test_optimizer.py
    └── test_ui_and_experiments.py
```
