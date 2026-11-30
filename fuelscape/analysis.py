"""Build the cell and building tables, and run the comparisons on them.

The cell table has one row per 20 m cell inside a fire perimeter; the
building table has one row per building inside a perimeter. The comparisons
are a rank correlation per fire and a cross-fire test: fit a model on two
fires and score it on the third, for each fire in turn. Each question is then
judged supported, not supported, or mixed by the thresholds below.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import numpy as np
import pandas as pd
import shapely
from scipy.stats import spearmanr
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import r2_score, roc_auc_score

from fuelscape.utils.grid import cell_id, cell_index

# Solver steps allowed for the logistic fit to converge
MAX_ITERATIONS = 5000

# Cells: supported when a fuel metric's rank correlation with dNBR is at least
# this large (absolute value) in every fire, with the same sign in every fire
CELL_SUPPORTED = 0.2
# Cells: not supported when no fuel metric reaches this absolute value in any fire
CELL_NOT_SUPPORTED = 0.1

# Buildings: supported when fuel and spacing beat spacing alone by at least
# this much mean AUC over the held-out fires
BUILDING_SUPPORTED = 0.03
# Buildings: not supported when the gain is this or less (or negative)
BUILDING_NOT_SUPPORTED = 0.01


def cell_table(layers, grid, fires, exclude):
    """Build the cell table: one row per kept cell inside a fire perimeter.

    Takes layers (name -> 2-D array on grid), the grid, the fire table, and
    a true/false array of cells to leave out. Returns a DataFrame with one
    row per cell whose center is inside a fire perimeter, is not left out,
    and has a dNBR value. Columns: cell_id, fire, then one column per layer in
    the order given (in the layers' own units).
    """
    # Row, column, and id of every cell
    row, col = np.indices((grid.n_rows, grid.n_cols))
    ids = cell_id(grid, row, col)

    # Center of every cell in meters (half a cell in from its corner)
    x = grid.x_min + (col + 0.5) * grid.cell
    y = grid.y_max - (row + 0.5) * grid.cell

    # Name of the fire whose perimeter holds each cell center; "" for none
    # object type so the array can hold names of any length
    fire_name = np.full((grid.n_rows, grid.n_cols), "", dtype=object)
    for fire, perimeter in zip(fires["fire"], fires.geometry):
        inside = shapely.contains_xy(perimeter, x, y)
        fire_name[inside] = fire

    # Keep cells inside a fire, not left out, and with a dNBR value
    in_fire = fire_name != ""
    has_dnbr = ~np.isnan(layers["dnbr"])
    keep = in_fire & ~exclude & has_dnbr

    # One column per layer, taken at the kept cells
    columns = {"cell_id": ids[keep], "fire": fire_name[keep]}
    for layer_name in layers:
        columns[layer_name] = layers[layer_name][keep]
    return pd.DataFrame(columns)


def building_table(buildings, rings, spacing_table, slope, grid):
    """Build the building table: one row per building inside a fire perimeter.

    Takes the buildings, their ring metrics and spacing (both with a
    building_id column), the slope layer (degrees), and the grid. Returns a
    DataFrame with one row per building inside a fire perimeter: building_id,
    fire, damage, destroyed (1 destroyed, 0 undamaged, NaN for other
    statuses), slope at the cell holding the footprint's centroid, then the
    spacing columns (meters, count) and the ring columns.
    """
    # Keep the buildings inside a fire perimeter
    inside = buildings[buildings["fire"] != ""]

    # Cell that holds each footprint's centroid
    centroids = inside.geometry.centroid
    row, col = cell_index(grid, centroids.x.values, centroids.y.values)

    # Destroyed is 1, undamaged is 0, and every other status is NaN
    damage = inside["damage"].values
    destroyed = np.full(len(inside), np.nan)
    destroyed[damage == "destroyed"] = 1.0
    destroyed[damage == "undamaged"] = 0.0

    table = pd.DataFrame({
        "building_id": inside["building_id"].values,
        "fire": inside["fire"].values,
        "damage": damage,
        "destroyed": destroyed,
        "slope": slope[row, col],
    })

    # Add the spacing and ring columns by building id; a building with no ring row keeps NaN
    table = table.merge(spacing_table, on="building_id", how="left")
    table = table.merge(rings, on="building_id", how="left")
    return table


def rank_correlations(table, predictors, outcome):
    """Return the Spearman correlation of each predictor with the outcome, per fire.

    Takes a table with a fire column, a list of predictor columns, and an
    outcome column. Returns a DataFrame with columns fire, predictor,
    correlation (Spearman, -1 to 1), and n (rows used). Rows where either
    value is NaN are skipped.
    """
    rows = []
    for fire in table["fire"].unique():
        fire_rows = table[table["fire"] == fire]
        for predictor in predictors:
            # Keep the rows where both values are present
            both = fire_rows[[predictor, outcome]].dropna()
            result = spearmanr(both[predictor], both[outcome])
            rows.append({
                "fire": fire,
                "predictor": predictor,
                "correlation": result.statistic,
                "n": len(both),
            })
    return pd.DataFrame(rows)


def _fire_splits(table, predictors, outcome):
    """Split the complete rows into (held_out_fire, train, test), one per fire.

    Takes a table with a fire column, a list of predictor columns, and an
    outcome column. Returns a list of (held_out_fire, train_rows, test_rows),
    one per fire: the test rows are that fire, the train rows are the other
    fires. Rows with NaN in any predictor or in the outcome are dropped first.
    """
    # Drop rows with a missing predictor or outcome
    complete = table.dropna(subset=predictors + [outcome])

    splits = []
    for fire in complete["fire"].unique():
        is_held_out = complete["fire"] == fire
        train = complete[~is_held_out]
        test = complete[is_held_out]
        splits.append((fire, train, test))
    return splits


def cross_fire_r2(table, predictors, outcome):
    """Fit least squares on all fires but one and score R² on the fire left out.

    Takes a table with a fire column, a list of predictor columns, and an
    outcome column. Fits an ordinary least squares regression on all fires
    but one and scores it by R² on the fire left out, for each fire in turn.
    Returns a DataFrame with columns held_out, n_train, n_test, and r2.
    """
    rows = []
    for held_out, train, test in _fire_splits(table, predictors, outcome):
        # Fit on the other fires, predict the held-out fire
        model = LinearRegression()
        model.fit(train[predictors], train[outcome])
        predicted = model.predict(test[predictors])

        rows.append({
            "held_out": held_out,
            "n_train": len(train),
            "n_test": len(test),
            "r2": r2_score(test[outcome], predicted),
        })
    return pd.DataFrame(rows)


def cross_fire_auc(table, predictors, outcome):
    """Fit logistic regression on all fires but one and score AUC on the fire left out.

    Takes a table with a fire column, a list of predictor columns, and a 0/1
    outcome column. Fits a logistic regression on all fires but one and
    scores it by the area under the ROC curve (0.5 is chance) on the fire
    left out, for each fire in turn. Returns a DataFrame with columns
    held_out, n_train, n_test, and auc.
    """
    rows = []
    for held_out, train, test in _fire_splits(table, predictors, outcome):
        # Fit on the other fires; C=np.inf turns off the penalty
        model = LogisticRegression(C=np.inf, max_iter=MAX_ITERATIONS)
        model.fit(train[predictors], train[outcome])

        # Predicted probability of class 1 for the held-out fire
        probability = model.predict_proba(test[predictors])[:, 1]

        rows.append({
            "held_out": held_out,
            "n_train": len(train),
            "n_test": len(test),
            "auc": roc_auc_score(test[outcome], probability),
        })
    return pd.DataFrame(rows)


def cell_result(correlations, predictors):
    """Judge the cell question; return (weakest, same_sign, largest, result).

    Takes the table from rank_correlations (columns fire, predictor,
    correlation, n) and the list of fuel metrics to judge. weakest, same_sign
    and largest are dictionaries keyed by predictor: weakest is the signed
    correlation in the fire where its absolute value is smallest, same_sign is
    True when the correlation has the same sign in every fire, and largest is
    the largest absolute correlation over the fires. result is "supported"
    when a predictor has the same sign and at least CELL_SUPPORTED in every
    fire, "not supported" when no predictor reaches CELL_NOT_SUPPORTED in any
    fire, else "mixed".

    A correlation is NaN when a fire has too few rows for it. Such a predictor
    has a NaN weakest value and same_sign False, so it cannot count as
    support; its largest value is taken over the fires that have one. In this
    project's data every predictor has a correlation in at least one fire.
    """
    weakest = {}
    same_sign = {}
    largest = {}
    any_supported = False
    any_strong = False
    for predictor in predictors:
        is_predictor = correlations["predictor"] == predictor
        values = correlations.loc[is_predictor, "correlation"].values
        sizes = np.abs(values)

        # The correlation in the fire where it is weakest, keeping its sign
        # (NaN when any fire's correlation is NaN)
        weakest[predictor] = values[np.argmin(sizes)]
        same_sign[predictor] = bool(np.all(values > 0) or np.all(values < 0))

        # The largest absolute correlation, skipping fires where it is NaN
        largest[predictor] = np.nanmax(sizes)

        # Supported: one sign, and strong enough even in its weakest fire
        if same_sign[predictor] and abs(weakest[predictor]) >= CELL_SUPPORTED:
            any_supported = True

        # Strong enough in at least one fire to rule out "not supported"
        if largest[predictor] >= CELL_NOT_SUPPORTED:
            any_strong = True

    if any_supported:
        return weakest, same_sign, largest, "supported"
    if not any_strong:
        return weakest, same_sign, largest, "not supported"
    return weakest, same_sign, largest, "mixed"


def building_result(cross_fire):
    """Judge the building question; return (mean_auc, gain, result).

    Takes the building cross-fire table (columns model, held_out, n_train,
    n_test, auc) of the models "spacing", "fuel" and "fuel_and_spacing", in
    that order. mean_auc is a dictionary of model name to its AUC averaged
    over the held-out fires, in the table's order. gain is the mean AUC of
    "fuel_and_spacing" minus that of "spacing". result is "supported" when
    the gain is at least BUILDING_SUPPORTED, "not supported" when it is
    BUILDING_NOT_SUPPORTED or less, else "mixed".
    """
    # Mean AUC of each model over the held-out fires
    mean_auc = {}
    for model_name in cross_fire["model"].unique():
        is_model = cross_fire["model"] == model_name
        mean_auc[model_name] = cross_fire.loc[is_model, "auc"].mean()

    # What adding fuel and terrain to the spacing baseline gains
    gain = mean_auc["fuel_and_spacing"] - mean_auc["spacing"]
    if gain >= BUILDING_SUPPORTED:
        return mean_auc, gain, "supported"
    if gain <= BUILDING_NOT_SUPPORTED:
        return mean_auc, gain, "not supported"
    return mean_auc, gain, "mixed"
