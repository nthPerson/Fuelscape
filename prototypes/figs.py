import json, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np, rasterio, shapely, pyproj
from rasterio.windows import from_bounds
from rasterio.features import rasterize
from shapely.geometry import shape, mapping, box
from shapely.validation import make_valid
from shapely.ops import unary_union
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle, Patch
from matplotlib.lines import Line2D

stac, fires_p, dmg_p, zoom_p, outdir = sys.argv[1:6]
INK, INK2, SURF = "#0b0b0b", "#52514e", "#fcfcfb"
BLUE, ORANGE = "#2a78d6", "#eb6834"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": INK})
halo = [pe.withStroke(linewidth=3, foreground="white")]
tr = pyproj.Transformer.from_crs(4326, 32611, always_xy=True)
def utm(g): return shapely.transform(g, lambda c: np.column_stack(tr.transform(c[:, 0], c[:, 1])))
fires = {f["properties"]["poly_IncidentName"]: (utm(make_valid(shape(f["geometry"]))), f["properties"]["poly_GISAcres"]) for f in json.load(open(fires_p))["features"]}
allf = unary_union([g for g, _ in fires.values()])
def draw_poly(ax, g, **kw):
    for poly in getattr(g, "geoms", [g]):
        if poly.geom_type != "Polygon": continue
        x, y = poly.exterior.xy; ax.plot(x, y, **kw)
def scalebar(ax, x, y, length, label, h):
    ax.add_patch(Rectangle((x, y), length, h, facecolor=INK, edgecolor="white", linewidth=0.8, zorder=10))
    ax.text(x + length/2, y + h*2.2, label, ha="center", va="bottom", fontsize=10, path_effects=halo, zorder=10)

# ---------- Figure A: overview burn severity
items = {f["id"]: f for f in json.load(open(stac))["sentinel-2-l2a"]}
minx, miny, maxx, maxy = allf.bounds; pad = 1200
B = (minx - pad, miny - pad, maxx + pad, maxy + pad)
def read(iid, key):
    with rasterio.open(items[iid]["assets"][key]["href"]) as ds:
        w = from_bounds(*B, transform=ds.transform).round_offsets().round_lengths()
        return ds.read(window=w).astype("float32"), ds.window_transform(w)
def nbr(iid):
    n, t = read(iid, "nir08"); s, _ = read(iid, "swir22"); return (n[0] - s[0]) / (n[0] + s[0]), t
pre, t20 = nbr("S2B_11TMN_20260727_0_L2A"); post, _ = nbr("S2C_11TMN_20260920_0_L2A")
dn = pre - post
vis, t10 = read("S2C_11TMN_20260920_0_L2A", "visual")
gray = (0.299*vis[0] + 0.587*vis[1] + 0.114*vis[2]) / 255.0
gray = 0.55 + 0.45 * np.clip(gray * 1.6, 0, 1)            # lightened, recessive base
inside = rasterize([(mapping(allf), 1)], out_shape=dn.shape, transform=t20, fill=0).astype(bool)
ov = np.where(inside & (dn >= 0.1), dn, np.nan)
sev = LinearSegmentedColormap.from_list("sev", ["#f3c9c1", "#de7565", "#c00000", "#520000"])
def ext(t, a): h, w = a.shape[-2:]; return (t.c, t.c + t.a*w, t.f + t.e*h, t.f)
fw = 6.4; fh = fw * (B[3]-B[1]) / (B[2]-B[0])
fig = plt.figure(figsize=(fw, fh)); ax = fig.add_axes([0, 0, 1, 1])
ax.imshow(gray, cmap="gray", vmin=0, vmax=1, extent=ext(t10, gray), interpolation="bilinear")
im = ax.imshow(ov, cmap=sev, vmin=0.1, vmax=0.8, extent=ext(t20, ov), interpolation="nearest")
for name, (g, ac) in fires.items():
    draw_poly(ax, g, color="white", lw=2.6); draw_poly(ax, g, color=INK, lw=1.0)
for name, (g, ac) in fires.items():
    bx = g.bounds
    if name == "OLD TRAILS": x, y, ha = bx[0] - 500, (bx[1] + bx[3]) / 2 + 900, "right"
    elif name == "AUTUMN LANE": x, y, ha = (bx[0] + bx[2]) / 2 + 2600, bx[1] - 900, "center"
    else: x, y, ha = (bx[0] + bx[2]) / 2, bx[3] + 1500, "center"
    ax.text(x, y, name.title(), ha=ha, va="center", fontsize=12.5, fontweight="bold", path_effects=halo)
    ax.text(x, y - 850, "{:,.0f} acres".format(ac), ha=ha, va="center", fontsize=10.5, color=INK2, path_effects=halo)
cxy = tr.transform(-117.405, 47.712); ax.text(cxy[0], cxy[1], "SPOKANE", ha="center", va="center", fontsize=10.5, color=INK2, path_effects=halo)
ax.set_xlim(B[0], B[2]); ax.set_ylim(B[1], B[3]); ax.axis("off")
scalebar(ax, B[0] + 700, B[1] + 650, 5000, "5 km", 130)
cax = fig.add_axes([0.70, 0.075, 0.26, 0.028]); cb = fig.colorbar(im, cax=cax, orientation="horizontal"); cb.set_ticks([]); cb.outline.set_edgecolor("white"); cb.outline.set_linewidth(0.8)
fig.text(0.83, 0.115, "Burn severity (dNBR)", ha="center", va="bottom", fontsize=10, path_effects=halo)
fig.text(0.70, 0.066, "low", ha="left", va="top", fontsize=9.5, color=INK2, path_effects=halo); fig.text(0.96, 0.066, "high", ha="right", va="top", fontsize=9.5, color=INK2, path_effects=halo)
fig.savefig(outdir + "/fig_overview_severity.png", dpi=220); plt.close(fig)

# ---------- Figures B and C: neighbourhood zoom
z = np.load(zoom_p); chm, naip, ZB = z["chm"], z["naip"], tuple(z["bounds"])
zb = box(*ZB); blds = []
for f in json.load(open(dmg_p))["features"]:
    g = utm(make_valid(shape(f["geometry"])))
    if g.intersects(zb): blds.append((g, f["properties"]["DamageStatus"]))
nd = sum(1 for g, s in blds if s == "Destroyed" and zb.contains(g.centroid)); ns = sum(1 for g, s in blds if s == "Affected/Undamaged" and zb.contains(g.centroid))
print("zoom window buildings: destroyed", nd, "undamaged", ns, "other", len(blds) - sum(1 for g, s in blds if s in ("Destroyed", "Affected/Undamaged")))
col = {"Destroyed": ORANGE, "Affected/Undamaged": BLUE}
fw = 5.6; fh = fw * (ZB[3]-ZB[1]) / (ZB[2]-ZB[0]); E = (ZB[0], ZB[2], ZB[1], ZB[3])
def legend(ax):
    hs = [Patch(facecolor=ORANGE, edgecolor="white", label="Destroyed ({:,})".format(nd)), Patch(facecolor=BLUE, edgecolor="white", label="Survived ({:,})".format(ns))]
    lg = ax.legend(handles=hs, loc="upper left", fontsize=10.5, frameon=True, framealpha=0.94, facecolor="white", edgecolor="none", borderpad=0.6, handlelength=1.1, handleheight=1.0)
# B: aerial photo with outlines
fig = plt.figure(figsize=(fw, fh)); ax = fig.add_axes([0, 0, 1, 1])
ax.imshow(np.moveaxis(naip, 0, -1), extent=E, interpolation="bilinear")
for g, s in blds:
    if s not in col: continue
    draw_poly(ax, g, color="white", lw=2.6, solid_joinstyle="miter"); draw_poly(ax, g, color=col[s], lw=1.5, solid_joinstyle="miter")
ax.set_xlim(ZB[0], ZB[2]); ax.set_ylim(ZB[1], ZB[3]); ax.axis("off"); legend(ax)
scalebar(ax, ZB[2] - 250, ZB[1] + 28, 200, "200 m", 7)
fig.savefig(outdir + "/fig_zoom_aerial.png", dpi=220); plt.close(fig)
# C: canopy height with filled footprints and example rings
ch = LinearSegmentedColormap.from_list("ch", ["#fcfcfb", "#c3c2b7", "#6f6e69", "#1a1a19"])
fig = plt.figure(figsize=(fw, fh)); ax = fig.add_axes([0, 0, 1, 1])
im = ax.imshow(chm, cmap=ch, vmin=0, vmax=30, extent=E, interpolation="nearest")
for g, s in blds:
    if s not in col: continue
    for poly in getattr(g, "geoms", [g]):
        x, y = poly.exterior.xy; ax.fill(x, y, facecolor=col[s], edgecolor="white", linewidth=0.5)
# example rings around one destroyed building near the lower-right third
cands = [g for g, s in blds if s == "Destroyed" and g.area > 150]
tx, ty = ZB[0] + 0.70*(ZB[2]-ZB[0]), ZB[1] + 0.36*(ZB[3]-ZB[1])
ex = min(cands, key=lambda g: (g.centroid.x - tx)**2 + (g.centroid.y - ty)**2)
for d in (10, 30, 100):
    r = ex.buffer(d); draw_poly(ax, r, color="white", lw=2.4); draw_poly(ax, r, color=INK, lw=1.1)
    if d == 10: ax.text(ex.centroid.x, r.bounds[1] - 2, "10 m", ha="center", va="top", fontsize=9.5, path_effects=halo)
    else: ax.text(ex.centroid.x, r.bounds[3] + 2, "%d m" % d, ha="center", va="bottom", fontsize=9.5, path_effects=halo)
ax.set_xlim(ZB[0], ZB[2]); ax.set_ylim(ZB[1], ZB[3]); ax.axis("off"); legend(ax)
scalebar(ax, ZB[2] - 250, ZB[1] + 28, 200, "200 m", 7)
fig.patches.append(matplotlib.patches.FancyBboxPatch((0.02, 0.03), 0.29, 0.155, boxstyle="round,pad=0.0,rounding_size=0.008", transform=fig.transFigure, facecolor="white", edgecolor="none", alpha=0.94, zorder=5))
cax = fig.add_axes([0.045, 0.085, 0.24, 0.03], zorder=6); cb = fig.colorbar(im, cax=cax, orientation="horizontal"); cb.set_ticks([]); cb.outline.set_edgecolor(INK2); cb.outline.set_linewidth(0.6)
fig.text(0.165, 0.128, "Canopy height", ha="center", va="bottom", fontsize=10, zorder=7)
fig.text(0.045, 0.074, "0 m", ha="left", va="top", fontsize=9.5, color=INK2, zorder=7); fig.text(0.285, 0.074, "30 m", ha="right", va="top", fontsize=9.5, color=INK2, zorder=7)
fig.savefig(outdir + "/fig_zoom_canopy.png", dpi=220); plt.close(fig)
print("done")
