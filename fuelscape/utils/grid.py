"""The shared grid: cell size, cell lookup, cell ids, and tiles.

Every layer in the package sits on one Grid. Row 0 is the north edge.
All coordinates are UTM zone 11N (EPSG:32611), in meters.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import math

import numpy as np
import rasterio.transform

CELL_SIZE = 20.0
TILE_SIZE = 500.0
GRID_CRS = "EPSG:32611"


class Grid:
    """A north-up grid of square cells: upper-left corner, cell size, shape, crs."""

    def __init__(self, x_min, y_max, cell, n_cols, n_rows, crs):
        self.x_min = x_min
        self.y_max = y_max
        self.cell = cell
        self.n_cols = n_cols
        self.n_rows = n_rows
        self.crs = crs


def grid_from_bounds(bounds, cell=CELL_SIZE):
    """Return a Grid that covers the bounds, with its edges on whole cells.

    Takes bounds (x_min, y_min, x_max, y_max) and a cell size, both in meters.
    The edges snap outward to multiples of the cell size.
    """
    x_min, y_min, x_max, y_max = bounds

    # Snap each edge outward to a multiple of the cell size
    left = math.floor(x_min / cell) * cell
    bottom = math.floor(y_min / cell) * cell
    right = math.ceil(x_max / cell) * cell
    top = math.ceil(y_max / cell) * cell

    n_cols = round((right - left) / cell)
    n_rows = round((top - bottom) / cell)
    return Grid(left, top, cell, n_cols, n_rows, GRID_CRS)


def grid_bounds(grid):
    """Return a Grid's bounds (x_min, y_min, x_max, y_max) in meters."""
    x_max = grid.x_min + grid.n_cols * grid.cell
    y_min = grid.y_max - grid.n_rows * grid.cell
    return (grid.x_min, y_min, x_max, grid.y_max)


def grid_transform(grid):
    """Return a Grid's affine transform (row 0 is the north edge)."""
    return rasterio.transform.from_origin(grid.x_min, grid.y_max, grid.cell, grid.cell)


def cell_index(grid, x, y):
    """Return integer arrays (row, col) of the cells that hold the points x, y.

    Takes a Grid and arrays of x and y (meters). A point on a line between two
    cells belongs to the cell to its east or south. Points outside the grid
    give rows or columns outside the grid's range (0 to n_rows - 1 and 0 to
    n_cols - 1).
    """
    # Whole cells east of the left edge and south of the top edge
    col = np.floor((x - grid.x_min) / grid.cell).astype(int)
    row = np.floor((grid.y_max - y) / grid.cell).astype(int)
    return row, col


def cell_id(grid, row, col):
    """Return one integer id per cell, counted row by row from the north-west.

    Takes a Grid and a row and column (integers or arrays), which must be
    inside the grid.
    """
    return row * grid.n_cols + col


def tiles(grid):
    """Return the grid's tiles, TILE_SIZE (500 m) on a side, as a list of (tile_id, bounds).

    Takes a Grid. Tiles are counted from 0 row by row from the north-west, and
    bounds are (x_min, y_min, x_max, y_max) in meters. Tiles on the south and
    east edges may be smaller.
    """
    x_min, y_min, x_max, y_max = grid_bounds(grid)

    tile_list = []
    tile_id = 0
    top = y_max
    while top > y_min:
        bottom = max(top - TILE_SIZE, y_min)
        left = x_min
        while left < x_max:
            right = min(left + TILE_SIZE, x_max)
            tile_list.append((tile_id, (left, bottom, right, top)))
            tile_id = tile_id + 1
            left = right
        top = bottom
    return tile_list
