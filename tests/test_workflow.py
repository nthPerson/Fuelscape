"""Tests for fuelscape.workflow: saving a tile and mosaicking it, offline.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import os

import numpy as np
import pandas as pd

import main
from fuelscape.utils.raster import read_layer
from fuelscape.workflow import LIDAR_LAYERS, TILE_LAYERS, _save_tile, write_lidar_layers


def test_save_tile_and_write_lidar_layers(tmp_path):
    out_dir = str(tmp_path)

    # Made-up layers for the test area's one 25 x 25 tile: each layer holds its
    # own number, and elevation rises 1 m per 20 m column (to the east)
    layers = {}
    for i in range(len(TILE_LAYERS)):
        layers[TILE_LAYERS[i]] = np.full((25, 25), float(i), dtype=np.float32)
    row, col = np.indices((25, 25))
    layers["elevation"] = col.astype(np.float32)
    rings = pd.DataFrame({"building_id": [1, 2], "canopy_height_0_10": [3.0, 4.0]})

    # Save it as tile 0 (the grid's only tile), then mosaic it; write_lidar_layers
    # reads only the event's perimeters
    _save_tile(out_dir, 0, layers, rings, 2022)
    event = {"perimeters": main.PERIMETER_FILE}
    write_lidar_layers(event, out_dir)

    # The mosaic of one tile is that tile
    for name in TILE_LAYERS:
        array, grid, tags = read_layer(os.path.join(out_dir, "layers", name + ".tif"))
        assert np.array_equal(array, layers[name])
    # Every lidar layer has its GeoTIFF and its map
    for name in LIDAR_LAYERS:
        assert os.path.exists(os.path.join(out_dir, "layers", name + ".tif"))
        assert os.path.exists(os.path.join(out_dir, "figures", name + ".png"))

    # A 1 m rise over 20 m everywhere, and the lidar year as the date
    slope, grid, tags = read_layer(os.path.join(out_dir, "layers", "slope.tif"))
    expected_slope = np.degrees(np.arctan(1 / 20))
    assert np.all(np.isclose(slope, expected_slope))
    assert tags["date"] == "2022"

    saved_rings = pd.read_csv(os.path.join(out_dir, "tables", "rings.csv"))
    assert list(saved_rings["building_id"]) == [1, 2]
