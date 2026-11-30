"""Optical subpackage: read Sentinel-2 scenes and compute burn severity.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

from fuelscape.optical.indices import SEVERITY_NAMES, dnbr, nbr, severity_class
from fuelscape.optical.scene import clear_mask, read_band, read_reflectance, water_mask
from fuelscape.optical.stac import asset_href, get_item

# The same names, one row per import statement above
__all__ = [
    "SEVERITY_NAMES", "dnbr", "nbr", "severity_class",
    "clear_mask", "read_band", "read_reflectance", "water_mask",
    "asset_href", "get_item",
]
