"""Tests for fuelscape.fires.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import json
import os

import numpy as np

from fuelscape.fires import read_fires


def make_fire(name, milliseconds, lon, lat, size):
    """A made-up fire: a square of side size degrees with its corner at lon, lat."""
    ring = [[lon, lat], [lon + size, lat], [lon + size, lat + size], [lon, lat + size], [lon, lat]]
    return {
        "type": "Feature",
        "properties": {
            "attr_IncidentName": name,
            "attr_FireDiscoveryDateTime": milliseconds,
            "attr_InitialLatitude": lat,
            "attr_InitialLongitude": lon,
        },
        "geometry": {"type": "Polygon", "coordinates": [ring]},
    }


def test_read_fires(tmp_path):
    # 2026-08-01 22:00 UTC is 15:00 in Los Angeles (UTC-7); the first fire is
    # listed second in the file so the sort has work to do.
    later = 1785621600000
    earlier = later - 3600 * 1000
    features = [
        make_fire("LATER FIRE", later, -117.5, 47.5, 0.01),
        make_fire("EARLIER FIRE", earlier, -117.4, 47.4, 0.01),
    ]
    path = os.path.join(str(tmp_path), "fires.geojson")
    with open(path, "w") as file:
        json.dump({"type": "FeatureCollection", "features": features}, file)

    fires = read_fires(path)

    assert list(fires.columns) == ["fire", "ignition_time", "ignition_x", "ignition_y", "geometry"]
    assert list(fires["fire"]) == ["Earlier Fire", "Later Fire"]
    assert str(fires["ignition_time"].iloc[1].tz) == "America/Los_Angeles"
    assert fires["ignition_time"].iloc[1].hour == 15
    assert fires["ignition_time"].iloc[0].hour == 14

    # A 0.01 degree square at 47.505 N is about 1110 m tall and 1110 * cos(47.5) m wide
    expected_area = 1110.0 * 1110.0 * np.cos(np.radians(47.505))
    assert np.isclose(fires.geometry.area.iloc[1], expected_area, rtol=0.01)
    assert fires.crs.to_epsg() == 32611
    assert 400000 < fires["ignition_x"].iloc[0] < 600000
