"""fuelscape: lidar fuel-structure layers and Sentinel-2 burn severity for wildfire analysis.

The functions and constants of the top-level modules (analysis, buildings,
figures, fires, workflow) are available here, for example
`from fuelscape import read_fires`. The lidar, optical and utils subpackages
have their own, for example `from fuelscape.lidar import ground_surface`.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

from fuelscape.analysis import (
    building_result, building_table, cell_result, cell_table, cross_fire_auc,
    cross_fire_r2, rank_correlations,
)
from fuelscape.buildings import (
    RINGS, drop_building_points, in_ring, label_fires, read_buildings, ring_metrics,
    spacing,
)
from fuelscape.figures import plot_auc, plot_metric_by_severity
from fuelscape.fires import read_fires
from fuelscape.workflow import (
    CELL_PREDICTORS, GROUND_CELL, MARGIN, read_event, run_analysis, run_lidar,
    run_optical, write_lidar_layers,
)

# The same names, one row per import statement above
__all__ = [
    "building_result", "building_table", "cell_result", "cell_table", "cross_fire_auc",
    "cross_fire_r2", "rank_correlations",
    "RINGS", "drop_building_points", "in_ring", "label_fires", "read_buildings",
    "ring_metrics", "spacing",
    "plot_auc", "plot_metric_by_severity",
    "read_fires",
    "CELL_PREDICTORS", "GROUND_CELL", "MARGIN", "read_event", "run_analysis", "run_lidar",
    "run_optical", "write_lidar_layers",
]
