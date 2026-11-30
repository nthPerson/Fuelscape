"""Shared helpers used by the lidar and optical subpackages, the pipeline and main.py.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

from fuelscape.utils.crs import reproject_bounds, reproject_xy
from fuelscape.utils.download import fetch, fetch_json
from fuelscape.utils.grid import (
    GRID_CRS, Grid, cell_id, cell_index, grid_bounds, grid_from_bounds, grid_transform,
    tiles,
)
from fuelscape.utils.plotting import plot_layer
from fuelscape.utils.raster import rasterize, read_layer, write_layer
from fuelscape.utils.save import save_layer, save_results, save_table

# The same names, one row per import statement above
__all__ = [
    "reproject_bounds", "reproject_xy",
    "fetch", "fetch_json",
    "GRID_CRS", "Grid", "cell_id", "cell_index", "grid_bounds", "grid_from_bounds",
    "grid_transform", "tiles",
    "plot_layer",
    "rasterize", "read_layer", "write_layer",
    "save_layer", "save_results", "save_table",
]
