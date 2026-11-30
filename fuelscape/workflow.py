"""The full-event pipeline that run_spokane.py runs: lidar tiles, imagery, and the analysis tables.

Every step runs on an "event": a small JSON settings file naming the fire
perimeters, the building footprints, the cloud lidar collections and the two
catalog scenes, such as data/spokane_2026.json. Outputs go under one folder:
tiles/, layers/, tables/ and figures/.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import json
import os
import time

import numpy as np
import pandas as pd
from shapely.geometry import box

from fuelscape.analysis import (
    building_result, building_table, cell_result, cell_table, cross_fire_auc,
    cross_fire_r2, rank_correlations,
)
from fuelscape.buildings import (
    RINGS, drop_building_points, label_fires, read_buildings, ring_metrics, spacing,
)
from fuelscape.figures import plot_auc, plot_metric_by_severity
from fuelscape.fires import read_fires
from fuelscape.lidar.ept import read_points
from fuelscape.lidar.ground import (
    GROUND_CLASS, ground_surface, height_above_ground, mean_elevation, slope_aspect,
)
from fuelscape.lidar.metrics import METRIC_NAMES, cell_metrics
from fuelscape.optical.indices import dnbr, nbr, severity_class
from fuelscape.optical.scene import clear_mask, read_band, read_reflectance, water_mask
from fuelscape.optical.stac import asset_href, get_item
from fuelscape.utils.grid import cell_id, cell_index, grid_from_bounds, tiles
from fuelscape.utils.plotting import plot_layer
from fuelscape.utils.raster import rasterize, read_layer
from fuelscape.utils.save import LAYER_UNITS, save_layer, save_table

# Each tile is read with this margin on every side (meters), so the ground
# surface is good at the tile edge and rings around buildings near the edge are
# complete: the outer ring reaches 100 m from a footprint's edge, and footprints
# reach up to about 43 m from their centroid
MARGIN = 150.0

# Cell size of the ground surface (meters)
GROUND_CELL = 1.0

# A lidar source is used for a tile when its ground points reach at least this
# share of the tile's 20 m cells
MIN_COVERAGE = 0.95

# The three Sentinel-2 bands read from each scene
BANDS = ["nir08", "swir22", "scl"]

# Layers saved for each tile, and the layers written by each step
TILE_LAYERS = METRIC_NAMES + ["elevation"]
LIDAR_LAYERS = TILE_LAYERS + ["slope", "aspect", "lidar_year"]
ALL_LAYERS = LIDAR_LAYERS + ["dnbr", "severity", "water"]

# Columns of the cell table
CELL_LAYERS = ["lidar_year"] + METRIC_NAMES + ["slope", "dnbr", "severity"]

# Predictors. The models leave out canopy base height: it is NaN wherever
# there is no canopy, so it would drop most rows from a model.
CELL_PREDICTORS = METRIC_NAMES + ["slope"]
CELL_MODEL_PREDICTORS = [
    "canopy_height",
    "canopy_cover",
    "ladder_fuel_density",
    "understory_density",
    "slope",
]
SPACING_PREDICTORS = ["nearest_distance", "count_30m"]
BUILDING_FUEL_PREDICTORS = [
    "canopy_height_0_10", "canopy_cover_0_10", "ladder_fuel_density_0_10", "understory_density_0_10",
    "canopy_height_10_30", "canopy_cover_10_30", "ladder_fuel_density_10_30", "understory_density_10_30",
    "canopy_height_30_100", "canopy_cover_30_100", "ladder_fuel_density_30_100", "understory_density_30_100",
    "slope",
]
BUILDING_MODELS = {
    "spacing": SPACING_PREDICTORS,
    "fuel": BUILDING_FUEL_PREDICTORS,
    "fuel_and_spacing": BUILDING_FUEL_PREDICTORS + SPACING_PREDICTORS,
}


def read_event(path):
    """Read an event JSON file; return its settings as a dictionary.

    Takes the path of the event file. The perimeter and building files are
    written relative to the folder that holds the event file; they are
    returned as paths that include that folder.
    """
    with open(path, encoding="utf-8") as file:
        event = json.load(file)
    folder = os.path.dirname(path)

    event["perimeters"] = os.path.join(folder, event["perimeters"])
    event["buildings"] = os.path.join(folder, event["buildings"])
    return event


def _layer_path(out_dir, name):
    """Return the path of a layer's GeoTIFF, such as layers/slope.tif."""
    return os.path.join(out_dir, "layers", name + ".tif")


# Lidar step


def _with_margin(bounds):
    """Return bounds (x_min, y_min, x_max, y_max) in meters grown by MARGIN on every side."""
    x_min, y_min, x_max, y_max = bounds
    return (x_min - MARGIN, y_min - MARGIN, x_max + MARGIN, y_max + MARGIN)


def _tile_path(out_dir, tile_id, ending):
    """Return the path of a tile's saved file, such as tiles/tile_0012.npz."""
    return os.path.join(out_dir, "tiles", f"tile_{tile_id:04d}{ending}")


def _ground_coverage(points, grid):
    """Return the share (0 to 1) of the grid's cells that hold at least one ground point.

    Takes a point dictionary and a tile's Grid. Points outside the grid are
    ignored.
    """
    is_ground = points["classification"] == GROUND_CLASS
    row, col = cell_index(grid, points["x"][is_ground], points["y"][is_ground])

    # True for the ground points inside the grid
    inside = (row >= 0) & (row < grid.n_rows) & (col >= 0) & (col < grid.n_cols)

    # Count the distinct cells that the ground points fall in
    ids = cell_id(grid, row[inside], col[inside])
    covered = len(np.unique(ids))
    return covered / (grid.n_rows * grid.n_cols)


def _choose_points(event, tile_bounds, cache_dir):
    """Choose the lidar source for one tile; return (points, year, coverage).

    Takes the event, the tile's bounds (UTM meters) and a cache folder. The
    sources are tried in order: the first whose ground points cover at least
    MIN_COVERAGE of the tile's cells is used, or else the one with the highest
    coverage (over the river and at the edge of a survey). The points include
    the tile's margin.
    """
    tile_grid = grid_from_bounds(tile_bounds)
    read_bounds = _with_margin(tile_bounds)

    # -1 so the first source is always remembered
    best_points = None
    best_year = None
    best_coverage = -1.0
    for source in event["lidar"]:
        points = read_points(source["url"], read_bounds, cache_dir)
        coverage = _ground_coverage(points, tile_grid)

        # A source that covers the tile is used straight away
        if coverage >= MIN_COVERAGE:
            return points, source["year"], coverage

        # Otherwise remember the best source so far
        if coverage > best_coverage:
            best_points = points
            best_year = source["year"]
            best_coverage = coverage
    return best_points, best_year, best_coverage


def _buildings_in_tile(buildings, tile_bounds):
    """Return the buildings whose footprint centroid is inside the tile.

    The west and north edges are inside and the east and south edges are not,
    the same way grid cells are counted, so each building is in one tile.
    """
    x_min, y_min, x_max, y_max = tile_bounds
    centroids = buildings.geometry.centroid
    inside_x = (centroids.x >= x_min) & (centroids.x < x_max)
    inside_y = (centroids.y > y_min) & (centroids.y <= y_max)
    return buildings[inside_x & inside_y]


def process_tile(points, tile_bounds, footprints, labelled):
    """Turn one tile's lidar points into its layers and its building ring table.

    Takes the point dictionary for the tile plus its margin (UTM meters), the
    tile's bounds, all building footprints, and the buildings labelled with a
    fire. Returns (layers, rings): a dictionary of 2-D float32 layers on the
    tile's 20 m grid (the five fuel metrics and elevation in meters), and a
    DataFrame of ring metrics for the labelled buildings whose centroid is in
    the tile. Adds a height array (meters above ground) to points.
    """
    tile_grid = grid_from_bounds(tile_bounds)
    ground_grid = grid_from_bounds(_with_margin(tile_bounds), GROUND_CELL)

    # Ground surface on the 1 m grid, and each point's height above it
    ground = ground_surface(points, ground_grid)
    points["height"] = height_above_ground(points, ground, ground_grid)

    # Remove the points on building footprints
    kept = drop_building_points(points, footprints, ground_grid)

    # Fuel metrics in the tile's 20 m cells; margin points fall outside and are ignored
    layers = cell_metrics(kept, tile_grid)

    # Mean elevation of each 20 m cell. The 1 m ground grid covers the tile
    # plus the margin; slicing the margin's cells off each side leaves exactly
    # the tile.
    margin_cells = round(MARGIN / GROUND_CELL)
    core = ground[margin_cells:-margin_cells, margin_cells:-margin_cells]
    cells_per_side = round(tile_grid.cell / GROUND_CELL)
    layers["elevation"] = mean_elevation(core, cells_per_side)

    # Fuel in the rings around the labelled buildings in this tile
    tile_buildings = _buildings_in_tile(labelled, tile_bounds)
    rings = ring_metrics(kept, tile_buildings, RINGS)
    return layers, rings


def _save_tile(out_dir, tile_id, layers, rings, year):
    """Save a finished tile: its ring table as CSV, then its layers and lidar year in one .npz."""
    os.makedirs(os.path.join(out_dir, "tiles"), exist_ok=True)

    # A tile without labelled buildings has no ring table
    if len(rings) > 0:
        rings.to_csv(_tile_path(out_dir, tile_id, "_rings.csv"), index=False)

    # Written last, because this file marks the tile as finished
    np.savez(
        _tile_path(out_dir, tile_id, ".npz"),
        year=year,
        canopy_height=layers["canopy_height"],
        canopy_cover=layers["canopy_cover"],
        canopy_base_height=layers["canopy_base_height"],
        ladder_fuel_density=layers["ladder_fuel_density"],
        understory_density=layers["understory_density"],
        elevation=layers["elevation"],
    )


def _tiles_in_perimeter(grid, perimeter):
    """Return the (tile_id, bounds) of the grid's tiles whose box touches the perimeter."""
    selected = []
    for tile_id, bounds in tiles(grid):
        x_min, y_min, x_max, y_max = bounds
        if box(x_min, y_min, x_max, y_max).intersects(perimeter):
            selected.append((tile_id, bounds))
    return selected


def run_lidar(event, fire_name, out_dir, cache_dir):
    """Process every tile within one cell of a fire's perimeter, saving each under out_dir/tiles.

    Takes the event, the fire's name (such as "Old Trails"), the output folder
    and the cache folder. A tile whose file already exists is skipped, so an
    interrupted run continues where it stopped. Prints one line per tile.
    """
    # The event's grid and this fire's perimeter
    fires = read_fires(event["perimeters"])
    grid = grid_from_bounds(fires.total_bounds)
    perimeter = fires.geometry[fires["fire"] == fire_name].iloc[0]

    # All footprints (points on them are dropped) and the buildings inside a
    # fire (rings are measured)
    footprints = read_buildings(event["buildings"])
    labelled = label_fires(footprints, fires)
    in_fire = labelled[labelled["fire"] != ""]

    # The tiles touching the perimeter grown by one cell: slope needs a neighbouring
    # cell on each side, so it is then defined for every cell inside the perimeter
    # (this adds 8 tiles over the three fires)
    fire_tiles = _tiles_in_perimeter(grid, perimeter.buffer(grid.cell))
    for i in range(len(fire_tiles)):
        tile_id, bounds = fire_tiles[i]
        label = f"{fire_name}, tile {i + 1} of {len(fire_tiles)}"

        # A tile saved by an earlier run is not done again
        if os.path.exists(_tile_path(out_dir, tile_id, ".npz")):
            print(f"{label}: already done, skipped")
            continue

        # Read the tile from the first lidar source that covers it
        start = time.time()
        points, year, coverage = _choose_points(event, bounds, cache_dir)

        # Over water or outside every survey a tile can have no ground points
        if coverage == 0:
            print(f"{label}: no ground points, skipped")
            continue

        layers, rings = process_tile(points, bounds, footprints, in_fire)
        _save_tile(out_dir, tile_id, layers, rings, year)
        seconds = time.time() - start
        percent = coverage * 100
        n_points = len(points["x"])
        print(f"{label}: {year} lidar, {percent:.0f}% ground coverage, {n_points} points, {seconds:.0f} s")


def _place_tile(layers, path, grid, tile_bounds):
    """Copy one saved tile's layers and lidar year into the full-grid layers, at the tile's place.

    Fills the arrays of the layers dictionary in place.
    """
    x_min, y_min, x_max, y_max = tile_bounds

    # Row and column of the tile's north-west cell in the full grid
    row, col = cell_index(grid, x_min, y_max)

    with np.load(path) as saved:
        n_rows, n_cols = saved["elevation"].shape
        for name in TILE_LAYERS:
            layers[name][row:row + n_rows, col:col + n_cols] = saved[name]
        layers["lidar_year"][row:row + n_rows, col:col + n_cols] = saved["year"]


def write_lidar_layers(event, out_dir):
    """Mosaic all saved tiles into full-grid layers and write them to out_dir/layers.

    Writes the five fuel metrics, elevation, slope, aspect and lidar_year as
    GeoTIFFs, with a map of each in out_dir/figures, and all tiles' ring
    tables as out_dir/tables/rings.csv.
    """
    fires = read_fires(event["perimeters"])
    grid = grid_from_bounds(fires.total_bounds)

    # Empty full-grid layers; cells of tiles not processed stay NaN
    layers = {}
    for name in TILE_LAYERS + ["lidar_year"]:
        layers[name] = np.full((grid.n_rows, grid.n_cols), np.nan, dtype=np.float32)

    # Place every saved tile, and collect its ring table
    ring_tables = []
    for tile_id, bounds in tiles(grid):
        tile_file = _tile_path(out_dir, tile_id, ".npz")
        rings_file = _tile_path(out_dir, tile_id, "_rings.csv")
        if not os.path.exists(tile_file):
            continue
        _place_tile(layers, tile_file, grid, bounds)
        if os.path.exists(rings_file):
            ring_tables.append(pd.read_csv(rings_file))

    # Slope and aspect from the mosaicked elevation
    slope, aspect = slope_aspect(layers["elevation"], grid.cell)
    layers["slope"] = slope
    layers["aspect"] = aspect

    # The layers' date is the lidar years used, such as "2019 and 2022"
    year_layer = layers["lidar_year"]
    has_year = ~np.isnan(year_layer)
    years = np.unique(year_layer[has_year])
    year_words = [str(int(year)) for year in years]
    date = " and ".join(year_words)
    for name in LIDAR_LAYERS:
        save_layer(out_dir, name, layers[name], grid, date, fires)

    save_table(out_dir, "rings", pd.concat(ring_tables))


# Optical step


def _scene_bands(scene_id, cache_dir):
    """Return a dictionary of band name to web address for one catalog scene."""
    item = get_item(scene_id, cache_dir)
    addresses = {}
    for band in BANDS:
        addresses[band] = asset_href(item, band)
    return addresses


def _scene_nbr(addresses, grid):
    """Return (NBR, scene classification) on the grid for one scene.

    Takes a dictionary of band name to web address and the grid.
    """
    nir = read_reflectance(addresses["nir08"], grid)
    swir = read_reflectance(addresses["swir22"], grid)
    scl = read_band(addresses["scl"], grid)
    return nbr(nir, swir), scl


def run_optical(event, out_dir, cache_dir):
    """Compute burn severity from the pre- and post-fire scenes and write it to out_dir/layers.

    Writes dnbr (unitless; NaN where either scene is not clear), severity
    (classes 0 to 4) and water (1 where the pre-fire scene is water, else 0)
    on the event's grid, with a map of each in out_dir/figures.
    """
    fires = read_fires(event["perimeters"])
    grid = grid_from_bounds(fires.total_bounds)

    # The band addresses of each scene, from the catalog
    addresses_pre = _scene_bands(event["scene_pre"], cache_dir)
    addresses_post = _scene_bands(event["scene_post"], cache_dir)

    # NBR and scene classification for each scene
    nbr_pre, scl_pre = _scene_nbr(addresses_pre, grid)
    nbr_post, scl_post = _scene_nbr(addresses_post, grid)

    # dNBR, with no value where either scene is not clear
    burn_change = dnbr(nbr_pre, nbr_post)
    is_clear = clear_mask(scl_pre) & clear_mask(scl_post)
    burn_change[~is_clear] = np.nan

    severity = severity_class(burn_change)
    water = water_mask(scl_pre).astype(np.float32)

    dates = event["date_pre"] + " to " + event["date_post"]
    save_layer(out_dir, "dnbr", burn_change, grid, dates, fires)
    save_layer(out_dir, "severity", severity, grid, dates, fires)
    save_layer(out_dir, "water", water, grid, dates, fires)


# Analysis step


def _read_layers(out_dir):
    """Read every layer back from out_dir/layers; return (dictionary of name -> array, Grid)."""
    layers = {}
    for name in ALL_LAYERS:
        array, grid, tags = read_layer(_layer_path(out_dir, name))
        layers[name] = array
    return layers, grid


def _cell_tables(out_dir, layers, grid, fires, buildings):
    """Build and save the cell table and its rank correlations; return (cells, correlations).

    Takes the output folder, the layers dictionary, the grid, the fire table
    and all building footprints.
    """
    # Leave out cells touched by a footprint, and water
    on_building = rasterize(list(buildings.geometry), grid)
    is_water = layers["water"] == 1
    exclude = on_building | is_water

    # One row per kept cell, with the cell layers as columns
    cell_layers = {}
    for name in CELL_LAYERS:
        cell_layers[name] = layers[name]
    cells = cell_table(cell_layers, grid, fires, exclude)
    save_table(out_dir, "cells", cells)

    # Rank correlation of each predictor with dNBR, per fire
    correlations = rank_correlations(cells, CELL_PREDICTORS, "dnbr")
    save_table(out_dir, "cell_correlations", correlations)
    return cells, correlations


def _cross_fire_tests(out_dir, cells, building_rows):
    """Run the cross-fire tests for cells and buildings; return the building AUC table.

    Fits on all fires but one and scores on the one left out. Writes both
    tables: tables/cell_cross_fire.csv (R² of the cell model) and
    tables/building_cross_fire.csv (AUC of each building model).
    """
    cell_scores = cross_fire_r2(cells, CELL_MODEL_PREDICTORS, "dnbr")
    save_table(out_dir, "cell_cross_fire", cell_scores)

    # Drop once the buildings missing any predictor of the largest model or the
    # outcome, so all three models are scored on exactly the same buildings
    needed = BUILDING_MODELS["fuel_and_spacing"] + ["destroyed"]
    complete = building_rows.dropna(subset=needed)
    results = []
    for model_name in BUILDING_MODELS:
        result = cross_fire_auc(complete, BUILDING_MODELS[model_name], "destroyed")
        result["model"] = model_name
        results.append(result)
    building_cross_fire = pd.concat(results)
    save_table(out_dir, "building_cross_fire", building_cross_fire)
    return building_cross_fire


def _summary_table(cell_correlations, building_cross_fire):
    """Return the summary table: the numbers that judge each question, and its result.

    Takes the cell correlation table and the building cross-fire table.
    Columns: comparison ("cells" or "buildings"), measure and value. Values are
    text, so numbers (rounded to three decimals) and result words share a column.
    """
    weakest, same_sign, largest, cell_word = cell_result(cell_correlations, METRIC_NAMES)
    mean_auc, gain, building_word = building_result(building_cross_fire)

    # Cells: each fuel metric's weakest correlation over the fires, its largest
    # absolute correlation, and whether its sign holds
    rows = []
    for metric in METRIC_NAMES:
        rows.append(["cells", metric + " weakest correlation", f"{weakest[metric]:.3f}"])
        rows.append(["cells", metric + " largest correlation", f"{largest[metric]:.3f}"])
        rows.append(["cells", metric + " same sign in every fire", str(same_sign[metric])])
    rows.append(["cells", "result", cell_word])

    # Buildings: each model's mean AUC over the held-out fires, the gain, and the result
    for model_name in mean_auc:
        rows.append(["buildings", model_name + " mean AUC", f"{mean_auc[model_name]:.3f}"])
    rows.append(["buildings", "fuel_and_spacing minus spacing mean AUC", f"{gain:.3f}"])
    rows.append(["buildings", "result", building_word])
    return pd.DataFrame(rows, columns=["comparison", "measure", "value"])


def _save_auc_plot(out_dir, event, building_cross_fire):
    """Save a bar chart of each building model's AUC by held-out fire to out_dir/figures.

    Takes the output folder, the event, and the building cross-fire table from
    _cross_fire_tests.
    """
    dates = event["date_pre"] + " to " + event["date_post"]
    title = f"Building loss AUC (unitless) by held-out fire, {dates}"
    path = os.path.join(out_dir, "figures", "auc_by_model.png")
    plot_auc(building_cross_fire, title, path)


def _crop_to_fire(array, grid, perimeter):
    """Return (fire_array, fire_grid): the part of a full-grid layer that covers one fire.

    Takes a layer on the event's grid, that Grid, and the fire's perimeter.
    fire_grid is the fire's own 20 m grid around its perimeter, and
    fire_array is the layer's rows and columns on that grid.
    """
    fire_grid = grid_from_bounds(perimeter.bounds)

    # Row and column of the fire grid's north-west cell in the event's grid.
    # Both grids have their edges on multiples of 20 m, so the fire grid's
    # cells are cells of the event's grid.
    row, col = cell_index(grid, fire_grid.x_min, fire_grid.y_max)
    fire_array = array[row:row + fire_grid.n_rows, col:col + fire_grid.n_cols]
    return fire_array, fire_grid


def _save_building_maps(out_dir, fires, in_fire):
    """Save a map of each fire's canopy height and buildings by outcome to out_dir/figures.

    Takes the output folder, the fire table, and the buildings inside a fire
    (with "fire" and "damage" columns). Reads canopy height from out_dir/layers.
    Titles give the fire, the layer, its units and its date; the fire is drawn
    as an outline.
    """
    # One map per fire, zoomed to that fire so the footprints are large enough to see.
    # Canopy height is drawn in gray so the blue and orange footprints stand out.
    array, grid, tags = read_layer(_layer_path(out_dir, "canopy_height"))
    for fire in fires["fire"]:
        fire_outline = fires[fires["fire"] == fire]
        fire_buildings = in_fire[in_fire["fire"] == fire]
        perimeter = fire_outline.geometry.iloc[0]
        fire_array, fire_grid = _crop_to_fire(array, grid, perimeter)

        title = f"{fire}: canopy_height ({tags['units']}) and buildings by outcome, {tags['date']}"
        file_name = "canopy_height_buildings_" + fire.lower().replace(" ", "_") + ".png"
        path = os.path.join(out_dir, "figures", file_name)
        plot_layer(fire_array, fire_grid, title, "Greys", fire_outline, path, fire_buildings)


def _save_severity_plots(out_dir, event, cells):
    """Save one box plot per fuel metric, of its values by burn-severity class, to out_dir/figures.

    Titles give the metric, its units and the dates of the two scenes behind
    the severity classes.
    """
    dates = event["date_pre"] + " to " + event["date_post"]
    for metric in METRIC_NAMES:
        title = f"{metric} ({LAYER_UNITS[metric]}), {dates}"
        path = os.path.join(out_dir, "figures", "metric_by_severity_" + metric + ".png")
        plot_metric_by_severity(cells, metric, title, path)


def run_analysis(event, out_dir):
    """Build the cell and building tables, run the comparisons, and save the maps and plots.

    Reads the layers and rings.csv from out_dir; writes the tables to
    out_dir/tables, and the buildings maps and plots to out_dir/figures. The
    event needs at least two fires, because the cross-fire tests fit on the
    other fires and score on the one left out.
    """
    fires = read_fires(event["perimeters"])
    buildings = read_buildings(event["buildings"])
    layers, grid = _read_layers(out_dir)
    cells, cell_correlations = _cell_tables(out_dir, layers, grid, fires, buildings)

    # Buildings inside a perimeter, with spacing measured against all footprints
    labelled = label_fires(buildings, fires)
    in_fire = labelled[labelled["fire"] != ""]
    spacing_table = spacing(in_fire, buildings)
    rings = pd.read_csv(os.path.join(out_dir, "tables", "rings.csv"))
    building_rows = building_table(labelled, rings, spacing_table, layers["slope"], grid)
    save_table(out_dir, "buildings", building_rows)

    # Rank correlation of every predictor, all rings included, with loss
    ring_columns = [name for name in rings.columns if name != "building_id"]
    predictors = SPACING_PREDICTORS + ring_columns + ["slope"]
    correlations = rank_correlations(building_rows, predictors, "destroyed")
    save_table(out_dir, "building_correlations", correlations)

    # The cross-fire tests, the summary, and the AUC chart
    building_cross_fire = _cross_fire_tests(out_dir, cells, building_rows)
    summary = _summary_table(cell_correlations, building_cross_fire)
    save_table(out_dir, "summary", summary)
    _save_auc_plot(out_dir, event, building_cross_fire)

    # The buildings map of each fire, and the fuel metrics by severity class
    _save_building_maps(out_dir, fires, in_fire)
    _save_severity_plots(out_dir, event, cells)
