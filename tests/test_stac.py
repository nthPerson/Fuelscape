"""Tests for fuelscape.optical.stac.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

from fuelscape.optical.stac import asset_href


def test_asset_href():
    item = {
        "assets": {
            "nir08": {"href": "https://example.com/B08.tif"},
            "scl": {"href": "https://example.com/SCL.tif"},
        }
    }
    assert asset_href(item, "nir08") == "https://example.com/B08.tif"
    assert asset_href(item, "scl") == "https://example.com/SCL.tif"
