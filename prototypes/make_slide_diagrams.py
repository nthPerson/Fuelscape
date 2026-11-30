"""Two explanatory diagrams for the slide deck, drawn from the bundled test area."""
import sys

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

from fuelscape.buildings import drop_building_points, read_buildings
from fuelscape.lidar import ground_surface, height_above_ground, read_laz
from fuelscape.utils import grid_from_bounds

OUT = sys.argv[1]
INK = "#2a2a28"
MUTED = "#6b6660"
GROUND = "#9a8f80"
POINT = "#3d6b4f"
BLUE = "#2a78d6"
ORANGE = "#eb6834"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13, "axes.edgecolor": MUTED,
                     "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED})

points = read_laz("fuelscape/data/subset/points.laz")
x_min, x_max = points["x"].min(), points["x"].max()
y_min, y_max = points["y"].min(), points["y"].max()
grid = grid_from_bounds((np.floor(x_min), np.floor(y_min), np.ceil(x_max) + 1, np.ceil(y_max) + 1), 1.0)
ground = ground_surface(points, grid)
points["height"] = height_above_ground(points, ground, grid)
buildings = read_buildings("fuelscape/data/subset/buildings.geojson")
kept = drop_building_points(points, buildings, grid)

# ---- Diagram 1: a cross-section through the lidar points ----
X0, WIDTH = 462612.0, 4.0
Y0, Y1 = 5285520.0, 5285660.0
strip = (kept["x"] >= X0) & (kept["x"] < X0 + WIDTH) & (kept["y"] >= Y0) & (kept["y"] < Y1)
dist = kept["y"][strip] - Y0
height = kept["height"][strip]
is_ground = kept["classification"][strip] == 2

fig, ax = plt.subplots(figsize=(10.5, 4.6), layout="constrained")
top = 30
# Height bands behind the fuel metrics, as light horizontal bands
ax.axhspan(2, top, color="#e9f1ea", zorder=0)
ax.axhspan(1, 4, color="#f3e7cf", zorder=1, alpha=0.9)
ax.axhspan(0.5, 2, color="#ecd9b4", zorder=2, alpha=0.9)
ax.scatter(dist[~is_ground], height[~is_ground], s=5, color=POINT, linewidths=0, zorder=4)
ax.scatter(dist[is_ground], height[is_ground], s=5, color=GROUND, linewidths=0, zorder=4)
ax.axhline(0, color=GROUND, linewidth=1.2, zorder=3)
ax.set_xlim(0, Y1 - Y0)
ax.set_ylim(-1.5, top)
ax.set_xlabel("distance along a 4 m wide strip (m)")
ax.set_ylabel("height above ground (m)")
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
# Direct labels for the bands, at the right edge
label_x = (Y1 - Y0) * 1.012
ax.text(label_x, 16, "canopy: above 2 m\n(height, cover,\nbase height)", va="center", color=INK, fontsize=12)
ax.text(label_x, 3.1, "ladder fuel: 1 to 4 m", va="center", color=INK, fontsize=12)
ax.text(label_x, 1.15, "understory: 0.5 to 2 m", va="center", color=INK, fontsize=12)
ax.text(label_x, -0.5, "ground", va="center", color=MUTED, fontsize=12)
fig.savefig(OUT + "/cross_section.png", dpi=200, facecolor="white")
plt.close(fig)
print("strip points", int(strip.sum()), "max height", float(height.max()))

# ---- Diagram 2: the three rings around one building ----
BUILDING_ID = 1345
footprint = buildings.geometry[buildings["building_id"] == BUILDING_ID].iloc[0]
cx, cy = footprint.centroid.x, footprint.centroid.y
HALF = 118
near = (np.abs(kept["x"] - cx) < HALF) & (np.abs(kept["y"] - cy) < HALF) & (kept["height"] > 0.5)
fig, ax = plt.subplots(figsize=(6.4, 6.4), layout="constrained")
ax.set_facecolor("#f4f1ec")
sc = ax.scatter(kept["x"][near] - cx, kept["y"][near] - cy, c=np.clip(kept["height"][near], 0, 25),
                s=1.2, cmap="Greens", vmin=-4, vmax=25, linewidths=0, zorder=1)
others = buildings[buildings["building_id"] != BUILDING_ID]
others = gpd.GeoSeries(others.geometry).translate(-cx, -cy)
others.plot(ax=ax, color="#ffffff", edgecolor="#b9b2a7", linewidth=0.8, zorder=2)
for distance, style in ((10, "-"), (30, "-"), (100, "-")):
    ring = gpd.GeoSeries([footprint.buffer(distance)]).translate(-cx, -cy)
    ring.boundary.plot(ax=ax, color=INK, linewidth=1.6, linestyle=style, zorder=4)
gpd.GeoSeries([footprint]).translate(-cx, -cy).plot(ax=ax, color=ORANGE, edgecolor=ORANGE, zorder=5)
ax.set_xlim(-HALF, HALF)
ax.set_ylim(-HALF, HALF)
ax.set_aspect("equal")
ax.set_xticks([])
ax.set_yticks([])
for side in ("top", "right", "bottom", "left"):
    ax.spines[side].set_visible(False)
bounds = footprint.bounds
half_height = (bounds[3] - bounds[1]) / 2
box = dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="none", alpha=0.92)
half_width = (bounds[2] - bounds[0]) / 2
# Each ring line is labelled with its distance from the footprint's edge
ax.text(0, half_height + 10, "10 m", ha="center", va="center", fontsize=11, color=INK, bbox=box, zorder=6)
ax.text(0, half_height + 30, "30 m", ha="center", va="center", fontsize=11, color=INK, bbox=box, zorder=6)
ax.text(0, half_height + 100, "100 m", ha="center", va="center", fontsize=11, color=INK, bbox=box, zorder=6)
ax.set_xlabel("")
ax.set_ylabel("")
# 50 m scale bar
ax.plot([-HALF + 10, -HALF + 60], [-HALF + 9, -HALF + 9], color=INK, linewidth=2.5, zorder=6)
ax.text(-HALF + 35, -HALF + 14, "50 m", ha="center", fontsize=11, color=INK, bbox=box, zorder=6)
fig.savefig(OUT + "/rings.png", dpi=200, facecolor="white")
plt.close(fig)
