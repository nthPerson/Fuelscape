"""Worked example: fuelscape on the bundled test area, step by step. Run: python main.py

The test area is a 500 m square inside the Old Trails fire (Spokane, 2026). The
example turns its lidar into fuel layers and its before-and-after images into
burn severity, relates the two, and saves everything to output/example/. It
runs offline in about a minute, from the project root.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import os

import numpy as np

# The top-level modules (fires, buildings, analysis, workflow) come from
# fuelscape itself; the lidar, optical and utils subpackages have their own
from fuelscape import (
    CELL_PREDICTORS, GROUND_CELL, MARGIN, RINGS, building_table, cell_table,
    drop_building_points, label_fires, rank_correlations, read_buildings, read_fires,
    ring_metrics, spacing,
)
from fuelscape.lidar import (
    cell_metrics, ground_surface, height_above_ground, mean_elevation, read_laz,
    slope_aspect,
)
from fuelscape.optical import (
    clear_mask, dnbr, nbr, read_band, read_reflectance, severity_class, water_mask,
)
from fuelscape.utils import grid_bounds, grid_from_bounds, rasterize, save_results

# The bundled test area's files
DATA_DIR = os.path.join("fuelscape", "data", "subset")
POINTS_FILE = os.path.join(DATA_DIR, "points.laz")
BUILDINGS_FILE = os.path.join(DATA_DIR, "buildings.geojson")
PERIMETER_FILE = os.path.join(DATA_DIR, "perimeter.geojson")
PRE_NIR_FILE = os.path.join(DATA_DIR, "pre_nir08.tif")
PRE_SWIR_FILE = os.path.join(DATA_DIR, "pre_swir22.tif")
PRE_SCL_FILE = os.path.join(DATA_DIR, "pre_scl.tif")
POST_NIR_FILE = os.path.join(DATA_DIR, "post_nir08.tif")
POST_SWIR_FILE = os.path.join(DATA_DIR, "post_swir22.tif")
POST_SCL_FILE = os.path.join(DATA_DIR, "post_scl.tif")

OUTPUT_DIR = os.path.join("output", "example")

# Year of the lidar survey, and dates of the images before and after the fire.
# The image layers carry both dates.
LIDAR_YEAR = "2022"
DATE_PRE = "2026-07-27"
DATE_POST = "2026-09-20"
IMAGE_DATES = DATE_PRE + " to " + DATE_POST

# Severity classes 2 (moderate-low), 3 (moderate-high) and 4 (high) count as
# moderate or high severity
MODERATE_CLASS = 2

# Correlated with building loss in step 7: fuel in the nearest ring (0-10 m), and spacing
BUILDING_PREDICTORS = [
    "canopy_height_0_10", "canopy_cover_0_10", "canopy_base_height_0_10",
    "ladder_fuel_density_0_10", "understory_density_0_10", "nearest_distance", "count_30m",
]


def study_area():
    """Read the fire and buildings and make the grid; return (fires, buildings, in_fire, grid)."""
    fires = read_fires(PERIMETER_FILE)
    buildings = read_buildings(BUILDINGS_FILE)

    # Label each building with the fire it is in, and keep those inside the fire
    labelled = label_fires(buildings, fires)
    in_fire = labelled[labelled["fire"] != ""]

    # The 20 m grid that every layer sits on, around the fire
    grid = grid_from_bounds(fires.total_bounds)
    print(f"Step 1 of 7: study area of {grid.n_rows} x {grid.n_cols} cells, 20 m each")
    return fires, buildings, in_fire, grid


def lidar_layers(grid, buildings):
    """Turn the lidar points into fuel and terrain layers; return (layers, points).

    The points returned have a height above ground (m) and none on a footprint.
    """
    points = read_laz(POINTS_FILE)

    # Ground surface on a 1 m grid over the test area plus MARGIN (150 m) on
    # every side, so it is good at the edge and rings near the edge are
    # complete; then each point's height above it
    x_min, y_min, x_max, y_max = grid_bounds(grid)
    margin_bounds = (x_min - MARGIN, y_min - MARGIN, x_max + MARGIN, y_max + MARGIN)
    ground_grid = grid_from_bounds(margin_bounds, GROUND_CELL)
    ground = ground_surface(points, ground_grid)
    points["height"] = height_above_ground(points, ground, ground_grid)

    # Drop the points on footprints, so roofs do not count as canopy
    kept = drop_building_points(points, buildings, ground_grid)

    # The five fuel metrics in each 20 m cell; points in the margin are ignored
    layers = cell_metrics(kept, grid)

    # Elevation: the ground surface covers the test area plus the margin, so
    # slicing the margin's cells off each side leaves exactly the test area;
    # then average each 20 m cell
    margin_cells = round(MARGIN / GROUND_CELL)
    core = ground[margin_cells:-margin_cells, margin_cells:-margin_cells]
    cells_per_side = round(grid.cell / GROUND_CELL)
    layers["elevation"] = mean_elevation(core, cells_per_side)

    # Slope and aspect from the elevation
    slope, aspect = slope_aspect(layers["elevation"], grid.cell)
    layers["slope"] = slope
    layers["aspect"] = aspect

    tallest = np.nanmax(layers["canopy_height"])
    print(f"Step 2 of 7: {len(points['x']):,} lidar points read; tallest canopy {tallest:.0f} m")
    return layers, kept


def burn_severity(grid):
    """Turn the images before and after the fire into the layers dnbr, severity and water."""
    # The Normalized Burn Ratio before and after the fire
    nir_pre = read_reflectance(PRE_NIR_FILE, grid)
    swir_pre = read_reflectance(PRE_SWIR_FILE, grid)
    nir_post = read_reflectance(POST_NIR_FILE, grid)
    swir_post = read_reflectance(POST_SWIR_FILE, grid)
    nbr_pre = nbr(nir_pre, swir_pre)
    nbr_post = nbr(nir_post, swir_post)

    # dNBR, with no value where either scene is not clear (cloud or no data)
    burn_change = dnbr(nbr_pre, nbr_post)
    scl_pre = read_band(PRE_SCL_FILE, grid)
    scl_post = read_band(POST_SCL_FILE, grid)
    is_clear = clear_mask(scl_pre) & clear_mask(scl_post)
    burn_change[~is_clear] = np.nan

    # Severity classes 0 to 4, and water (True) in the pre-fire scene
    severity = severity_class(burn_change)
    water = water_mask(scl_pre)

    # Share of the cells with a value that burned at moderate or high severity
    moderate = np.count_nonzero(severity >= MODERATE_CLASS)
    percent = 100 * moderate / np.count_nonzero(~np.isnan(severity))
    print(f"Step 3 of 7: {percent:.0f}% of cells burned at moderate or high severity")
    return {"dnbr": burn_change, "severity": severity, "water": water}


def cell_measures(lidar, burn, buildings, fires, grid):
    """Make the cell table: fuel, slope, dNBR and severity of each 20 m cell in the fire."""
    # Leave out cells touched by a footprint, and water
    on_building = rasterize(list(buildings.geometry), grid)
    exclude = on_building | burn["water"]

    # One row per cell in the fire, with the fuel metrics, slope, dNBR and severity
    cell_layers = {}
    for name in CELL_PREDICTORS:
        cell_layers[name] = lidar[name]
    cell_layers["dnbr"] = burn["dnbr"]
    cell_layers["severity"] = burn["severity"]
    cells = cell_table(cell_layers, grid, fires, exclude)
    print(f"Step 4 of 7: {len(cells)} cells in the fire, leaving out footprints and water")
    return cells


def building_measures(points, buildings, in_fire, slope, grid):
    """Measure fuel and spacing around each building in the fire; return the building table."""
    # The five fuel metrics in each ring (0-10, 10-30 and 30-100 m) around each footprint
    rings = ring_metrics(points, in_fire, RINGS)

    # Distance to the nearest footprint, and footprints within 30 m
    spacing_table = spacing(in_fire, buildings)

    # One row per building: damage, slope, spacing and rings
    building_rows = building_table(in_fire, rings, spacing_table, slope, grid)
    destroyed = np.count_nonzero(building_rows["damage"] == "destroyed")
    undamaged = np.count_nonzero(building_rows["damage"] == "undamaged")
    other = len(building_rows) - destroyed - undamaged
    counts = f"{destroyed} destroyed, {undamaged} undamaged, {other} other"
    print(f"Step 5 of 7: rings around {len(building_rows)} buildings; {counts}")
    return building_rows


def print_correlations(correlations):
    """Print each predictor and its correlation, to two decimals, in aligned columns."""
    for predictor, correlation in zip(correlations["predictor"], correlations["correlation"]):
        print(f"    {predictor:<26}{correlation:6.2f}")


def correlate_fuel_with_outcomes(cells, building_rows):
    """Print the rank correlations of fuel, slope and spacing with dNBR and with building loss."""
    cell_correlations = rank_correlations(cells, CELL_PREDICTORS, "dnbr")
    building_correlations = rank_correlations(building_rows, BUILDING_PREDICTORS, "destroyed")

    print("Step 7 of 7: rank correlations (Spearman, -1 to 1)")
    print("  Association only, not prediction: wind drove this fire and is not")
    print("  in this analysis, so these numbers cannot say what will burn.")
    print(f"  Fuel and slope in each of {len(cells)} cells, with its dNBR:")
    print_correlations(cell_correlations)
    print("  Fuel and spacing near each building, with destroyed (1) or not (0):")
    print_correlations(building_correlations)


def run_example(out_dir):
    """Run the seven steps on the bundled test area and save the results in out_dir."""
    # 1. Study area: the fire, its buildings, and the 20 m grid
    fires, buildings, in_fire, grid = study_area()
    # 2. Lidar: fuel and terrain layers
    lidar, points = lidar_layers(grid, buildings)
    # 3. Imagery: burn severity
    burn = burn_severity(grid)
    # 4. Cells: fuel, slope and burn severity of each cell in the fire
    cells = cell_measures(lidar, burn, buildings, fires, grid)
    # 5. Buildings: fuel in the rings around each building, and spacing
    building_rows = building_measures(points, buildings, in_fire, lidar["slope"], grid)
    # 6. Save the layers, the tables and the maps
    save_results(out_dir, grid, fires, lidar, LIDAR_YEAR, burn, IMAGE_DATES,
                 cells, building_rows, in_fire)
    # One map per layer, plus the buildings map
    n_layers = len(lidar) + len(burn)
    print(f"Step 6 of 7: saved {n_layers} layers, {n_layers + 1} maps and 2 tables")
    # 7. Rank correlations of fuel with burn severity and with building loss
    correlate_fuel_with_outcomes(cells, building_rows)

    figures_dir = os.path.join(out_dir, "figures")
    print("Open the buildings map:  " + os.path.join(figures_dir, "canopy_height_buildings.png"))
    print("Open the dNBR map:       " + os.path.join(figures_dir, "dnbr.png"))
    print("Open the building table: " + os.path.join(out_dir, "tables", "buildings.csv"))


if __name__ == "__main__":
    run_example(OUTPUT_DIR)
