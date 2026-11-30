"""Read lidar points from a cloud collection stored as Entwine Point Tiles (EPT).

A collection is an octree of LAZ files in EPSG:3857 with elevations in meters.
Its index ("hierarchy") gives the number of points in each node, keyed
"depth-x-y-z". The reader walks the index, downloads only the nodes that touch
a bounding box, and returns the points in UTM zone 11N.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import laspy
import numpy as np

from fuelscape.utils.crs import reproject_bounds, reproject_xy
from fuelscape.utils.download import fetch, fetch_json
from fuelscape.utils.grid import GRID_CRS

WEB_MERCATOR = "EPSG:3857"
ROOT_KEY = "0-0-0-0"
NOISE_CLASSES = [7, 18]
POINT_FIELDS = ["x", "y", "z", "classification", "return_number"]

# Offsets (dx, dy, dz) of the eight children of an octree node
CHILD_OFFSETS = [
    (0, 0, 0),
    (0, 0, 1),
    (0, 1, 0),
    (0, 1, 1),
    (1, 0, 0),
    (1, 0, 1),
    (1, 1, 0),
    (1, 1, 1),
]


def _node_box(cube, key):
    """Return a node's box (x_min, y_min, z_min, x_max, y_max, z_max) inside the cube.

    Takes the cube bounds (six numbers, as in ept.json) and a node key
    "d-x-y-z". The box is in the same units as the cube.
    """
    depth, x, y, z = [int(part) for part in key.split("-")]

    # Each level down halves the edge of the cube
    size = (cube[3] - cube[0]) / 2**depth
    x_min = cube[0] + x * size
    y_min = cube[1] + y * size
    z_min = cube[2] + z * size
    return (x_min, y_min, z_min, x_min + size, y_min + size, z_min + size)


def _touches(box, bounds):
    """Return True when a node box and the bounds overlap or share an edge in x and y.

    Takes a node box (six numbers) and bounds (x_min, y_min, x_max, y_max).
    """
    overlaps_x = box[0] <= bounds[2] and box[3] >= bounds[0]
    overlaps_y = box[1] <= bounds[3] and box[4] >= bounds[1]
    return overlaps_x and overlaps_y


def nodes_in_bounds(url, bounds_3857, cache_dir):
    """Return the keys ("d-x-y-z") of the nodes that hold points and touch the bounds.

    Takes a collection's ept.json address, bounds in EPSG:3857 meters, and a
    cache folder. Nodes at every depth are returned; a node touches the bounds
    when its box overlaps them in x and y.
    """
    base_url = url.replace("ept.json", "")

    # The collection's cube, as in ept.json: (x_min, y_min, z_min, x_max, y_max, z_max)
    # in EPSG:3857 meters
    info = fetch_json(url, cache_dir)
    cube = info["bounds"]

    # Point count of each node, starting with the root hierarchy file
    counts = fetch_json(base_url + "ept-hierarchy/" + ROOT_KEY + ".json", cache_dir)

    # Walk the octree with a to-do stack of node keys. For example, the root
    # node is "0-0-0-0"; its eight children are "1-0-0-0" to "1-1-1-1" (depth,
    # then the x, y, z position at that depth). A value of -1 in the index
    # means that node's own index file must be loaded.
    to_do = [ROOT_KEY]
    keys = []
    while len(to_do) > 0:
        key = to_do.pop()

        # Skip nodes that do not exist or lie outside the bounds
        if key not in counts:
            continue
        if not _touches(_node_box(cube, key), bounds_3857):
            continue

        # A count of -1 means this part of the index is in its own file
        if counts[key] == -1:
            hierarchy_url = base_url + "ept-hierarchy/" + key + ".json"
            counts.update(fetch_json(hierarchy_url, cache_dir))
        if counts[key] > 0:
            keys.append(key)

        # Add the eight children one level down
        depth, x, y, z = [int(part) for part in key.split("-")]
        for dx, dy, dz in CHILD_OFFSETS:
            to_do.append(f"{depth + 1}-{2 * x + dx}-{2 * y + dy}-{2 * z + dz}")
    return keys


def read_points(url, bounds_utm, cache_dir):
    """Return a collection's points inside the bounds, at full density and without noise.

    Takes a collection's ept.json address, bounds in UTM 11N meters, and a
    cache folder. Returns a point dictionary of numpy arrays (x, y, z,
    classification, return_number). x and y are UTM 11N meters; z is
    elevation in meters.
    """
    base_url = url.replace("ept.json", "")
    bounds_3857 = reproject_bounds(bounds_utm, GRID_CRS, WEB_MERCATOR)
    x_min, y_min, x_max, y_max = bounds_utm

    # Read each node, move it to UTM, and keep the points inside the bounds
    pieces = []
    for key in nodes_in_bounds(url, bounds_3857, cache_dir):
        path = fetch(base_url + "ept-data/" + key + ".laz", cache_dir)
        node = read_laz(path)
        node["x"], node["y"] = reproject_xy(node["x"], node["y"], WEB_MERCATOR, GRID_CRS)
        # True for points inside the bounds. The west and north edges are
        # included and the east and south edges are not, the same way grid
        # cells are counted, so a point on a shared edge belongs to one tile.
        inside_x = (node["x"] >= x_min) & (node["x"] < x_max)
        inside_y = (node["y"] > y_min) & (node["y"] <= y_max)
        inside = inside_x & inside_y
        piece = {}
        for name in POINT_FIELDS:
            piece[name] = node[name][inside]
        pieces.append(piece)

    # Some tiles lie outside a collection; then there are no points
    if len(pieces) == 0:
        points = {}
        for name in POINT_FIELDS:
            points[name] = np.array([])
        return points

    # Join the pieces into one array per field
    points = {}
    for name in POINT_FIELDS:
        points[name] = np.concatenate([piece[name] for piece in pieces])
    return points


def read_laz(path):
    """Return the points of a LAZ (or LAS) file, without noise classes 7 and 18.

    Takes the file's path. Returns a point dictionary of numpy arrays (x, y,
    z, classification, return_number) in the file's coordinates (meters).
    """
    las = laspy.read(path)

    # laspy gives its own array types; np.asarray turns each into a plain numpy array
    classification = np.asarray(las.classification)

    # True for points that are not noise
    keep = ~np.isin(classification, NOISE_CLASSES)
    return {
        "x": np.asarray(las.x)[keep],
        "y": np.asarray(las.y)[keep],
        "z": np.asarray(las.z)[keep],
        "classification": classification[keep],
        "return_number": np.asarray(las.return_number)[keep],
    }
