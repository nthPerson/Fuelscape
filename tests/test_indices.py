"""Tests for fuelscape.optical.indices.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import numpy as np

from fuelscape.optical.indices import SEVERITY_NAMES, dnbr, nbr, severity_class


def test_nbr_values_and_zero_sum():
    nir = np.array([0.4, 0.2, 0.0])
    swir = np.array([0.2, 0.4, 0.0])
    result = nbr(nir, swir)
    # (0.4 - 0.2) / 0.6 = 1/3, then -1/3, then NaN where the sum is zero
    assert np.isclose(result[0], 1 / 3)
    assert np.isclose(result[1], -1 / 3)
    assert np.isnan(result[2])


def test_dnbr_is_pre_minus_post():
    result = dnbr(np.array([0.5, 0.1]), np.array([0.2, 0.3]))
    assert np.isclose(result[0], 0.3)
    assert np.isclose(result[1], -0.2)


def test_severity_class_breaks_and_nan():
    values = np.array([-0.05, 0.10, 0.20, 0.27, 0.50, 0.66, 0.90, np.nan])
    result = severity_class(values)
    assert result.dtype == np.float32
    # 0.10 sits exactly on a break and belongs to the higher class
    assert list(result[:7]) == [0, 1, 1, 2, 3, 4, 4]
    assert np.isnan(result[7])


def test_severity_names():
    assert len(SEVERITY_NAMES) == 5
