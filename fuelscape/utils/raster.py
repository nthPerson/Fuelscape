"""Read and write layers as GeoTIFF files, and rasterize shapes onto a grid.

A layer is a 2-D float32 numpy array on a Grid, with NaN for no data.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import os

import numpy as np
import rasterio
import rasterio.features

from fuelscape.utils.grid import Grid, grid_transform


def write_layer(path, array, grid, name, units, date):
    """Write a 2-D array on a Grid to a one-band float32 GeoTIFF at path.

    NaN is the no-data value. The name, units and date (strings) are stored as tags.
    """
    # Make the folder if it is not there yet
    os.makedirs(os.path.dirname(path), exist_ok=True)

    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        height=grid.n_rows,
        width=grid.n_cols,
        count=1,
        dtype="float32",
        crs=grid.crs,
        transform=grid_transform(grid),
        nodata=np.nan,
    ) as dataset:
        dataset.write(array.astype("float32"), 1)
        dataset.update_tags(name=name, units=units, date=date)


def read_layer(path):
    """Return (array, grid, tags) read from a GeoTIFF written by write_layer.

    Takes the file's path. The array is 2-D float32, grid is its Grid, and
    tags is a dictionary with the keys name, units and date.
    """
    with rasterio.open(path) as dataset:
        array = dataset.read(1)
        all_tags = dataset.tags()

        # The values needed to rebuild the Grid
        x_min = dataset.bounds.left
        y_max = dataset.bounds.top
        cell = dataset.res[0]
        n_cols = dataset.width
        n_rows = dataset.height
        crs = dataset.crs.to_string()

    grid = Grid(x_min, y_max, cell, n_cols, n_rows, crs)
    tags = {"name": all_tags["name"], "units": all_tags["units"], "date": all_tags["date"]}
    return array, grid, tags


def rasterize(shapes, grid):
    """Return a boolean array of the grid's shape, True where a cell is touched by a shape.

    Takes a list of shapely geometries (in the grid's crs) and a Grid.
    """
    # rasterio cannot make a True/False array, so it writes 1 into every cell a
    # shape touches (0 elsewhere) and the result is converted afterwards
    mask = rasterio.features.rasterize(
        shapes,
        out_shape=(grid.n_rows, grid.n_cols),
        transform=grid_transform(grid),
        all_touched=True,
        dtype="uint8",
    )
    return mask.astype(bool)
