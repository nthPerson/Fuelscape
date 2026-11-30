"""Read Sentinel-2 bands onto the grid, with cloud and water masks.

The bands used (nir08, swir22, scl) are 20 m in UTM zone 11N, and the grid is
snapped to multiples of 20 m, so a band is read with a plain window and no
resampling.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import numpy as np
import rasterio
import rasterio.windows

# Scene classification classes that are not usable: 0 no data, 1 saturated or
# defective, 8 and 9 cloud, 10 cirrus. Cloud shadow (3) is deliberately kept as
# usable, because burn scars are often mislabelled as shadow and both scenes
# used are cloud-free.
UNUSABLE_CLASSES = [0, 1, 8, 9, 10]

WATER_CLASS = 6

# Raw image values times this number give surface reflectance. Sentinel-2 also
# has an offset of -0.1, but the Earth Search catalog has already applied it to
# the two scenes this project uses (their "earthsearch:boa_offset_applied"
# property is true), so it must not be subtracted again.
REFLECTANCE_SCALE = 0.0001


def read_band(href, grid):
    """Return one band's raw values for the grid's extent.

    Takes a band's address (or file path) and a Grid. Returns the raw values
    as a 2-D array of shape (n_rows, n_cols).
    """
    with rasterio.open(href) as dataset:
        # Pixels and cells are both 20 m and line up, so the window is the grid's
        # offset from the image's upper-left corner, counted in cells
        col_start = round((grid.x_min - dataset.bounds.left) / grid.cell)
        row_start = round((dataset.bounds.top - grid.y_max) / grid.cell)
        window = rasterio.windows.Window(col_start, row_start, grid.n_cols, grid.n_rows)
        return dataset.read(1, window=window)


def read_reflectance(href, grid):
    """Return one band as surface reflectance (unitless, 0 to 1) on the grid.

    Takes a band's address (or file path) and a Grid. Returns a float32 array
    of the grid's shape. Raw value 0 means no data and becomes NaN.
    """
    raw = read_band(href, grid)

    # Convert the raw whole numbers to reflectance
    reflectance = raw.astype(np.float32) * REFLECTANCE_SCALE

    # Raw 0 marks cells with no data
    reflectance[raw == 0] = np.nan
    return reflectance


def clear_mask(scl):
    """Return True where a cell is usable (not no data, defective, cloud or cirrus).

    Takes a scene classification array.
    """
    return ~np.isin(scl, UNUSABLE_CLASSES)


def water_mask(scl):
    """Return True where a cell is water.

    Takes a scene classification array.
    """
    return scl == WATER_CLASS
