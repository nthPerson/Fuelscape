"""Check the package's dNBR against the state soil burn severity map (Autumn Lane only).

Run from the project root after the optical step:
    python prototypes/compare_baer.py <output folder>
Prints, for each state severity class, the number of 20 m cells, the mean and
median dNBR, and the share of cells in each of the package's severity classes.
"""
import os
import sys

import geopandas as gpd
import numpy as np
import shapely

from fuelscape.utils.grid import GRID_CRS
from fuelscape.utils.raster import read_layer

out_dir = sys.argv[1]
dnbr, grid, tags = read_layer(os.path.join(out_dir, "layers", "dnbr.tif"))
severity, grid, tags = read_layer(os.path.join(out_dir, "layers", "severity.tif"))
water, grid, tags = read_layer(os.path.join(out_dir, "layers", "water.tif"))

# Center coordinates of every cell
cols = np.arange(grid.n_cols)
rows = np.arange(grid.n_rows)
x = grid.x_min + (cols + 0.5) * grid.cell
y = grid.y_max - (rows + 0.5) * grid.cell
x, y = np.meshgrid(x, y)

state = gpd.read_file(os.path.join("data", "spokane_2026", "soil_burn_severity_state_baer.geojson"))
state = state.to_crs(GRID_CRS)
order = ["Very Low or Unburned", "Low", "Moderate", "High", "Developed"]
print(f"{'state class':<22}{'cells':>8}{'mean':>8}{'median':>8}   share in package class 0-4")
for name in order:
    polygon = state.geometry[state["Description"] == name].iloc[0]
    inside = shapely.contains_xy(polygon, x, y) & ~np.isnan(dnbr) & (water == 0)
    values = dnbr[inside]
    shares = [np.mean(severity[inside] == k) for k in range(5)]
    shares = "  ".join(f"{s:.2f}" for s in shares)
    print(f"{name:<22}{len(values):>8}{values.mean():>8.3f}{np.median(values):>8.3f}   {shares}")
