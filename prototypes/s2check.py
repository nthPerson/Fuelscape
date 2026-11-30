import json, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np, rasterio
from rasterio.windows import from_bounds
from rasterio.features import rasterize
from shapely.geometry import shape, mapping
from shapely.validation import make_valid
from shapely.ops import unary_union
import shapely, pyproj
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

stac, fires_path, outpng = sys.argv[1:4]
items = {f["id"]: f for f in json.load(open(stac))["sentinel-2-l2a"]}
fires = {f["properties"]["poly_IncidentName"]: make_valid(shape(f["geometry"])) for f in json.load(open(fires_path))["features"]}
allf = unary_union(list(fires.values()))
tr = pyproj.Transformer.from_crs(4326, 32611, always_xy=True)
def utm(g): return shapely.transform(g, lambda c: np.column_stack(tr.transform(c[:,0], c[:,1])))
fires_u = {k: utm(v) for k, v in fires.items()}
minx, miny, maxx, maxy = utm(allf).bounds
pad = 1500
B = (minx-pad, miny-pad, maxx+pad, maxy+pad)

ids = {"pre": "S2B_11TMN_20260727_0_L2A", "ign": "S2C_11TMN_20260801_0_L2A", "post1": "S2C_11TMN_20260811_0_L2A", "post2": "S2C_11TMN_20260920_0_L2A"}
def read(item, key):
    href = item["assets"][key]["href"]
    with rasterio.open(href) as ds:
        w = from_bounds(*B, transform=ds.transform)
        w = w.round_offsets().round_lengths()
        a = ds.read(window=w)
        return a, ds.window_transform(w), ds.crs, href
data = {}
for tag, iid in ids.items():
    it = items[iid]
    cov = shape(it["geometry"]).contains(allf)
    p = it["properties"]
    nir, t20, crs, href = read(it, "nir08"); sw, _, _, _ = read(it, "swir22"); scl, _, _, _ = read(it, "scl")
    vis, t10, _, _ = read(it, "visual")
    off = 0 if p.get("earthsearch:boa_offset_applied") else -1000
    nir = nir[0].astype("float32") + off; sw = sw[0].astype("float32") + off
    nbr = (nir - sw) / (nir + sw)
    data[tag] = dict(nbr=nbr, vis=vis, t20=t20, t10=t10, scl=scl[0])
    print(tag, iid, "covers all fires:", cov, "| crs", crs, "| baseline", p.get("s2:processing_baseline"), "| offset applied", p.get("earthsearch:boa_offset_applied"), "| window", nbr.shape)
    print("   ", href)
    u, c = np.unique(scl[0], return_counts=True)
    print("    SCL classes in window (%):", {int(k): round(100*v/scl[0].size, 1) for k, v in zip(u, c)})

t20 = data["pre"]["t20"]; shp = data["pre"]["nbr"].shape
classes = [(-9, .1, "unburned"), (.1, .27, "low"), (.27, .44, "moderate-low"), (.44, .66, "moderate-high"), (.66, 9, "high")]
for post in ("post1", "post2"):
    d = data["pre"]["nbr"] - data[post]["nbr"]
    data[post]["dnbr"] = d
    print("== dNBR pre(07-27) vs", ids[post])
    out = rasterize([(mapping(allf_u), 1) for allf_u in [unary_union(list(fires_u.values()))]], out_shape=shp, transform=t20, fill=0)
    print("   outside perimeters (window): mean %.3f  sd %.3f" % (np.nanmean(d[out == 0]), np.nanstd(d[out == 0])))
    for k, g in fires_u.items():
        m = rasterize([(mapping(g), 1)], out_shape=shp, transform=t20, fill=0).astype(bool)
        v = d[m]
        print("   %-12s n=%d px  mean %.3f  median %.3f | " % (k, v.size, np.nanmean(v), np.nanmedian(v)) + ", ".join("%s %.0f%%" % (n, 100*np.mean((v >= lo) & (v < hi))) for lo, hi, n in classes))

fig, ax = plt.subplots(2, 2, figsize=(18, 12))
def ext(t, a): 
    h, w = a.shape[-2:]
    return (t.c, t.c + t.a*w, t.f + t.e*h, t.f)
def outline(a):
    for g in fires_u.values():
        for poly in getattr(g, "geoms", [g]):
            if poly.geom_type == "Polygon":
                x, y = poly.exterior.xy; a.plot(x, y, color="yellow", lw=0.8)
    a.set_xticks([]); a.set_yticks([])
for a, tag, title in [(ax[0,0], "pre", "Pre-fire true color, 2026-07-27"), (ax[0,1], "post1", "Post-fire true color, 2026-08-11"), (ax[1,0], "post2", "Post-fire true color, 2026-09-20")]:
    v = np.moveaxis(data[tag]["vis"], 0, -1)
    a.imshow(v, extent=ext(data[tag]["t10"], data[tag]["vis"])); a.set_title(title); outline(a)
im = ax[1,1].imshow(data["post2"]["dnbr"], extent=ext(t20, data["post2"]["dnbr"]), cmap="RdYlGn_r", vmin=-0.3, vmax=0.9)
ax[1,1].set_title("dNBR (2026-07-27 minus 2026-09-20)"); outline(ax[1,1]); plt.colorbar(im, ax=ax[1,1], fraction=0.03)
plt.tight_layout(); plt.savefig(outpng, dpi=70)
print("saved", outpng)
