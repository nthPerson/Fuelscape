"""Read the fire-perimeter file into a table with one row per fire.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import geopandas as gpd
import pandas as pd

from fuelscape.utils.crs import reproject_xy
from fuelscape.utils.grid import GRID_CRS

LONLAT = "EPSG:4326"
LOCAL_TIME_ZONE = "America/Los_Angeles"


def read_fires(path):
    """Read the fire perimeters into a table with one row per fire, sorted by ignition time.

    Takes the path of a fire-perimeter GeoJSON file. Returns a GeoDataFrame in
    UTM zone 11N (meters) with the columns fire (title-case name), ignition_time (local Timestamp),
    ignition_x, ignition_y (UTM meters) and geometry (perimeter).
    """
    fires = gpd.read_file(path)
    fires = fires.to_crs(GRID_CRS)

    # The Old Trails perimeter has overlapping parts that double-count area
    fires["geometry"] = fires.geometry.make_valid()

    # Name in title case, e.g. "OLD TRAILS" becomes "Old Trails"
    fires["fire"] = fires["attr_IncidentName"].str.title()

    # The source gives milliseconds since 1970 in UTC; convert to local time
    utc_time = pd.to_datetime(fires["attr_FireDiscoveryDateTime"], unit="ms", utc=True)
    fires["ignition_time"] = utc_time.dt.tz_convert(LOCAL_TIME_ZONE)

    # Ignition point: longitude and latitude to UTM meters
    x, y = reproject_xy(
        fires["attr_InitialLongitude"].values,
        fires["attr_InitialLatitude"].values,
        LONLAT,
        GRID_CRS,
    )
    fires["ignition_x"] = x
    fires["ignition_y"] = y

    columns = ["fire", "ignition_time", "ignition_x", "ignition_y", "geometry"]
    fires = fires[columns].sort_values("ignition_time")

    # Number the rows 0, 1, 2, ... in the new order
    return fires.reset_index(drop=True)
