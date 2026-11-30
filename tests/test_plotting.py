"""Tests for fuelscape.utils.plotting.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import os

import geopandas as gpd
import numpy as np
from shapely.geometry import box

from fuelscape.utils.grid import grid_from_bounds
from fuelscape.utils.plotting import plot_layer


def make_inputs():
    """Return a 10 by 10 cell grid (200 m square), a layer, one fire and two buildings."""
    grid = grid_from_bounds((500000, 5000000, 500200, 5000200))
    array = np.arange(grid.n_rows * grid.n_cols, dtype=float).reshape(grid.n_rows, grid.n_cols)
    fires = gpd.GeoDataFrame(geometry=[box(500040, 5000040, 500160, 5000160)], crs=grid.crs)
    buildings = gpd.GeoDataFrame(
        {"damage": ["destroyed", "undamaged"]},
        geometry=[box(500060, 5000060, 500080, 5000080), box(500100, 5000100, 500120, 5000120)],
        crs=grid.crs,
    )
    return grid, array, fires, buildings


def test_plot_layer_without_buildings(tmp_path):
    grid, array, fires, buildings = make_inputs()
    path = os.path.join(str(tmp_path), "maps", "plain.png")
    plot_layer(array, grid, "Test layer", "viridis", fires, path)
    assert os.path.getsize(path) > 0


def test_plot_layer_with_buildings(tmp_path):
    grid, array, fires, buildings = make_inputs()
    path = os.path.join(str(tmp_path), "maps", "buildings.png")
    plot_layer(array, grid, "Test layer", "viridis", fires, path, buildings)
    assert os.path.getsize(path) > 0
