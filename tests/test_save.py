"""Tests for fuelscape.utils.save.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import os

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import box

from fuelscape.utils.grid import grid_from_bounds
from fuelscape.utils.raster import read_layer
from fuelscape.utils.save import save_layer, save_results, save_table


def make_inputs():
    """Return a 10 by 10 cell grid (200 m square), one fire and two buildings."""
    grid = grid_from_bounds((500000, 5000000, 500200, 5000200))
    fires = gpd.GeoDataFrame(geometry=[box(500040, 5000040, 500160, 5000160)], crs=grid.crs)
    buildings = gpd.GeoDataFrame(
        {"damage": ["destroyed", "undamaged"]},
        geometry=[box(500060, 5000060, 500080, 5000080), box(500100, 5000100, 500120, 5000120)],
        crs=grid.crs,
    )
    return grid, fires, buildings


def test_save_layer(tmp_path):
    out_dir = str(tmp_path)
    grid, fires, buildings = make_inputs()
    array = np.full((10, 10), 12.5, dtype=np.float32)
    array[0, 0] = np.nan
    save_layer(out_dir, "canopy_height", array, grid, "2022", fires)

    # The GeoTIFF holds the layer, with its name, units and date as tags
    saved, saved_grid, tags = read_layer(os.path.join(out_dir, "layers", "canopy_height.tif"))
    assert np.array_equal(saved, array, equal_nan=True)
    assert tags == {"name": "canopy_height", "units": "m", "date": "2022"}

    # The layer's map
    assert os.path.getsize(os.path.join(out_dir, "figures", "canopy_height.png")) > 0


def test_save_table(tmp_path):
    out_dir = str(tmp_path)
    table = pd.DataFrame({"cell_id": [1, 2, 3], "dnbr": [0.1, 0.25, -0.05]})
    save_table(out_dir, "cells", table)

    saved = pd.read_csv(os.path.join(out_dir, "tables", "cells.csv"))
    assert saved.equals(table)


def test_save_results(tmp_path):
    out_dir = str(tmp_path)
    grid, fires, buildings = make_inputs()

    # Two lidar layers and two image layers, each holding one number
    lidar_layers = {"canopy_height": np.full((10, 10), 20.0), "slope": np.full((10, 10), 5.0)}
    image_layers = {"dnbr": np.full((10, 10), 0.5), "water": np.zeros((10, 10), dtype=bool)}
    image_dates = "2026-07-27 to 2026-09-20"
    cells = pd.DataFrame({"cell_id": [1, 2], "dnbr": [0.5, 0.5]})
    building_rows = pd.DataFrame({"building_id": [1, 2], "destroyed": [1, 0]})
    save_results(out_dir, grid, fires, lidar_layers, "2022", image_layers, image_dates,
                 cells, building_rows, buildings)

    # Every layer has its GeoTIFF, with the date of its group, and its map
    for name in lidar_layers:
        array, saved_grid, tags = read_layer(os.path.join(out_dir, "layers", name + ".tif"))
        assert np.array_equal(array, lidar_layers[name])
        assert tags["date"] == "2022"
        assert os.path.exists(os.path.join(out_dir, "figures", name + ".png"))
    for name in image_layers:
        array, saved_grid, tags = read_layer(os.path.join(out_dir, "layers", name + ".tif"))
        assert np.array_equal(array, image_layers[name])
        assert tags["date"] == image_dates
        assert os.path.exists(os.path.join(out_dir, "figures", name + ".png"))

    # Both tables, and the map of the buildings
    assert os.path.exists(os.path.join(out_dir, "tables", "cells.csv"))
    assert os.path.exists(os.path.join(out_dir, "tables", "buildings.csv"))
    assert os.path.getsize(os.path.join(out_dir, "figures", "canopy_height_buildings.png")) > 0
