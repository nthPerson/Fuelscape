"""Save layers with their maps, and tables, into an output folder.

Layers go to layers/, their maps to figures/ and tables to tables/.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import os

from fuelscape.utils.plotting import plot_layer
from fuelscape.utils.raster import write_layer

LAYER_UNITS = {
    "canopy_height": "m",
    "canopy_cover": "share of first returns, 0-1",
    "canopy_base_height": "m",
    "ladder_fuel_density": "share of returns, 0-1",
    "understory_density": "share of returns, 0-1",
    "elevation": "m",
    "slope": "degrees",
    "aspect": "degrees clockwise from north",
    "lidar_year": "year",
    "dnbr": "unitless",
    "severity": "class 0-4",
    "water": "1 water, 0 other",
}

# One-hue light-to-dark colormaps, so more is darker and color-blind readers
# can read them; aspect is a direction, so it needs a circular colormap
LAYER_COLORMAPS = {
    "canopy_height": "Greens",
    "canopy_cover": "Greens",
    "canopy_base_height": "Greens",
    "ladder_fuel_density": "Greens",
    "understory_density": "Greens",
    "elevation": "Greys",
    "slope": "Greys",
    "aspect": "twilight",
    "lidar_year": "Greys",
    "dnbr": "Reds",
    "severity": "Reds",
    "water": "Blues",
}


def save_layer(out_dir, name, array, grid, date, fires):
    """Write one layer as a GeoTIFF in out_dir/layers and draw its map in out_dir/figures.

    Takes the output folder, the layer's name (a key of LAYER_UNITS), the
    2-D array on the Grid, the date (a string) and the fire table, whose
    perimeters are drawn on the map. The units and colormap come from the name.
    """
    units = LAYER_UNITS[name]
    write_layer(os.path.join(out_dir, "layers", name + ".tif"), array, grid, name, units, date)
    title = f"{name} ({units}), {date}"
    map_path = os.path.join(out_dir, "figures", name + ".png")
    plot_layer(array, grid, title, LAYER_COLORMAPS[name], fires, map_path)


def save_table(out_dir, name, table):
    """Write a table as out_dir/tables/<name>.csv."""
    os.makedirs(os.path.join(out_dir, "tables"), exist_ok=True)
    table.to_csv(os.path.join(out_dir, "tables", name + ".csv"), index=False)


def save_results(out_dir, grid, fires, lidar_layers, lidar_date, image_layers, image_dates,
                 cells, building_rows, in_fire):
    """Save every layer with its map, both tables, and the buildings map in out_dir.

    Takes the output folder, the Grid, the fire table, the dictionary of lidar
    layers and their date (a string), the dictionary of image layers and their
    date (a string naming both scene dates), the cell table, the building
    table, and the buildings inside a fire to draw (with a "damage" column).
    """
    # Every layer as a GeoTIFF and a map, with the date of its group
    for name in lidar_layers:
        save_layer(out_dir, name, lidar_layers[name], grid, lidar_date, fires)
    for name in image_layers:
        save_layer(out_dir, name, image_layers[name], grid, image_dates, fires)

    # Both tables as CSV files
    save_table(out_dir, "cells", cells)
    save_table(out_dir, "buildings", building_rows)

    # Canopy height in gray, so the buildings colored by outcome stand out
    title = f"canopy_height (m) and buildings by outcome, {lidar_date}"
    map_path = os.path.join(out_dir, "figures", "canopy_height_buildings.png")
    plot_layer(lidar_layers["canopy_height"], grid, title, "Greys", fires, map_path, in_fire)
