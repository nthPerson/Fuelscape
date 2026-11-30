"""Tests for fuelscape.buildings.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import json
import os

import geopandas as gpd
import numpy as np
from shapely.geometry import box

from fuelscape.buildings import (
    RINGS, drop_building_points, in_ring, label_fires, read_buildings, ring_metrics,
    spacing,
)
from fuelscape.lidar.metrics import METRIC_NAMES
from fuelscape.utils.grid import GRID_CRS, grid_from_bounds

# Grid of test points: 0.2 m apart, centered in their cells, covering the
# 10 m square footprint (0 to 10 m) and 105 m beyond it on every side
POINT_STEP = 0.2
POINT_AREA = POINT_STEP * POINT_STEP


def make_building(object_id, status, lon, lat):
    """A made-up footprint: a small square in longitude and latitude."""
    size = 0.0001
    ring = [[lon, lat], [lon + size, lat], [lon + size, lat + size], [lon, lat + size], [lon, lat]]
    return {
        "type": "Feature",
        "properties": {
            "OBJECTID": object_id,
            "DamageStatus": status,
            "Site_Address": "123 Made Up Rd",
            "Parcel": "00000.0000",
        },
        "geometry": {"type": "Polygon", "coordinates": [ring]},
    }


def make_points():
    """Return x, y arrays of regularly spaced test points."""
    centers = np.arange(-105.0, 115.0, POINT_STEP) + POINT_STEP / 2
    x, y = np.meshgrid(centers, centers)
    return x.ravel(), y.ravel()


def ring_area(side, inner, outer):
    """Area (square meters) between two distances from the edge of a square."""
    # Around a square, the area within distance r is side^2 + 4 side r + pi r^2
    return 4 * side * (outer - inner) + np.pi * (outer ** 2 - inner ** 2)


def test_read_buildings(tmp_path):
    features = [
        make_building(7, "Destroyed", -117.5, 47.7),
        make_building(9, "Affected/Undamaged", -117.4, 47.7),
        make_building(12, None, -117.3, 47.7),
    ]
    path = os.path.join(str(tmp_path), "buildings.geojson")
    with open(path, "w") as file:
        json.dump({"type": "FeatureCollection", "features": features}, file)

    buildings = read_buildings(path)

    assert list(buildings.columns) == ["building_id", "damage", "geometry"]
    assert list(buildings["building_id"]) == [7, 9, 12]
    assert list(buildings["damage"]) == ["destroyed", "undamaged", "unknown"]
    assert buildings.crs.to_epsg() == 32611
    assert 400000 < buildings.geometry.centroid.x.iloc[0] < 600000


def test_label_fires():
    # Fire A covers 0 to 100 m, fire B covers 200 to 300 m (both along x)
    fires = gpd.GeoDataFrame(
        {"fire": ["A", "B"]},
        geometry=[box(0, 0, 100, 100), box(200, 0, 300, 100)],
        crs=GRID_CRS,
    )
    # Inside A; inside B; outside both; overlapping A but with its centroid outside
    footprints = [
        box(40, 40, 50, 50),
        box(240, 40, 250, 50),
        box(140, 40, 150, 50),
        box(95, 40, 115, 50),
    ]
    buildings = gpd.GeoDataFrame({"building_id": [1, 2, 3, 4]}, geometry=footprints, crs=GRID_CRS)

    labelled = label_fires(buildings, fires)

    assert list(labelled["fire"]) == ["A", "B", "", ""]
    assert "fire" not in buildings.columns


def test_spacing():
    # Three 10 m squares in a row with gaps of 5 m and 25 m
    footprints = [box(0, 0, 10, 10), box(15, 0, 25, 10), box(50, 0, 60, 10)]
    buildings = gpd.GeoDataFrame({"building_id": [1, 2, 3]}, geometry=footprints, crs=GRID_CRS)

    table = spacing(buildings, buildings)

    assert list(table.columns) == ["building_id", "nearest_distance", "count_30m"]
    assert list(table["building_id"]) == [1, 2, 3]
    assert np.allclose(table["nearest_distance"], [5.0, 5.0, 25.0])
    assert list(table["count_30m"]) == [1, 2, 1]


def test_drop_building_points():
    # A 4 x 4 grid of 1 m cells, and a small footprint inside the cell from 1 to 2 m in x and y
    grid = grid_from_bounds((0, 0, 4, 4), 1.0)
    footprints = gpd.GeoDataFrame({"building_id": [1]}, geometry=[box(1.2, 1.2, 1.8, 1.8)], crs=GRID_CRS)

    # On the footprint; in the footprint's cell but off the footprint; two in other cells
    points = {
        "x": np.array([1.5, 1.9, 3.5, 0.5]),
        "y": np.array([1.5, 1.1, 3.5, 1.5]),
        "z": np.array([10.0, 11.0, 12.0, 13.0]),
    }

    kept = drop_building_points(points, footprints, grid)

    # The whole cell touched by the footprint is dropped
    assert list(kept["x"]) == [3.5, 0.5]
    assert list(kept["z"]) == [12.0, 13.0]
    # The points given are not changed
    assert len(points["x"]) == 4


def test_in_ring_areas():
    footprint = box(0, 0, 10, 10)
    x, y = make_points()
    for inner, outer in RINGS:
        ring = in_ring(x, y, footprint, inner, outer)
        area = np.count_nonzero(ring) * POINT_AREA
        assert np.isclose(area, ring_area(10, inner, outer), rtol=0.02)


def test_in_ring_east_sector():
    footprint = box(0, 0, 10, 10)
    x, y = make_points()
    full = in_ring(x, y, footprint, 10, 30)
    east = in_ring(x, y, footprint, 10, 30, bearing=90, width=90)

    # About a quarter of the ring, all of it east of the footprint
    share = np.count_nonzero(east) / np.count_nonzero(full)
    assert np.isclose(share, 0.25, rtol=0.02)
    assert np.all(x[east] > 10)
    # every east point is also in the full ring
    assert np.all(full[east])


def test_in_ring_sector_across_north():
    footprint = box(0, 0, 10, 10)
    x, y = make_points()
    full = in_ring(x, y, footprint, 10, 30)
    north = in_ring(x, y, footprint, 10, 30, bearing=0, width=90)

    # About a quarter, all north of the footprint, on both sides of the centroid
    share = np.count_nonzero(north) / np.count_nonzero(full)
    assert np.isclose(share, 0.25, rtol=0.02)
    assert np.all(y[north] > 10)
    assert np.any(x[north] < 5)
    assert np.any(x[north] > 5)

    # A sector centered on 350 degrees with width 40 spans 330 to 10 degrees,
    # so it wraps around north. Directions are measured from the centroid (5, 5).
    wrap = in_ring(x, y, footprint, 10, 30, bearing=350, width=40)
    direction = np.degrees(np.arctan2(x[wrap] - 5, y[wrap] - 5))
    share = np.count_nonzero(wrap) / np.count_nonzero(full)
    assert np.isclose(share, 40 / 360, rtol=0.1)
    assert np.all((direction >= -30) & (direction <= 10))
    assert np.any(direction < 0)
    assert np.any(direction > 0)

    # 350, -10 and 710 degrees are the same direction
    minus_ten = in_ring(x, y, footprint, 10, 30, bearing=-10, width=40)
    seven_ten = in_ring(x, y, footprint, 10, 30, bearing=710, width=40)
    assert np.all(wrap == minus_ten)
    assert np.all(wrap == seven_ten)


def test_ring_metrics():
    footprint = box(0, 0, 10, 10)
    buildings = gpd.GeoDataFrame({"building_id": [42]}, geometry=[footprint], crs=GRID_CRS)

    # 0-10 m ring: 40 first returns 5 m east of the footprint, half at 5 m height
    # 10-30 m ring: 30 first returns 15 m east, all at 3 m
    # 30-100 m ring: 25 first returns 50 m east, 15 at 6 m and 10 at 1 m
    # Far away: 50 points that no ring should see
    x = np.array([15.0] * 40 + [25.0] * 30 + [60.0] * 25 + [500.0] * 50)
    y = np.full(145, 5.0)
    height = np.array([5.0] * 20 + [0.1] * 20 + [3.0] * 30 + [6.0] * 15 + [1.0] * 10 + [20.0] * 50)
    points = {"x": x, "y": y, "height": height, "return_number": np.ones(145, dtype=int)}

    table = ring_metrics(points, buildings, RINGS)

    expected_columns = ["building_id"]
    for inner, outer in RINGS:
        for name in METRIC_NAMES:
            expected_columns.append(f"{name}_{inner}_{outer}")
    assert list(table.columns) == expected_columns
    assert list(table["building_id"]) == [42]
    assert table["canopy_cover_0_10"].iloc[0] == 0.5
    assert table["canopy_height_10_30"].iloc[0] == 3.0
    # 15 of the 25 first returns in the outer ring are above 2 m
    assert np.isclose(table["canopy_cover_30_100"].iloc[0], 15 / 25)
