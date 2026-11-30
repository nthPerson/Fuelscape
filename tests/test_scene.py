"""Tests for fuelscape.optical.scene.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import os

import numpy as np
import rasterio
import rasterio.transform

from fuelscape.optical.scene import clear_mask, read_band, read_reflectance, water_mask
from fuelscape.utils.grid import grid_from_bounds


def make_values():
    """Return a 6 x 5 array of the numbers 1, 2, 3, ... counted along each row."""
    return np.arange(1, 31, dtype=np.uint16).reshape(6, 5)


def write_test_image(path, values):
    """Write values (6 x 5) as an image of 20 m pixels, upper-left corner (1000, 2120)."""
    transform = rasterio.transform.from_origin(1000.0, 2120.0, 20.0, 20.0)
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        height=6,
        width=5,
        count=1,
        dtype="uint16",
        crs="EPSG:32611",
        transform=transform,
    ) as dataset:
        dataset.write(values, 1)


def test_read_band_window(tmp_path):
    path = os.path.join(str(tmp_path), "band.tif")
    values = make_values()
    write_test_image(path, values)

    # Rows 1 to 2 and columns 2 to 4 of the image: x 1040 to 1100, y 2060 to 2100
    grid = grid_from_bounds((1040.0, 2060.0, 1100.0, 2100.0))
    window = read_band(path, grid)
    assert window.shape == (2, 3)
    assert np.array_equal(window, values[1:3, 2:5])


def test_read_reflectance(tmp_path):
    path = os.path.join(str(tmp_path), "band.tif")
    values = make_values()

    # Make the top-left pixel 0 (no data)
    values[0, 0] = 0
    write_test_image(path, values)

    grid = grid_from_bounds((1000.0, 2080.0, 1100.0, 2120.0))
    reflectance = read_reflectance(path, grid)
    assert reflectance.shape == (2, 5)
    assert reflectance.dtype == np.float32
    assert np.isnan(reflectance[0, 0])
    # Raw 2 gives 2 * 0.0001, and raw 6 (row 1, column 0) gives 6 * 0.0001
    assert np.isclose(reflectance[0, 1], 0.0002)
    assert np.isclose(reflectance[1, 0], 0.0006)


def test_clear_mask():
    scl = np.array([0, 1, 3, 4, 5, 6, 7, 8, 9, 10, 11])
    expected = np.array([False, False, True, True, True, True, True, False, False, False, True])
    assert np.array_equal(clear_mask(scl), expected)


def test_water_mask():
    scl = np.array([[4, 6], [6, 8]])
    assert np.array_equal(water_mask(scl), np.array([[False, True], [True, False]]))
