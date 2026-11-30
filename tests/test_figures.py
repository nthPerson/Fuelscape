"""Tests for fuelscape.figures.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import os

import numpy as np
import pandas as pd

from fuelscape.figures import plot_auc, plot_metric_by_severity


def test_plot_metric_by_severity(tmp_path):
    # Classes 0, 1 and 4 have cells, one with no canopy height; classes 2 and 3 have none
    cells = pd.DataFrame({
        "fire": ["A"] * 4 + ["B"] * 4,
        "canopy_height": [2.0, 3.0, 5.0, np.nan, 8.0, 12.0, 15.0, 20.0],
        "severity": [0.0, 0.0, 1.0, 1.0, 1.0, 4.0, 4.0, 4.0],
    })
    path = os.path.join(str(tmp_path), "figures", "severity.png")
    plot_metric_by_severity(cells, "canopy_height", "Test title", path)
    assert os.path.getsize(path) > 0


def test_plot_auc(tmp_path):
    cross_fire = pd.DataFrame({
        "model": ["spacing"] * 3 + ["fuel"] * 3 + ["fuel_and_spacing"] * 3,
        "held_out": ["A", "B", "C"] * 3,
        "n_train": [200] * 9,
        "n_test": [100] * 9,
        "auc": [0.60, 0.62, 0.64, 0.55, 0.58, 0.61, 0.66, 0.67, 0.68],
    })
    path = os.path.join(str(tmp_path), "figures", "auc.png")
    plot_auc(cross_fire, "Test title", path)
    assert os.path.getsize(path) > 0
