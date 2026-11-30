"""Lidar subpackage: read point clouds and compute fuel and terrain layers.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

from fuelscape.lidar.ept import read_laz, read_points
from fuelscape.lidar.ground import (
    ground_surface, height_above_ground, mean_elevation, slope_aspect,
)
from fuelscape.lidar.metrics import (
    METRIC_NAMES, canopy_base_height, canopy_cover, canopy_height, cell_metrics,
    fuel_metrics, ladder_fuel_density, understory_density,
)

# The same names, one row per import statement above
__all__ = [
    "read_laz", "read_points",
    "ground_surface", "height_above_ground", "mean_elevation", "slope_aspect",
    "METRIC_NAMES", "canopy_base_height", "canopy_cover", "canopy_height",
    "cell_metrics", "fuel_metrics", "ladder_fuel_density", "understory_density",
]
