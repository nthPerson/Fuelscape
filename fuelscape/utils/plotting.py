"""Map a layer on the grid with fire outlines and, optionally, building footprints.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import os

import matplotlib.pyplot as plt

from fuelscape.utils.grid import grid_bounds

UNDAMAGED_COLOR = "#2a78d6"
DESTROYED_COLOR = "#eb6834"
NO_DATA_COLOR = "#d9d9d9"


def plot_layer(array, grid, title, cmap, fires, path, buildings=None):
    """Save a map of a 2-D layer on the grid as a PNG at path.

    The axes are UTM meters. cmap is the name of a matplotlib colormap. NaN
    cells show as light gray. Fire perimeters (a GeoDataFrame in the grid's
    CRS) are drawn as thin dark outlines. buildings is optional: if given (a
    GeoDataFrame with a "damage" column), undamaged and destroyed footprints
    are drawn filled, with a legend below the map.
    """
    # The picture covers the grid's extent, in meters
    x_min, y_min, x_max, y_max = grid_bounds(grid)

    # A figure 8 inches wide. The map takes about 6.3 inches of that, so the
    # height follows the grid's shape, plus room for the title and legend. The
    # "constrained" layout keeps the title, colorbar and legend from overlapping.
    height = 6.3 * grid.n_rows / grid.n_cols + 1.3
    fig, ax = plt.subplots(figsize=(8, height), layout="constrained")

    # NaN cells are transparent, so the gray axes background shows through
    ax.set_facecolor(NO_DATA_COLOR)
    image = ax.imshow(array, cmap=cmap, extent=(x_min, x_max, y_min, y_max))
    fig.colorbar(image, ax=ax)

    # Fire perimeters as thin dark outlines
    fires.boundary.plot(ax=ax, color="#222222", linewidth=0.8)

    # Building footprints, filled by damage status; other statuses are skipped.
    # An outline in the fill color keeps small footprints visible on a large map.
    if buildings is not None:
        undamaged = buildings[buildings["damage"] == "undamaged"]
        destroyed = buildings[buildings["damage"] == "destroyed"]
        undamaged.plot(ax=ax, color=UNDAMAGED_COLOR, edgecolor=UNDAMAGED_COLOR, linewidth=1,
                       label="undamaged")
        destroyed.plot(ax=ax, color=DESTROYED_COLOR, edgecolor=DESTROYED_COLOR, linewidth=1,
                       label="destroyed")

        # The legend goes below the map, outside it, so it covers no footprints
        fig.legend(loc="outside lower center", ncol=2)

    # Plotting a GeoDataFrame can change the view, so set it back to the grid
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(y_min, y_max)
    # Full numbers on the axes, so no "1e6" offset label crowds the corner
    ax.ticklabel_format(useOffset=False, style="plain")
    # The title is centered on the whole figure, so a long one has room
    fig.suptitle(title)
    ax.set_xlabel("UTM 11N easting (m)")
    ax.set_ylabel("UTM 11N northing (m)")

    # Save the figure, making the folder first, then close it
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
