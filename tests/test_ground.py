"""Tests for fuelscape.lidar.ground.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import numpy as np

from fuelscape.lidar.ground import (
    ground_surface, height_above_ground, mean_elevation, slope_aspect,
)
from fuelscape.utils.grid import grid_from_bounds


def plane(x, y):
    """Elevation (meters) of a tilted plane rising toward the north-east."""
    return 500.0 + 0.04 * x + 0.03 * y


def test_heights_on_tilted_plane():
    grid = grid_from_bounds((0.0, 0.0, 20.0, 20.0), cell=1.0)

    # Ground points: four per 1 m cell, placed evenly around the cell center
    offsets = np.arange(0.25, 20.0, 0.5)
    ground_x, ground_y = np.meshgrid(offsets, offsets)
    ground_x = ground_x.ravel()
    ground_y = ground_y.ravel()
    ground_z = plane(ground_x, ground_y)

    # Three vegetation points with known heights, none at a cell center
    veg_x = np.array([2.3, 10.7, 17.1])
    veg_y = np.array([5.6, 0.4, 19.2])
    true_height = np.array([0.0, 5.0, 25.0])
    veg_z = plane(veg_x, veg_y) + true_height

    points = {
        "x": np.concatenate([ground_x, veg_x]),
        "y": np.concatenate([ground_y, veg_y]),
        "z": np.concatenate([ground_z, veg_z]),
        "classification": np.concatenate([np.full(len(ground_x), 2), np.full(3, 1)]),
    }

    ground = ground_surface(points, grid)
    height = height_above_ground(points, ground, grid)

    veg_height = height[len(ground_x):]

    # The ground surface is the plane at each cell center. A point can sit up to
    # 0.5 m from its cell center in x and in y, so the surface can be off by at
    # most 0.5 * 0.04 + 0.5 * 0.03 = 0.035 m, which is under 0.05 m.
    assert np.all(np.abs(veg_height - true_height) < 0.05)


def test_empty_cells_take_nearest_ground():
    # One row of four 1 m cells; ground points only in the first and last cell
    grid = grid_from_bounds((0.0, 0.0, 4.0, 1.0), cell=1.0)
    points = {
        "x": np.array([0.5, 0.5, 3.5]),
        "y": np.array([0.5, 0.5, 0.5]),
        "z": np.array([10.0, 12.0, 20.0]),
        "classification": np.array([2, 2, 2]),
    }
    ground = ground_surface(points, grid)
    assert ground.dtype == np.float32
    assert ground.tolist() == [[11.0, 11.0, 20.0, 20.0]]


def test_mean_elevation_averages_blocks():
    ground = np.arange(16.0).reshape(4, 4)
    elevation = mean_elevation(ground, 2)
    assert elevation.tolist() == [[2.5, 4.5], [10.5, 12.5]]


def test_slope_and_aspect_rising_north():
    # Rises 1 m per 10 m cell toward the north (row 0 is north)
    elevation = np.zeros((5, 5))
    for row in range(5):
        elevation[row, :] = 4 - row
    slope, aspect = slope_aspect(elevation, 10.0)
    assert np.all(np.isclose(slope, 5.71, atol=0.01))
    assert np.all(np.isclose(aspect, 180.0))


def test_slope_and_aspect_rising_east():
    # Rises 1 m per 10 m cell toward the east, so it faces west
    elevation = np.zeros((5, 5))
    for col in range(5):
        elevation[:, col] = col
    slope, aspect = slope_aspect(elevation, 10.0)
    assert np.all(np.isclose(slope, 5.71, atol=0.01))
    assert np.all(np.isclose(aspect, 270.0))


def test_slope_and_aspect_rising_south():
    # Rises 1 m per 10 m cell toward the south, so it faces north
    elevation = np.zeros((5, 5))
    for row in range(5):
        elevation[row, :] = row
    slope, aspect = slope_aspect(elevation, 10.0)
    assert np.all(np.isclose(slope, 5.71, atol=0.01))
    assert np.all(np.isclose(aspect, 0.0))


def test_slope_and_aspect_rising_west():
    # Rises 1 m per 10 m cell toward the west, so it faces east
    elevation = np.zeros((5, 5))
    for col in range(5):
        elevation[:, col] = 4 - col
    slope, aspect = slope_aspect(elevation, 10.0)
    assert np.all(np.isclose(slope, 5.71, atol=0.01))
    assert np.all(np.isclose(aspect, 90.0))
