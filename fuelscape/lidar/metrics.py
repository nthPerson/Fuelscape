"""Fuel metrics from height-normalized lidar points.

Each metric takes the heights (meters above ground) of one group of points
and returns one number. cell_metrics computes all five metrics for every
cell of a grid. Definitions follow spec section 2.4.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import numpy as np

from fuelscape.utils.grid import cell_id, cell_index

# A metric is NaN when its group has fewer points than this
MIN_POINTS = 20

# Height thresholds in meters
CANOPY_THRESHOLD = 2.0
LADDER_BOTTOM = 1.0
LADDER_TOP = 4.0
UNDERSTORY_BOTTOM = 0.5
UNDERSTORY_TOP = 2.0

# Percentiles
CANOPY_HEIGHT_PERCENTILE = 95
CANOPY_BASE_PERCENTILE = 10

FIRST_RETURN = 1

METRIC_NAMES = [
    "canopy_height",
    "canopy_cover",
    "canopy_base_height",
    "ladder_fuel_density",
    "understory_density",
]


def _percentile(values, percent):
    """Return a percentile of heights (meters), or NaN when there are too few points.

    Takes the heights and the percent.
    """
    # Too few points to trust the percentile
    if len(values) < MIN_POINTS:
        return np.nan
    return np.percentile(values, percent)


def _share(in_subset, in_group):
    """Return the share (0 to 1) of the group's points that are also in the subset.

    Takes two true/false arrays: in_subset and in_group. Returns NaN when the
    group has too few points.
    """
    group_count = np.count_nonzero(in_group)
    # Too few points to trust the share
    if group_count < MIN_POINTS:
        return np.nan
    subset_count = np.count_nonzero(in_subset & in_group)
    return subset_count / group_count


def canopy_height(height, first_return):
    """Return the 95th percentile of first-return height (meters).

    Takes heights (meters) and a true/false first-return array.
    """
    return _percentile(height[first_return], CANOPY_HEIGHT_PERCENTILE)


def canopy_cover(height, first_return):
    """Return the share of first returns above 2 m (0 to 1).

    Takes heights (meters) and a true/false first-return array.
    """
    above_canopy = height > CANOPY_THRESHOLD
    return _share(above_canopy, first_return)


def canopy_base_height(height):
    """Return the 10th percentile of heights above 2 m (meters).

    Takes heights (meters).
    """
    canopy_points = height[height > CANOPY_THRESHOLD]
    return _percentile(canopy_points, CANOPY_BASE_PERCENTILE)


def ladder_fuel_density(height):
    """Return the share of returns below 4 m that are 1 to 4 m (0 to 1).

    Takes heights (meters).
    """
    below_top = height < LADDER_TOP
    above_bottom = height >= LADDER_BOTTOM
    return _share(above_bottom, below_top)


def understory_density(height):
    """Return the share of returns below 2 m that are 0.5 to 2 m (0 to 1).

    Takes heights (meters).
    """
    below_top = height < UNDERSTORY_TOP
    above_bottom = height >= UNDERSTORY_BOTTOM
    return _share(above_bottom, below_top)


def fuel_metrics(height, first_return):
    """Return a dictionary of the five fuel metrics for one group of points.

    Takes the group's heights (meters) and a true/false first-return array.
    """
    return {
        "canopy_height": canopy_height(height, first_return),
        "canopy_cover": canopy_cover(height, first_return),
        "canopy_base_height": canopy_base_height(height),
        "ladder_fuel_density": ladder_fuel_density(height),
        "understory_density": understory_density(height),
    }


def cell_metrics(points, grid):
    """Return a dictionary of five 2-D float32 layers, one per fuel metric, on the grid.

    Takes a height-normalized point dictionary and a Grid. Points outside the
    grid are ignored. Cells without points are NaN.
    """
    # Keep only the points inside the grid
    row, col = cell_index(grid, points["x"], points["y"])
    inside = (row >= 0) & (row < grid.n_rows) & (col >= 0) & (col < grid.n_cols)
    ids = cell_id(grid, row[inside], col[inside])
    height = points["height"][inside]
    first_return = points["return_number"][inside] == FIRST_RETURN

    # Sort the points by cell id so each cell's points sit together
    order = np.argsort(ids)
    ids = ids[order]
    height = height[order]
    first_return = first_return[order]

    # The cells that have points, where each cell's run starts, and its length.
    # For example, sorted cell ids [3, 3, 7] give starts [0, 2] and counts
    # [2, 1], so cell 3 owns points 0-1 and cell 7 owns point 2.
    cell_ids, starts, counts = np.unique(ids, return_index=True, return_counts=True)

    layers = {}
    for name in METRIC_NAMES:
        layers[name] = np.full((grid.n_rows, grid.n_cols), np.nan, dtype=np.float32)

    # Compute the metrics for each cell from its run of points
    for i in range(len(cell_ids)):
        start = starts[i]
        end = start + counts[i]
        metrics = fuel_metrics(height[start:end], first_return[start:end])
        cell_row = cell_ids[i] // grid.n_cols
        cell_col = cell_ids[i] % grid.n_cols
        for name in METRIC_NAMES:
            layers[name][cell_row, cell_col] = metrics[name]
    return layers
