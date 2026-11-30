"""Tests for fuelscape.analysis.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import box

from fuelscape.analysis import (
    building_result, building_table, cell_result, cell_table, cross_fire_auc,
    cross_fire_r2, rank_correlations,
)
from fuelscape.utils.grid import GRID_CRS, grid_from_bounds

ROWS_PER_FIRE = 300


def make_grid():
    """Return a 4 by 4 grid of 20 m cells with its upper-left corner at (1000, 2080)."""
    return grid_from_bounds((1000.0, 2000.0, 1080.0, 2080.0))


def make_three_fire_table(rng):
    """Return a made-up table of three fires with driver, noise and signal columns.

    The signal is the driver plus a little noise; the outcomes are made from it.
    """
    fire = np.repeat(["A", "B", "C"], ROWS_PER_FIRE)
    driver = rng.normal(size=3 * ROWS_PER_FIRE)
    noise = rng.normal(size=3 * ROWS_PER_FIRE)
    signal = driver + 0.3 * rng.normal(size=3 * ROWS_PER_FIRE)
    return pd.DataFrame({"fire": fire, "driver": driver, "noise": noise, "signal": signal})


def make_correlations(values):
    """Return a table like rank_correlations gives, for fires A, B and C.

    Takes a dictionary of predictor -> list of its three correlations (A, B, C).
    """
    rows = []
    for predictor in values:
        for fire, correlation in zip(["A", "B", "C"], values[predictor]):
            rows.append({"fire": fire, "predictor": predictor, "correlation": correlation, "n": 100})
    return pd.DataFrame(rows)


def make_auc_table(spacing_auc, fuel_auc, fuel_and_spacing_auc):
    """Return a building cross-fire table for fires A, B and C from each model's three AUCs."""
    rows = []
    models = {"spacing": spacing_auc, "fuel": fuel_auc, "fuel_and_spacing": fuel_and_spacing_auc}
    for model_name in models:
        for fire, auc in zip(["A", "B", "C"], models[model_name]):
            rows.append({"held_out": fire, "n_train": 200, "n_test": 100, "auc": auc, "model": model_name})
    return pd.DataFrame(rows)


def test_cell_table_keeps_cells_inside_the_fire():
    grid = make_grid()

    # The fire covers the top two rows (rows 0-1, y from 2040 to 2080) and
    # columns 2-3 (x from 1040 to 1080). Cell id is row * n_cols + col, with
    # n_cols = 4, so the fire holds ids 0*4+2, 0*4+3, 1*4+2, 1*4+3 = 2, 3, 6, 7.
    # A north/south flip would give rows 2-3 and ids 10, 11, 14, 15 instead.
    fires = gpd.GeoDataFrame(
        {"fire": ["Test"]}, geometry=[box(1040.0, 2040.0, 1080.0, 2080.0)], crs=GRID_CRS
    )

    # Cell 7 (row 1, col 3) has no dNBR value and cell 3 (row 0, col 3) is left out
    dnbr = np.arange(16, dtype=np.float32).reshape(4, 4)
    dnbr[1, 3] = np.nan
    slope = 100.0 + np.arange(16, dtype=np.float32).reshape(4, 4)
    exclude = np.zeros((4, 4), dtype=bool)
    exclude[0, 3] = True

    table = cell_table({"dnbr": dnbr, "slope": slope}, grid, fires, exclude)

    assert list(table.columns) == ["cell_id", "fire", "dnbr", "slope"]
    assert list(table["cell_id"]) == [2, 6]
    assert list(table["fire"]) == ["Test", "Test"]
    assert list(table["dnbr"]) == [2.0, 6.0]
    assert list(table["slope"]) == [102.0, 106.0]


def test_building_table_drops_outside_buildings_and_codes_damage():
    grid = make_grid()
    slope = np.arange(16, dtype=np.float32).reshape(4, 4)

    # 10 m footprints centered in cells (row 0, col 0), (1, 2), (3, 3), (2, 1)
    footprints = [
        box(1005.0, 2065.0, 1015.0, 2075.0),
        box(1045.0, 2045.0, 1055.0, 2055.0),
        box(1065.0, 2005.0, 1075.0, 2015.0),
        box(1025.0, 2025.0, 1035.0, 2035.0),
    ]
    buildings = gpd.GeoDataFrame(
        {
            "building_id": [1, 2, 3, 4],
            "damage": ["destroyed", "undamaged", "major", "destroyed"],
            "fire": ["Test", "Test", "Test", ""],
        },
        geometry=footprints,
        crs=GRID_CRS,
    )
    rings = pd.DataFrame({"building_id": [3, 2, 1, 4], "canopy_cover_0_10": [0.3, 0.2, 0.1, 0.4]})
    spacing_table = pd.DataFrame(
        {"building_id": [2, 1, 3, 4], "nearest_distance": [20.0, 10.0, 30.0, 40.0], "count_30m": [2, 1, 3, 4]}
    )

    table = building_table(buildings, rings, spacing_table, slope, grid)

    expected_columns = [
        "building_id", "fire", "damage", "destroyed", "slope",
        "nearest_distance", "count_30m", "canopy_cover_0_10",
    ]
    assert list(table.columns) == expected_columns

    # Building 4 is outside every fire
    assert list(table["building_id"]) == [1, 2, 3]

    # Destroyed is 1, undamaged is 0, major is NaN
    assert table["destroyed"].iloc[0] == 1.0
    assert table["destroyed"].iloc[1] == 0.0
    assert np.isnan(table["destroyed"].iloc[2])

    # Slope at cells (0, 0), (1, 2), (3, 3) is 0, 6, 15
    assert list(table["slope"]) == [0.0, 6.0, 15.0]

    # Spacing and rings are matched by building id
    assert list(table["nearest_distance"]) == [10.0, 20.0, 30.0]
    assert np.allclose(table["canopy_cover_0_10"], [0.1, 0.2, 0.3])


def test_rank_correlations_rising_and_falling():
    outcome = np.arange(10.0)
    table = pd.DataFrame({
        "fire": ["A"] * 5 + ["B"] * 5,
        "rising": outcome ** 2,
        "falling": -outcome,
        "dnbr": outcome,
    })

    # One missing value in fire B
    table.loc[9, "rising"] = np.nan

    result = rank_correlations(table, ["rising", "falling"], "dnbr")

    assert list(result.columns) == ["fire", "predictor", "correlation", "n"]
    assert list(result["fire"]) == ["A", "A", "B", "B"]
    assert list(result["predictor"]) == ["rising", "falling", "rising", "falling"]
    assert np.allclose(result["correlation"], [1.0, -1.0, 1.0, -1.0])
    assert list(result["n"]) == [5, 5, 4, 5]


def test_cross_fire_r2_driver_scores_high_and_shuffled_near_zero():
    rng = np.random.default_rng(0)
    table = make_three_fire_table(rng)
    table["dnbr"] = 2.0 * table["signal"]

    result = cross_fire_r2(table, ["driver", "noise"], "dnbr")
    assert list(result.columns) == ["held_out", "n_train", "n_test", "r2"]
    assert list(result["held_out"]) == ["A", "B", "C"]
    assert np.all(result["r2"] > 0.8)

    # Shuffling the outcome removes the link to the predictors
    table["dnbr"] = rng.permutation(table["dnbr"].values)
    shuffled = cross_fire_r2(table, ["driver", "noise"], "dnbr")
    assert np.all(shuffled["r2"] < 0.05)


def test_cross_fire_auc_driver_scores_high_and_shuffled_near_chance():
    rng = np.random.default_rng(0)
    table = make_three_fire_table(rng)
    table["destroyed"] = (table["signal"] > 0).astype(float)

    result = cross_fire_auc(table, ["driver", "noise"], "destroyed")
    assert list(result.columns) == ["held_out", "n_train", "n_test", "auc"]
    assert list(result["held_out"]) == ["A", "B", "C"]
    assert np.all(result["auc"] > 0.9)

    # Shuffling the outcome removes the link to the predictors
    table["destroyed"] = rng.permutation(table["destroyed"].values)
    shuffled = cross_fire_auc(table, ["driver", "noise"], "destroyed")
    assert np.all(np.abs(shuffled["auc"] - 0.5) < 0.1)


def test_cross_fire_drops_rows_with_nan():
    rng = np.random.default_rng(0)

    # Ten rows per fire, half destroyed
    table = pd.DataFrame({
        "fire": np.repeat(["A", "B", "C"], 10),
        "driver": rng.normal(size=30),
        "destroyed": np.tile([0.0, 1.0], 15),
    })

    # One missing predictor in fire A, two missing outcomes in fire B
    table.loc[0, "driver"] = np.nan
    table.loc[10, "destroyed"] = np.nan
    table.loc[11, "destroyed"] = np.nan

    # Fires A, B, C keep 9, 8, and 10 rows
    r2_result = cross_fire_r2(table, ["driver"], "destroyed")
    auc_result = cross_fire_auc(table, ["driver"], "destroyed")
    for result in [r2_result, auc_result]:
        assert list(result["n_test"]) == [9, 8, 10]
        assert list(result["n_train"]) == [18, 19, 17]


def test_cell_result_supported():
    # Canopy height is at least 0.2 with one sign in all three fires
    correlations = make_correlations({
        "canopy_height": [0.30, 0.25, 0.22],
        "canopy_cover": [0.05, -0.15, 0.02],
    })
    weakest, same_sign, largest, result = cell_result(correlations, ["canopy_height", "canopy_cover"])

    assert result == "supported"
    assert list(weakest) == ["canopy_height", "canopy_cover"]
    assert np.isclose(weakest["canopy_height"], 0.22)
    assert np.isclose(weakest["canopy_cover"], 0.02)
    assert same_sign["canopy_height"]
    assert not same_sign["canopy_cover"]
    assert np.isclose(largest["canopy_height"], 0.30)
    assert np.isclose(largest["canopy_cover"], 0.15)


def test_cell_result_not_supported():
    # No judged metric reaches 0.1 in any fire; slope is strong but not judged
    correlations = make_correlations({
        "canopy_height": [0.05, -0.08, 0.09],
        "canopy_cover": [-0.02, -0.04, -0.06],
        "slope": [0.5, 0.5, 0.5],
    })
    weakest, same_sign, largest, result = cell_result(correlations, ["canopy_height", "canopy_cover"])

    assert result == "not supported"
    assert np.isclose(weakest["canopy_height"], 0.05)
    assert np.isclose(weakest["canopy_cover"], -0.02)
    assert np.isclose(largest["canopy_height"], 0.09)
    assert np.isclose(largest["canopy_cover"], 0.06)


def test_cell_result_mixed_when_strong_metric_changes_sign():
    # Canopy height is strong in every fire but changes sign, so it is not support;
    # canopy cover keeps its sign but stays below 0.2
    correlations = make_correlations({
        "canopy_height": [0.40, -0.30, 0.35],
        "canopy_cover": [0.15, 0.12, 0.18],
    })
    weakest, same_sign, largest, result = cell_result(correlations, ["canopy_height", "canopy_cover"])

    assert result == "mixed"
    assert np.isclose(weakest["canopy_height"], -0.30)
    assert np.isclose(weakest["canopy_cover"], 0.12)
    assert not same_sign["canopy_height"]
    assert same_sign["canopy_cover"]
    assert np.isclose(largest["canopy_height"], 0.40)


def test_building_result_supported():
    # Mean AUC: spacing 0.62, fuel 0.60, fuel and spacing 0.67, a gain of 0.05
    cross_fire = make_auc_table([0.60, 0.62, 0.64], [0.58, 0.60, 0.62], [0.66, 0.67, 0.68])
    mean_auc, gain, result = building_result(cross_fire)

    assert result == "supported"
    assert list(mean_auc) == ["spacing", "fuel", "fuel_and_spacing"]
    assert np.isclose(mean_auc["spacing"], 0.62)
    assert np.isclose(mean_auc["fuel"], 0.60)
    assert np.isclose(mean_auc["fuel_and_spacing"], 0.67)
    assert np.isclose(gain, 0.05)


def test_building_result_not_supported_when_gain_is_negative():
    # Mean AUC: spacing 0.62, fuel and spacing 0.60, a gain of -0.02
    cross_fire = make_auc_table([0.60, 0.62, 0.64], [0.50, 0.50, 0.50], [0.58, 0.60, 0.62])
    mean_auc, gain, result = building_result(cross_fire)

    assert result == "not supported"
    assert np.isclose(gain, -0.02)


def test_building_result_mixed():
    # Mean AUC: spacing 0.62, fuel and spacing 0.64, a gain of 0.02
    cross_fire = make_auc_table([0.60, 0.62, 0.64], [0.50, 0.50, 0.50], [0.63, 0.64, 0.65])
    mean_auc, gain, result = building_result(cross_fire)

    assert result == "mixed"
    assert np.isclose(gain, 0.02)
