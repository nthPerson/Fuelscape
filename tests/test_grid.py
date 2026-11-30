"""Tests for fuelscape.utils.grid.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import numpy as np

from fuelscape.utils.grid import (
    cell_id, cell_index, grid_bounds, grid_from_bounds, grid_transform, tiles,
)


def test_grid_snaps_outward():
    grid = grid_from_bounds((1010.0, 2005.0, 1090.0, 2075.0))
    assert grid_bounds(grid) == (1000.0, 2000.0, 1100.0, 2080.0)
    assert grid.n_cols == 5
    assert grid.n_rows == 4
    assert grid.crs == "EPSG:32611"

    # c and f in the transform are the x and y of the upper-left corner
    transform = grid_transform(grid)
    assert transform.c == 1000.0
    assert transform.f == 2080.0


def test_known_point_lands_in_expected_cell():
    grid = grid_from_bounds((1000.0, 2000.0, 1100.0, 2080.0))
    x = np.array([1000.0, 1045.0, 1099.0])
    y = np.array([2079.0, 2030.0, 2001.0])
    row, col = cell_index(grid, x, y)
    assert list(row) == [0, 2, 3]
    assert list(col) == [0, 2, 4]
    assert list(cell_id(grid, row, col)) == [0, 12, 19]


def test_point_outside_grid_is_outside_range():
    grid = grid_from_bounds((1000.0, 2000.0, 1100.0, 2080.0))
    row, col = cell_index(grid, np.array([990.0]), np.array([2100.0]))
    assert row[0] < 0
    assert col[0] < 0


def test_point_on_a_cell_line_belongs_to_the_east_and_south_cell():
    grid = grid_from_bounds((1000.0, 2000.0, 1100.0, 2080.0))

    # x = 1020 is the line between columns 0 and 1; y = 2060 is the line between rows 0 and 1
    row, col = cell_index(grid, np.array([1020.0]), np.array([2060.0]))
    assert row[0] == 1
    assert col[0] == 1

    # A point on the grid's own east edge is outside the grid
    row, col = cell_index(grid, np.array([1100.0]), np.array([2050.0]))
    assert col[0] == grid.n_cols


def test_tiles_cover_grid_without_gaps_or_overlaps():
    # A 1200 m by 800 m grid cut into 500 m tiles; the south and east tiles are smaller
    grid = grid_from_bounds((0.0, 0.0, 1200.0, 800.0))
    expected = [
        (0, (0.0, 300.0, 500.0, 800.0)),
        (1, (500.0, 300.0, 1000.0, 800.0)),
        (2, (1000.0, 300.0, 1200.0, 800.0)),
        (3, (0.0, 0.0, 500.0, 300.0)),
        (4, (500.0, 0.0, 1000.0, 300.0)),
        (5, (1000.0, 0.0, 1200.0, 300.0)),
    ]
    assert tiles(grid) == expected
