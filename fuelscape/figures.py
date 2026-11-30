"""Plot the results: a fuel metric by burn-severity class, and AUC by model and held-out fire.

Developed with AI assistance (Claude); reviewed by Robert Ashe.
"""

import os

import matplotlib.pyplot as plt
import numpy as np

from fuelscape.optical.indices import SEVERITY_NAMES

# The three building models in bar order
MODELS = ["spacing", "fuel", "fuel_and_spacing"]

# Bar colors: a gray baseline, then a medium and a dark blue, because the
# third model contains the second
MODEL_COLORS = {
    "spacing": "#8a8a8a",
    "fuel": "#6aa5e3",
    "fuel_and_spacing": "#1b4f91",
}

# Legend labels in plain words
MODEL_LABELS = {
    "spacing": "building spacing only",
    "fuel": "fuel and terrain only",
    "fuel_and_spacing": "fuel, terrain and spacing",
}


def plot_metric_by_severity(cells, metric, title, path):
    """Save a box plot of one fuel metric by burn-severity class as a PNG at path.

    Takes the cell table (with a fire column, the metric's column and a
    severity column of classes 0 to 4), the metric's column name, the title
    and the path. Cells with no value of the metric are dropped, and a class
    with no cells is left out. Outlier points are not drawn, because there are
    many cells. The x axis label names the fires.
    """
    has_value = cells.dropna(subset=[metric])

    # The metric's values in each class, labelled with the class name and its number of cells
    groups = []
    labels = []
    for severity in range(len(SEVERITY_NAMES)):
        in_class = has_value.loc[has_value["severity"] == severity, metric]
        if len(in_class) == 0:
            continue
        groups.append(in_class.values)
        labels.append(f"{SEVERITY_NAMES[severity]}\nn = {len(in_class)}")

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.boxplot(groups, tick_labels=labels, showfliers=False)
    ax.set_title(title)
    ax.set_ylabel(metric)

    # The x axis label names the fires the cells come from
    fire_names = ", ".join(cells["fire"].unique())
    ax.set_xlabel(f"burn severity class (from dNBR), cells of {fire_names}")

    # Save the figure, making the folder first, then close it
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_auc(cross_fire, title, path):
    """Save a bar chart of each building model's AUC on each held-out fire as a PNG at path.

    Takes the building cross-fire table (columns model, held_out, n_train,
    n_test, auc), the title and the path. Each model's rows list the held-out
    fires in the same order, because they come from the same table of buildings.
    """
    fires = cross_fire["held_out"].unique()
    positions = np.arange(len(fires))
    bar_width = 0.27
    fig, ax = plt.subplots(figsize=(8, 5))

    # Three bars per fire, one per model, each with its AUC written above it
    for i in range(len(MODELS)):
        model_name = MODELS[i]
        rows = cross_fire[cross_fire["model"] == model_name]

        # (i - 1) puts the three models' bars left of, on, and right of each fire's tick
        bar_x = positions + (i - 1) * bar_width
        bars = ax.bar(bar_x, rows["auc"], width=bar_width, color=MODEL_COLORS[model_name],
                      label=MODEL_LABELS[model_name])
        ax.bar_label(bars, fmt="%.2f")

    # An AUC of 0.5 is no better than chance
    ax.axhline(0.5, color="#444444", linestyle="--", linewidth=1, label="chance")

    ax.set_xticks(positions, labels=fires)
    ax.set_ylim(0, 1)
    ax.set_title(title)
    ax.set_xlabel("held-out fire")
    ax.set_ylabel("AUC (0.5 is chance, 1 is perfect)")

    # The legend sits right of the bars, so it covers none of them
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1))

    # Save the figure, making the folder first, then close it
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
