"""Building footprints: damage labels, fire labels, spacing, roof points, and fuel in rings.

The footprints come from the Spokane County structure-damage layer. Rings are
measured outward from each footprint's edge, in meters, in UTM zone 11N.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely

from fuelscape.lidar.metrics import FIRST_RETURN, METRIC_NAMES, fuel_metrics
from fuelscape.utils.grid import GRID_CRS, cell_index
from fuelscape.utils.raster import rasterize

# Source DamageStatus values and the plain words used in the package
DAMAGE_WORDS = {
    "Destroyed": "destroyed",
    "Major Damage": "major",
    "Minor Damage": "minor",
    "Affected/Undamaged": "undamaged",
}

# Neighbors closer than this count as nearby buildings (meters)
NEIGHBOR_DISTANCE = 30.0

# The project's rings around each footprint: (inner, outer) in meters
RINGS = [(0, 10), (10, 30), (30, 100)]


def read_buildings(path):
    """Read the building footprints with a plain damage word for each.

    Takes the path of the structure-damage GeoJSON file. Returns a
    GeoDataFrame in UTM zone 11N (meters) with the columns building_id
    (integer), damage (destroyed, major, minor, undamaged or unknown) and
    geometry (footprint). Address and parcel fields are dropped.
    """
    buildings = gpd.read_file(path)
    buildings = buildings.to_crs(GRID_CRS)
    buildings = buildings.rename(columns={"OBJECTID": "building_id"})

    # Plain damage words; the three footprints with no status become "unknown"
    damage = buildings["DamageStatus"].map(DAMAGE_WORDS)
    buildings["damage"] = damage.fillna("unknown")

    # Keep only these columns, so addresses and parcels do not survive
    return buildings[["building_id", "damage", "geometry"]]


def label_fires(buildings, fires):
    """Return a copy of the buildings with a fire column naming the fire each is in.

    Takes the buildings and the fire table from read_fires. The fire column
    holds the fire's name where the footprint's centroid is inside that
    fire's perimeter, and "" elsewhere.
    """
    labelled = buildings.copy()
    labelled["fire"] = ""
    centroids = buildings.geometry.centroid

    # Give each building inside a perimeter that fire's name
    for fire, perimeter in zip(fires["fire"], fires.geometry):
        labelled.loc[centroids.within(perimeter), "fire"] = fire
    return labelled


def spacing(buildings, all_buildings):
    """Return each building's distance to its nearest neighbor and its number of neighbors.

    Takes the buildings to measure and all footprints to measure against.
    Returns a DataFrame with building_id, nearest_distance (edge-to-edge
    meters to the nearest other footprint) and count_30m (other footprints
    within 30 m).
    """
    all_ids = all_buildings["building_id"].values
    rows = []
    for i in range(len(buildings)):
        building_id = buildings["building_id"].iloc[i]
        footprint = buildings.geometry.iloc[i]

        # Edge-to-edge distance to every footprint, leaving out this building
        distance = all_buildings.geometry.distance(footprint).values
        others = distance[all_ids != building_id]

        rows.append({
            "building_id": building_id,
            "nearest_distance": others.min(),
            "count_30m": np.count_nonzero(others <= NEIGHBOR_DISTANCE),
        })
    return pd.DataFrame(rows)


def drop_building_points(points, footprints, grid):
    """Return a copy of the points without those on a building footprint.

    Takes a point dictionary, the footprints, and a fine Grid (the 1 m grid of
    the ground surface). A point is dropped when its cell is touched by any
    footprint, so roofs do not count as canopy.
    """
    on_building = rasterize(list(footprints.geometry), grid)
    row, col = cell_index(grid, points["x"], points["y"])
    keep = ~on_building[row, col]

    kept = {}
    for name in points:
        kept[name] = points[name][keep]
    return kept


def in_ring(x, y, footprint, inner, outer, bearing=None, width=None):
    """Return True for the points in a ring around a footprint, and False elsewhere.

    Takes point coordinate arrays x, y (meters), a footprint polygon, and the
    ring's inner and outer distances (meters). A point is in the ring when it
    is outside the footprint and its distance from the footprint's edge is at
    least inner and less than outer. With a bearing and width (degrees), only
    the sector centered on bearing, width degrees wide, is kept; directions
    are measured from the footprint's centroid, clockwise from north.
    """
    # Distance of each point from the footprint (0 inside it)
    distance = shapely.distance(footprint, shapely.points(x, y))
    outside = ~shapely.contains_xy(footprint, x, y)
    ring = outside & (distance >= inner) & (distance < outer)

    # With no bearing the full ring is used
    if bearing is None:
        return ring

    # Direction of each point from the centroid, degrees clockwise from north
    centroid = footprint.centroid
    direction = np.degrees(np.arctan2(x - centroid.x, y - centroid.y))

    # Angle from the bearing to each point, from -180 to 180, so 350 and 10 are 20 apart
    offset = (direction - bearing + 180) % 360 - 180
    in_sector = (offset >= -width / 2) & (offset < width / 2)
    return ring & in_sector


def _in_box(x, y, footprint, margin):
    """Return True for the points inside a footprint's bounding box grown by a margin.

    Takes point coordinate arrays x, y, a footprint and a margin (meters). The
    box is grown by the margin on every side.
    """
    x_min, y_min, x_max, y_max = footprint.bounds
    inside_x = (x >= x_min - margin) & (x <= x_max + margin)
    inside_y = (y >= y_min - margin) & (y <= y_max + margin)
    return inside_x & inside_y


def ring_metrics(points, buildings, rings):
    """Compute the five fuel metrics in each ring around each building.

    Takes a height-normalized point dictionary, the buildings, and a list of
    (inner, outer) rings in meters. Points inside building footprints must
    already be removed.

    Returns a DataFrame with one row per building: building_id and the five
    fuel metrics for each ring, in columns named like canopy_cover_0_10.
    """
    first_return = points["return_number"] == FIRST_RETURN
    rows = []
    for i in range(len(buildings)):
        footprint = buildings.geometry.iloc[i]
        row = {"building_id": buildings["building_id"].iloc[i]}
        for inner, outer in rings:
            # Keep the points in the footprint's box grown by this ring's outer distance
            near = _in_box(points["x"], points["y"], footprint, outer)
            x = points["x"][near]
            y = points["y"][near]
            height = points["height"][near]
            first = first_return[near]

            # Keep the points in the ring and compute the five metrics
            ring = in_ring(x, y, footprint, inner, outer)
            metrics = fuel_metrics(height[ring], first[ring])
            for name in METRIC_NAMES:
                row[f"{name}_{inner}_{outer}"] = metrics[name]
        rows.append(row)
    return pd.DataFrame(rows)
