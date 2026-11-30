"""Tests for fuelscape.lidar.metrics.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import numpy as np

from fuelscape.lidar.metrics import (
    canopy_base_height, canopy_cover, canopy_height, cell_metrics, fuel_metrics,
    ladder_fuel_density, understory_density,
)
from fuelscape.utils.grid import grid_from_bounds


def test_half_first_returns_above_2m_gives_cover_half():
    # 20 first returns at 10 m and 20 at 1 m; 10 later returns at 10 m do not count
    height = np.array([10.0] * 20 + [1.0] * 20 + [10.0] * 10)
    first_return = np.array([True] * 40 + [False] * 10)
    assert canopy_cover(height, first_return) == 0.5


def test_canopy_height_is_95th_percentile_of_first_returns():
    # First returns at 1, 2, ..., 100 m; numpy's 95th percentile is 95.05
    height = np.arange(1.0, 101.0)
    first_return = np.full(100, True)
    assert np.isclose(canopy_height(height, first_return), 95.05)


def test_canopy_base_height_ignores_points_below_2m():
    # 30 ground points, 30 at 3 m and 30 at 10 m; 10th percentile above 2 m is 3 m
    height = np.array([0.0] * 30 + [3.0] * 30 + [10.0] * 30)
    assert canopy_base_height(height) == 3.0


def test_ladder_fuel_density():
    # Below 4 m: 10 at 0 m and 10 at 2 m; the 5 at 6 m are left out
    height = np.array([0.0] * 10 + [2.0] * 10 + [6.0] * 5)
    assert ladder_fuel_density(height) == 0.5


def test_understory_density():
    # Below 2 m: 15 at 0 m and 5 at 1 m; the 10 at 3 m are left out
    height = np.array([0.0] * 15 + [1.0] * 5 + [3.0] * 10)
    assert understory_density(height) == 0.25


def test_minimum_of_20_points_applies_to_each_metrics_own_group():
    # 100 first returns, but only 19 above 2 m: canopy base height uses only
    # those 19 and is NaN, while height and cover use all 100 and are numbers
    height = np.array([0.2] * 81 + [10.0] * 19)
    first_return = np.full(100, True)
    assert np.isnan(canopy_base_height(height))
    assert not np.isnan(canopy_height(height, first_return))
    assert np.isclose(canopy_cover(height, first_return), 0.19)


def test_fewer_than_20_points_gives_nan():
    height = np.full(19, 5.0)
    first_return = np.full(19, True)
    metrics = fuel_metrics(height, first_return)
    assert list(metrics.keys()) == [
        "canopy_height",
        "canopy_cover",
        "canopy_base_height",
        "ladder_fuel_density",
        "understory_density",
    ]
    for name in metrics:
        assert np.isnan(metrics[name])


def test_cell_metrics_puts_points_in_expected_cell():
    # 40 m square of 20 m cells: row 0 is north, so (30, 30) is row 0, col 1
    grid = grid_from_bounds((0.0, 0.0, 40.0, 40.0))
    x = [30.0] * 30 + [10.0] * 5 + [100.0]
    y = [30.0] * 30 + [10.0] * 5 + [100.0]
    height = [10.0] * 15 + [0.0] * 15 + [10.0] * 5 + [10.0]
    points = {
        "x": np.array(x),
        "y": np.array(y),
        "height": np.array(height),
        "return_number": np.ones(36, dtype=int),
    }

    layers = cell_metrics(points, grid)

    cover = layers["canopy_cover"]
    assert cover.shape == (2, 2)
    assert cover[0, 1] == 0.5
    # The south-west cell has only 5 points; the other two cells have none
    assert np.isnan(cover[1, 0])
    assert np.isnan(cover[0, 0])
    assert np.isnan(cover[1, 1])
