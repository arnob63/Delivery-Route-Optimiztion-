"""
generate_dataset.py
-------------------
Creates the FIXED synthetic delivery dataset data/locations.csv (run once).

  - Demonstration area: a fixed box in central Vienna, Austria
    (chosen only because OpenStreetMap road data there is very complete).
  - 1 warehouse near the middle of the box + 10 customers at random
    positions made with random seed 42, so the result is reproducible.
  - Every point is moved ("snapped") onto the nearest drivable road with
    OSRM, so a delivery vehicle can actually reach it.
  - Customers are SYNTHETIC: they are not real people or addresses.

HOW TO RUN (only needed to rebuild the file):
    python generate_dataset.py
"""

import csv
import math
import os
import random

from core.road_routing import snap_to_road

OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "data", "locations.csv")
SEED = 42
NUM_CUSTOMERS = 10
# Fixed demo area (south-west, north-east corners)
LAT_MIN, LAT_MAX = 48.180, 48.212
LON_MIN, LON_MAX = 16.330, 16.388
WAREHOUSE_START = (48.1955, 16.3590)
MIN_GAP_KM = 0.45   # keep customers apart so markers do not overlap


def approx_km(a, b):
    dy = (a[0] - b[0]) * 110.574
    dx = (a[1] - b[1]) * 111.320 * math.cos(math.radians(a[0]))
    return math.hypot(dx, dy)


def main():
    rng = random.Random(SEED)
    points = [snap_to_road(*WAREHOUSE_START)]
    while len(points) < NUM_CUSTOMERS + 1:
        candidate = (rng.uniform(LAT_MIN, LAT_MAX), rng.uniform(LON_MIN, LON_MAX))
        snapped = snap_to_road(*candidate)
        if all(approx_km(snapped, p) >= MIN_GAP_KM for p in points):
            points.append(snapped)

    with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["location_id", "name", "type", "latitude", "longitude"])
        for i, (lat, lon) in enumerate(points):
            name = "Warehouse" if i == 0 else f"Customer {i}"
            kind = "warehouse" if i == 0 else "customer"
            writer.writerow([i, name, kind, f"{lat:.6f}", f"{lon:.6f}"])
    print(f"Saved {len(points)} locations to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
