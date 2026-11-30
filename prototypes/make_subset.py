"""Build the bundled test subset in fuelscape/data/subset/ (development script, not shipped).

Picks a 500 m window inside the Old Trails perimeter with many destroyed and
undamaged buildings, then saves for it (plus the workflow's 150 m tile margin where needed):
thinned lidar points, footprints without address or parcel fields, the
perimeter clipped to the window, and the six Sentinel-2 band cut-outs. main.py
reads these files. Needs the network once (lidar and imagery).

Run from the project root:
    python prototypes/make_subset.py

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import os

import geopandas as gpd
import laspy
import numpy as np
import rasterio
from shapely.geometry import box

from fuelscape.buildings import label_fires
from fuelscape.buildings import read_buildings
from fuelscape.fires import read_fires
from fuelscape.lidar.ept import read_points
from fuelscape.optical.scene import read_band
from fuelscape.optical.stac import asset_href
from fuelscape.optical.stac import get_item
from fuelscape.utils.grid import GRID_CRS
from fuelscape.utils.grid import grid_from_bounds
from fuelscape.workflow import MARGIN

RAW_FOLDER = "data/spokane_2026"
PERIMETER_FILE = RAW_FOLDER + "/fire_perimeters_wfigs.geojson"
BUILDING_FILE = RAW_FOLDER + "/structure_damage_spocoeoc.geojson"
OUT_FOLDER = "fuelscape/data/subset"
CACHE_DIR = "/home/robert/fuelscape_runs/cache"

LIDAR_URL = "https://s3-us-west-2.amazonaws.com/usgs-lidar-public/WA_NorthEast_2_B22/ept.json"
SCENE_PRE = "S2B_11TMN_20260727_0_L2A"
SCENE_POST = "S2C_11TMN_20260920_0_L2A"
BANDS = ["nir08", "swir22", "scl"]

FIRE = "Old Trails"
WINDOW = 500.0          # window side (m)
STEP = 20.0             # search step, one grid cell (m)
SEARCH = 1500.0         # search this far around the start point (m)
START_X = 462722.0      # dense neighborhood from the zoom figure (UTM m)
START_Y = 5284932.0
TARGET_DENSITY = 8.0    # thinned lidar density (points per m²)
SEED = 582
SCALE = 0.01            # LAZ coordinate precision (m)

# The only source fields kept
PERIMETER_FIELDS = [
    "attr_IncidentName",
    "attr_FireDiscoveryDateTime",
    "attr_InitialLongitude",
    "attr_InitialLatitude",
]
BUILDING_FIELDS = ["OBJECTID", "DamageStatus"]


def find_window(perimeter, buildings):
    """Search 500 m windows on 20 m lines; return the bounds with the most of the scarcer class."""
    centroids = buildings.geometry.centroid
    x = centroids.x.values
    y = centroids.y.values
    destroyed = buildings["damage"].values == "destroyed"
    undamaged = buildings["damage"].values == "undamaged"

    best_score = -1
    best_bounds = None
    left_start = np.floor((START_X - SEARCH) / STEP) * STEP
    bottom_start = np.floor((START_Y - SEARCH) / STEP) * STEP
    for left in np.arange(left_start, START_X + SEARCH, STEP):
        for bottom in np.arange(bottom_start, START_Y + SEARCH, STEP):
            bounds = (left, bottom, left + WINDOW, bottom + WINDOW)
            inside = (x >= left) & (x < left + WINDOW) & (y > bottom) & (y <= bottom + WINDOW)
            score = min(np.count_nonzero(inside & destroyed), np.count_nonzero(inside & undamaged))
            if score <= best_score:
                continue
            # The whole window must be inside the perimeter
            if not box(left, bottom, left + WINDOW, bottom + WINDOW).within(perimeter):
                continue
            best_score = score
            best_bounds = bounds
    return best_bounds


def write_points(window, path):
    """Read the 2022 lidar for the window plus margin, thin it, and write a LAZ file."""
    x_min = window[0] - MARGIN
    y_min = window[1] - MARGIN
    x_max = window[2] + MARGIN
    y_max = window[3] + MARGIN
    points = read_points(LIDAR_URL, (x_min, y_min, x_max, y_max), CACHE_DIR)
    area = (x_max - x_min) * (y_max - y_min)
    density = len(points["x"]) / area
    print(f"full density {density:.1f} points/m², {len(points['x'])} points")

    # Keep each point with a fixed probability, from a seeded generator
    generator = np.random.default_rng(SEED)
    keep = generator.random(len(points["x"])) < TARGET_DENSITY / density

    # Whole-centimeter integers, as stored in the file
    raw_x = np.round((points["x"][keep] - x_min) / SCALE).astype(np.int64)
    raw_y = np.round((points["y"][keep] - y_min) / SCALE).astype(np.int64)
    raw_z = np.round(points["z"][keep] / SCALE).astype(np.int64)

    # Rounding can move a point onto the east or south edge; those are outside
    # the bounds (west and north edges are inside), so drop them
    inside = (raw_x < round((x_max - x_min) / SCALE)) & (raw_y > 0)

    header = laspy.LasHeader(point_format=6, version="1.4")
    header.offsets = [x_min, y_min, 0.0]
    header.scales = [SCALE, SCALE, SCALE]
    header.add_crs(rasterio.crs.CRS.from_string(GRID_CRS))
    las = laspy.LasData(header)
    las.X = raw_x[inside]
    las.Y = raw_y[inside]
    las.Z = raw_z[inside]
    las.classification = points["classification"][keep][inside]
    las.return_number = points["return_number"][keep][inside]
    las.write(path)
    print(f"thinned to {np.count_nonzero(inside) / area:.1f} points/m², {np.count_nonzero(inside)} points")


def write_buildings(window, path):
    """Save the footprints touching the window plus margin, with only id and damage status."""
    raw = gpd.read_file(BUILDING_FILE).to_crs(GRID_CRS)
    margin_box = box(window[0] - MARGIN, window[1] - MARGIN, window[2] + MARGIN, window[3] + MARGIN)
    near = raw[raw.geometry.intersects(margin_box)]
    near[BUILDING_FIELDS + ["geometry"]].to_file(path, driver="GeoJSON")
    print(f"{len(near)} footprints saved")


def write_perimeter(window, path):
    """Save the Old Trails perimeter clipped to the window, with only the fields read_fires uses."""
    raw = gpd.read_file(PERIMETER_FILE).to_crs(GRID_CRS)
    old_trails = raw[raw["attr_IncidentName"] == FIRE.upper()].copy()
    window_box = box(window[0], window[1], window[2], window[3])
    old_trails["geometry"] = old_trails.geometry.make_valid().intersection(window_box)
    old_trails[PERIMETER_FIELDS + ["geometry"]].to_file(path, driver="GeoJSON")


def write_band(href, grid, path):
    """Cut one band to the grid and save it with its raw values and data type."""
    values = read_band(href, grid)
    transform = rasterio.transform.from_origin(grid.x_min, grid.y_max, grid.cell, grid.cell)
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        height=grid.n_rows,
        width=grid.n_cols,
        count=1,
        dtype=values.dtype,
        crs=GRID_CRS,
        transform=transform,
        compress="deflate",
    ) as dataset:
        dataset.write(values, 1)


def main():
    os.makedirs(OUT_FOLDER, exist_ok=True)

    # Find the window
    fires = read_fires(PERIMETER_FILE)
    perimeter = fires.geometry[fires["fire"] == FIRE].iloc[0]
    buildings = label_fires(read_buildings(BUILDING_FILE), fires)
    in_fire = buildings[buildings["fire"] == FIRE]
    window = find_window(perimeter, in_fire)
    print("window", window)

    # Count the buildings whose centroid is in the window
    centroids = in_fire.geometry.centroid
    inside = (centroids.x >= window[0]) & (centroids.x < window[2]) & (centroids.y > window[1]) & (centroids.y <= window[3])
    print(in_fire[inside.values]["damage"].value_counts().to_dict())

    # Lidar, footprints, perimeter
    write_points(window, os.path.join(OUT_FOLDER, "points.laz"))
    write_buildings(window, os.path.join(OUT_FOLDER, "buildings.geojson"))
    write_perimeter(window, os.path.join(OUT_FOLDER, "perimeter.geojson"))

    # The six band cut-outs on the window's 20 m grid
    grid = grid_from_bounds(window)
    for when, scene_id in [("pre", SCENE_PRE), ("post", SCENE_POST)]:
        item = get_item(scene_id, CACHE_DIR)
        for band in BANDS:
            file_name = when + "_" + band + ".tif"
            write_band(asset_href(item, band), grid, os.path.join(OUT_FOLDER, file_name))

    # Report the size of each file
    for name in sorted(os.listdir(OUT_FOLDER)):
        size = os.path.getsize(os.path.join(OUT_FOLDER, name))
        print(f"{name}: {size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
