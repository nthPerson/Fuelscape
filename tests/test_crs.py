"""Tests for fuelscape.utils.crs.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import numpy as np

from fuelscape.utils.crs import reproject_bounds, reproject_xy
from fuelscape.utils.grid import GRID_CRS

WEB_MERCATOR = "EPSG:3857"


def test_square_is_wider_in_web_mercator():
    # A 100 m square near Spokane is about 149 m wide in Web Mercator
    bounds = (468000.0, 5280000.0, 468100.0, 5280100.0)
    x_min, y_min, x_max, y_max = reproject_bounds(bounds, GRID_CRS, WEB_MERCATOR)
    assert 147.0 < x_max - x_min < 151.0


def test_round_trip_within_one_centimeter():
    x = np.array([468000.0, 470000.0])
    y = np.array([5280000.0, 5285000.0])
    mercator_x, mercator_y = reproject_xy(x, y, GRID_CRS, WEB_MERCATOR)
    back_x, back_y = reproject_xy(mercator_x, mercator_y, WEB_MERCATOR, GRID_CRS)
    assert np.all(np.abs(back_x - x) < 0.01)
    assert np.all(np.abs(back_y - y) < 0.01)
