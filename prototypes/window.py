import json, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np, shapely, pyproj
from shapely.geometry import shape
from shapely.validation import make_valid
from shapely.ops import unary_union
tr = pyproj.Transformer.from_crs(4326, 32611, always_xy=True)
def utm(g): return shapely.transform(g, lambda c: np.column_stack(tr.transform(c[:,0], c[:,1])))
fires = {f["properties"]["poly_IncidentName"]: utm(make_valid(shape(f["geometry"]))) for f in json.load(open(sys.argv[1]))["features"]}
ot = fires["OLD TRAILS"]
pts = []
for f in json.load(open(sys.argv[2]))["features"]:
    p = f["properties"]
    if p["FireName"] != "Old Trails" or p["DamageStatus"] not in ("Destroyed", "Affected/Undamaged"): continue
    c = utm(make_valid(shape(f["geometry"]))).centroid
    pts.append((c.x, c.y, p["DamageStatus"] == "Destroyed", ot.contains(c)))
P = np.array(pts, dtype=float)
W, H = 960, 600
best = None
x0s = np.arange(P[:,0].min(), P[:,0].max(), 60); y0s = np.arange(P[:,1].min(), P[:,1].max(), 60)
for x0 in x0s:
    for y0 in y0s:
        m = (P[:,0] >= x0) & (P[:,0] < x0+W) & (P[:,1] >= y0) & (P[:,1] < y0+H)
        d = int(P[m,2].sum()); s = int(m.sum()) - d
        score = min(d, s)
        if best is None or score > best[0]: best = (score, x0, y0, d, s)
print("best window (utm 32611): x0=%.0f y0=%.0f w=%d h=%d destroyed=%d undamaged=%d" % (best[1], best[2], W, H, best[3], best[4]))
inv = pyproj.Transformer.from_crs(32611, 4326, always_xy=True)
print("lonlat SW", inv.transform(best[1], best[2]), "NE", inv.transform(best[1]+W, best[2]+H))
