"""Tests for fuelscape.lidar.ept. No network is used.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import json
import os

import laspy
import numpy as np

from fuelscape.lidar.ept import _node_box, nodes_in_bounds, read_laz, read_points

# A made-up cube 8 m on a side
CUBE = (0.0, 0.0, 0.0, 8.0, 8.0, 8.0)

# A made-up collection on a host that cannot exist, so no network call can succeed
URL = "http://invalid.invalid/collection/ept.json"


def test_root_node_is_whole_cube():
    assert _node_box(CUBE, "0-0-0-0") == CUBE


def test_depth_one_node_is_east_south_low_octant():
    # x index 1 is the east half; y index 0 the south half; z index 0 the low half
    assert _node_box(CUBE, "1-1-0-0") == (4.0, 0.0, 0.0, 8.0, 4.0, 4.0)


def test_read_laz_drops_noise(tmp_path):
    # Five points in UTM; the class 7 and class 18 points are noise
    header = laspy.LasHeader(point_format=6, version="1.4")
    header.offsets = [463000.0, 5285000.0, 0.0]
    header.scales = [0.01, 0.01, 0.01]
    las = laspy.LasData(header)
    las.x = np.array([463200.0, 463201.0, 463202.0, 463203.0, 463204.0])
    las.y = np.array([5285230.0, 5285231.0, 5285232.0, 5285233.0, 5285234.0])
    las.z = np.array([700.0, 701.0, 702.0, 703.0, 704.0])
    las.classification = np.array([2, 1, 7, 1, 18])
    las.return_number = np.array([1, 1, 1, 2, 1])
    path = os.path.join(str(tmp_path), "points.laz")
    las.write(path)

    points = read_laz(path)

    assert list(points["classification"]) == [2, 1, 1]
    assert list(points["return_number"]) == [1, 1, 2]
    assert np.all(np.isclose(points["x"], [463200.0, 463201.0, 463203.0]))
    assert np.all(np.isclose(points["y"], [5285230.0, 5285231.0, 5285233.0]))
    assert np.all(np.isclose(points["z"], [700.0, 701.0, 703.0]))


def write_cached(cache_dir, url, content):
    """Save content as JSON where fetch would cache url, so no download happens."""
    os.makedirs(cache_dir, exist_ok=True)
    file_name = url.replace("://", "_").replace("/", "_")
    with open(os.path.join(cache_dir, file_name), "w") as file:
        json.dump(content, file)


def write_made_up_collection(cache_dir):
    """Write the index of a collection with the 8 m cube, using the made-up URL."""
    base_url = URL.replace("ept.json", "")
    write_cached(cache_dir, URL, {"bounds": list(CUBE)})

    # The root and three children; child 1-0-0-0 has its own hierarchy file
    root_counts = {"0-0-0-0": 100, "1-0-0-0": -1, "1-1-0-0": 50, "1-1-1-0": 40}
    write_cached(cache_dir, base_url + "ept-hierarchy/0-0-0-0.json", root_counts)
    write_cached(cache_dir, base_url + "ept-hierarchy/1-0-0-0.json", {"1-0-0-0": 30, "2-1-1-0": 20})


def test_nodes_in_bounds_walks_the_index(tmp_path):
    cache_dir = str(tmp_path)
    write_made_up_collection(cache_dir)

    # The box x 3 to 5, y 0.5 to 1.5 touches the west and east halves along
    # the south edge. Node 2-1-1-0 (x 2 to 4, y 2 to 4) lies north of it.
    keys = nodes_in_bounds(URL, (3.0, 0.5, 5.0, 1.5), cache_dir)
    assert sorted(keys) == ["0-0-0-0", "1-0-0-0", "1-1-0-0"]

    # The box x 2.5 to 3.5, y 2.5 to 3.5 also reaches 2-1-1-0, listed only in
    # the child's own hierarchy file
    keys = nodes_in_bounds(URL, (2.5, 2.5, 3.5, 3.5), cache_dir)
    assert sorted(keys) == ["0-0-0-0", "1-0-0-0", "2-1-1-0"]


def test_read_points_with_no_node_in_bounds_is_empty(tmp_path):
    cache_dir = str(tmp_path)
    write_made_up_collection(cache_dir)

    # UTM 11N coordinates in eastern Washington are millions of meters
    # away from the made-up cube in Web Mercator
    points = read_points(URL, (463000.0, 5285000.0, 463100.0, 5285100.0), cache_dir)
    assert sorted(points.keys()) == ["classification", "return_number", "x", "y", "z"]
    for name in points:
        assert len(points[name]) == 0
