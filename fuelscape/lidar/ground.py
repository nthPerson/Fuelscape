"""Ground surface, height above ground, and the terrain layers.

The ground surface is a 1 m grid of mean ground elevation. Each point's
height is its elevation minus the ground beneath it. Elevation, slope and
aspect for the 20 m grid come from the same ground surface.
All coordinates and elevations are UTM zone 11N, in meters.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import numpy as np
import scipy.ndimage

from fuelscape.utils.grid import cell_id, cell_index

GROUND_CLASS = 2


def ground_surface(points, grid_1m):
    """Return the ground surface: the mean ground elevation in each 1 m cell.

    Takes a point dictionary and a 1 m Grid. Each cell holds the mean
    elevation (meters) of the ground-class points in it. Empty cells take the
    value of the nearest filled cell. Returns a 2-D float32 array.
    """
    is_ground = points["classification"] == GROUND_CLASS
    x = points["x"][is_ground]
    y = points["y"][is_ground]
    z = points["z"][is_ground]

    # Find the cell id of each ground point
    row, col = cell_index(grid_1m, x, y)
    ids = cell_id(grid_1m, row, col)

    # Add up the elevations and count the points in each cell
    n_cells = grid_1m.n_rows * grid_1m.n_cols
    total = np.bincount(ids, weights=z, minlength=n_cells)
    count = np.bincount(ids, minlength=n_cells)

    # Mean elevation where a cell has points, NaN where it has none
    surface = np.full(n_cells, np.nan)
    has_points = count > 0
    surface[has_points] = total[has_points] / count[has_points]
    surface = surface.reshape(grid_1m.n_rows, grid_1m.n_cols)

    # For every cell, find the row and column of the nearest filled cell
    is_empty = np.isnan(surface)
    nearest = scipy.ndimage.distance_transform_edt(
        is_empty, return_distances=False, return_indices=True
    )
    nearest_row = nearest[0]
    nearest_col = nearest[1]

    # Copy each cell's value from its nearest filled cell
    filled = surface[nearest_row, nearest_col]
    return filled.astype(np.float32)


def height_above_ground(points, ground, grid_1m):
    """Return a 1-D array of each point's height above the ground surface (meters).

    Takes a point dictionary, the ground surface, and its 1 m Grid.
    """
    # Look up the ground elevation in the cell beneath each point
    row, col = cell_index(grid_1m, points["x"], points["y"])
    ground_below = ground[row, col]
    return points["z"] - ground_below


def mean_elevation(ground, cells_per_side):
    """Return the mean elevation (meters) of each coarse cell as a 2-D float32 array.

    Takes the 1 m ground surface and the number of 1 m cells per side of a
    coarse cell.
    """
    n_rows = ground.shape[0] // cells_per_side
    n_cols = ground.shape[1] // cells_per_side

    elevation = np.zeros((n_rows, n_cols), dtype=np.float32)

    # Average the 1 m cells inside each coarse cell
    for row in range(n_rows):
        for col in range(n_cols):
            top = row * cells_per_side
            left = col * cells_per_side
            block = ground[top:top + cells_per_side, left:left + cells_per_side]
            elevation[row, col] = block.mean()
    return elevation


def slope_aspect(elevation, cell):
    """Return (slope, aspect) of an elevation layer as 2-D float32 arrays, in degrees.

    Takes an elevation layer (meters) and its cell size (meters). Slope is in
    degrees. Aspect is the downslope direction in degrees clockwise from north
    (0 to 360). A flat cell has no real aspect; it gets 0.
    """
    # Rate of change down the rows and across the columns (meters per meter)
    change_per_row, change_per_col = np.gradient(elevation, cell)

    # Row 0 is north, so rising toward the north is minus the change per row
    rise_east = change_per_col
    rise_north = -change_per_row

    # Slope: angle of the steepest rise
    steepness = np.hypot(rise_east, rise_north)
    slope = np.degrees(np.arctan(steepness))

    # Aspect: compass direction of the steepest fall, turned to 0 to 360
    direction = np.degrees(np.arctan2(-rise_east, -rise_north))
    aspect = direction % 360.0
    return slope.astype(np.float32), aspect.astype(np.float32)
