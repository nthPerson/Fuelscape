"""Burn indices from reflectance: NBR, dNBR and dNBR severity classes.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import numpy as np

# Lower edges of severity classes 1 to 4 on dNBR; see severity_class for the source
SEVERITY_BREAKS = [0.10, 0.27, 0.44, 0.66]

SEVERITY_NAMES = ["unburned", "low", "moderate-low", "moderate-high", "high"]


def nbr(nir, swir):
    """Return the Normalized Burn Ratio (nir - swir) / (nir + swir), unitless.

    Takes near-infrared and shortwave-infrared reflectance arrays. Where
    nir + swir is zero the result is NaN.
    """
    total = nir + swir
    difference = nir - swir

    # Cells where the sum is zero would divide by zero; they have no ratio
    total[total == 0] = np.nan
    return difference / total


def dnbr(nbr_pre, nbr_post):
    """Return the change in NBR across the fire, nbr_pre - nbr_post (unitless).

    Takes NBR arrays from before and after the fire.
    """
    return nbr_pre - nbr_post


def severity_class(dnbr):
    """Return a float32 array of the burn-severity class (0 to 4) of each dNBR value.

    Takes a dNBR array. The classes are 0 unburned (below 0.10),
    1 low (0.10 to below 0.27), 2 moderate-low (0.27 to below 0.44),
    3 moderate-high (0.44 to below 0.66), 4 high (0.66 and above).
    The breaks are from Key and Benson (2006), Landscape Assessment, USDA
    Forest Service RMRS-GTR-164-CD. NaN stays NaN.
    """
    # Count how many breaks each value has reached; that count is the class
    classes = np.zeros(dnbr.shape, dtype="float32")
    for edge in SEVERITY_BREAKS:
        classes[dnbr >= edge] += 1

    # Comparisons with NaN are False, so put the NaN back
    classes[np.isnan(dnbr)] = np.nan
    return classes
