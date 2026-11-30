"""Run the full Spokane event: three fires, from public data. Run: python run_spokane.py

Reads the lidar for each fire tile by tile, mosaics the lidar layers, computes
burn severity from the two Sentinel-2 scenes, then builds the tables, runs the
cross-fire tests and draws the figures, into output/spokane_2026/. It
downloads about 11 GB into cache/ and takes about four hours. Each 500 m tile
is saved as it finishes, so a run that is stopped continues where it left off.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import os

from fuelscape import (
    read_event, read_fires, run_analysis, run_lidar, run_optical, write_lidar_layers,
)

EVENT_FILE = os.path.join("fuelscape", "data", "spokane_2026.json")
OUTPUT_DIR = os.path.join("output", "spokane_2026")
CACHE_DIR = "cache"


def run_spokane():
    """Run the lidar, optical and analysis steps for every fire of the Spokane event."""
    event = read_event(EVENT_FILE)

    # The lidar tiles of each fire in turn, then one mosaic of all of them
    fires = read_fires(event["perimeters"])
    for fire_name in fires["fire"]:
        run_lidar(event, fire_name, OUTPUT_DIR, CACHE_DIR)
    write_lidar_layers(event, OUTPUT_DIR)

    # Burn severity, then the tables, tests and figures
    run_optical(event, OUTPUT_DIR, CACHE_DIR)
    run_analysis(event, OUTPUT_DIR)


if __name__ == "__main__":
    run_spokane()
