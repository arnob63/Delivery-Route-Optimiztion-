# Delivery Route Optimizer

A university Artificial Intelligence project that solves the **Traveling Salesman Problem (TSP)** using three optimization algorithms:

1. **Hill Climbing** (`core/hill_climbing.py`)
2. **Simulated Annealing** (`core/simulated_annealing.py`)
3. **Genetic Algorithm** (`core/genetic_algorithm.py`)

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
