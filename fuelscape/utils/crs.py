"""Reproject coordinates and bounds between coordinate systems.

CRS values are strings such as "EPSG:32611". Inside the package everything is
UTM zone 11N; conversion happens only at the edges, with these functions.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import pyproj


def reproject_xy(x, y, src, dst):
    """Return arrays (x, y) moved from the src crs to the dst crs.

    Takes arrays x and y in the src crs, and the two crs strings.
    """
    transformer = pyproj.Transformer.from_crs(src, dst, always_xy=True)
    return transformer.transform(x, y)


def reproject_bounds(bounds, src, dst):
    """Return the bounds in the dst crs that enclose the four reprojected corners.

    Takes bounds (x_min, y_min, x_max, y_max) in the src crs, and the two crs
    strings.
    """
    x_min, y_min, x_max, y_max = bounds
    corner_x = [x_min, x_min, x_max, x_max]
    corner_y = [y_min, y_max, y_min, y_max]

    # Reproject the four corners, then take the box around them
    new_x, new_y = reproject_xy(corner_x, corner_y, src, dst)
    return (min(new_x), min(new_y), max(new_x), max(new_y))
