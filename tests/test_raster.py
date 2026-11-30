"""Tests for fuelscape.utils.raster.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import os

import numpy as np
import shapely.geometry

from fuelscape.utils.grid import grid_bounds, grid_from_bounds
from fuelscape.utils.raster import rasterize, read_layer, write_layer


def test_write_then_read_gives_same_layer(tmp_path):
    grid = grid_from_bounds((468000.0, 5280000.0, 468060.0, 5280040.0))
    array = np.arange(6, dtype="float32").reshape(2, 3)
    array[0, 1] = np.nan
    path = os.path.join(str(tmp_path), "new_folder", "layer.tif")

    write_layer(path, array, grid, "canopy_height", "m", "2026-07-01")
    new_array, new_grid, tags = read_layer(path)

    assert np.array_equal(new_array, array, equal_nan=True)
    assert new_array.dtype == np.float32
    assert grid_bounds(new_grid) == grid_bounds(grid)
    assert new_grid.cell == grid.cell
    assert new_grid.n_cols == grid.n_cols
    assert new_grid.n_rows == grid.n_rows
    assert new_grid.crs == "EPSG:32611"
    assert tags == {"name": "canopy_height", "units": "m", "date": "2026-07-01"}


def test_rasterize_marks_touched_cells():
    # A 3 by 2 grid of 20 m cells with the north-west corner at (0, 40)
    grid = grid_from_bounds((0.0, 0.0, 60.0, 40.0))

    # A thin sliver across the line between the first two cells of the top row.
    # It covers neither cell's center, so only "all touched" marks them.
    sliver = shapely.geometry.box(19.0, 21.0, 21.0, 39.0)
    mask = rasterize([sliver], grid)

    expected = np.array([[True, True, False], [False, False, False]])
    assert mask.dtype == bool
    assert np.array_equal(mask, expected)
