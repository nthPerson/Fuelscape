"""Test for main.py: the worked example runs offline and agrees with the pipeline.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import os

import numpy as np
import pandas as pd

import main
from fuelscape.lidar.ept import read_laz
from fuelscape.lidar.metrics import METRIC_NAMES
from fuelscape.utils.grid import grid_bounds
from fuelscape.utils.raster import read_layer
from fuelscape.workflow import process_tile

LAYERS = METRIC_NAMES + ["elevation", "slope", "aspect", "dnbr", "severity", "water"]


def test_run_example(tmp_path):
    out_dir = str(tmp_path)
    main.run_example(out_dir)

    # Every layer has a GeoTIFF and a map, and there is a map of the buildings
    for name in LAYERS:
        assert os.path.exists(os.path.join(out_dir, "layers", name + ".tif"))
        assert os.path.exists(os.path.join(out_dir, "figures", name + ".png"))
    assert os.path.exists(os.path.join(out_dir, "figures", "canopy_height_buildings.png"))

    # Canopy height covers the 25 x 25 test area and has trees of a plausible height (m)
    canopy_height, grid, tags = read_layer(os.path.join(out_dir, "layers", "canopy_height.tif"))
    assert canopy_height.shape == (25, 25)
    assert not np.all(np.isnan(canopy_height))
    assert 5 < np.nanmax(canopy_height) < 60

    # The test area holds 89 destroyed and 69 undamaged buildings, plus a few others
    buildings = pd.read_csv(os.path.join(out_dir, "tables", "buildings.csv"))
    assert (buildings["damage"] == "destroyed").sum() == 89
    assert (buildings["damage"] == "undamaged").sum() == 69

    # The 625 cells, less those touched by a footprint
    cells = pd.read_csv(os.path.join(out_dir, "tables", "cells.csv"))
    assert list(cells.columns) == ["cell_id", "fire"] + METRIC_NAMES + ["slope", "dnbr", "severity"]
    assert 100 < len(cells) < 625

    # The pipeline's process_tile, run on the test area as one tile, gives the same results
    fires, footprints, in_fire, grid = main.study_area()
    tile_bounds = grid_bounds(grid)
    points = read_laz(main.POINTS_FILE)
    layers, rings = process_tile(points, tile_bounds, footprints, in_fire)

    # Every layer of the tile (the five fuel metrics and elevation) equals the example's
    for name in layers:
        array, grid, tags = read_layer(os.path.join(out_dir, "layers", name + ".tif"))
        assert np.array_equal(array, layers[name], equal_nan=True)

    # One ring row per building in the fire, in the same order as the example's
    # building table, with the same fuel (read back from text, so allclose)
    assert list(rings["building_id"]) == list(buildings["building_id"])
    tile_cover = rings["canopy_cover_10_30"]
    example_cover = buildings["canopy_cover_10_30"]
    assert np.allclose(tile_cover, example_cover, equal_nan=True)
