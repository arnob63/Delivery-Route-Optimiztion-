# Delivery Route Optimizer

A university AI project that solves the Traveling Salesman Problem (TSP)
using three optimization algorithms:
- Hill Climbing
- Simulated Annealing
- Genetic Algorithm

## Setup

1. Install Python 3.11 or 3.12 from https://www.python.org/downloads/
2. Open a terminal in this folder and run:
   ```
   pip install -r requirements.txt
   ```

## Run the App

```
streamlit run app.py
```

## Run Tests

```
python -m pytest tests/ -v
```

## Project Structure

```
core/       ← Algorithm logic (tsp.py, hill_climbing.py, ...)
ui/         ← Streamlit interface components
utils/      ← Shared helpers (metrics.py)
tests/      ← Unit tests
data/       ← Sample city sets
app.py      ← Main entry point
```
