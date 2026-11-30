import json, sys, io, math, warnings
warnings.filterwarnings("ignore")
import numpy as np, requests, laspy, pyproj, shapely
from shapely.geometry import shape, box
from shapely.validation import make_valid
from shapely.ops import unary_union

fires_path, res_path = sys.argv[1:3]
fires = {f["properties"]["poly_IncidentName"]: make_valid(shape(f["geometry"])) for f in json.load(open(fires_path))["features"]}
cols = {f["properties"]["name"]: make_valid(shape(f["geometry"])) for f in json.load(open(res_path))["features"] if f["properties"]["name"] in ("WA_DNR_3DEP_Processing_1_2019", "WA_NorthEast_2_B22")}
A, Bc = "WA_DNR_3DEP_Processing_1_2019", "WA_NorthEast_2_B22"
tr = pyproj.Transformer.from_crs(4326, 32611, always_xy=True)
def area(g): return shapely.transform(g, lambda c: np.column_stack(tr.transform(c[:,0], c[:,1]))).area
for k, g in fires.items():
    print("%-12s 2019: %.1f%%  2022: %.1f%%  either: %.1f%%  both: %.1f%%" % (k, 100*area(g & cols[A])/area(g), 100*area(g & cols[Bc])/area(g), 100*area(g & (cols[A] | cols[Bc]))/area(g), 100*area(g & cols[A] & cols[Bc])/area(g)))

to3857 = pyproj.Transformer.from_crs(4326, 3857, always_xy=True)
sess = requests.Session()
def sample(col, lon, lat, half_m=75):
    base = "https://s3-us-west-2.amazonaws.com/usgs-lidar-public/%s/" % col
    ept = sess.get(base + "ept.json", timeout=60).json()
    b = ept["bounds"]; size = b[3] - b[0]
    k = 1 / math.cos(math.radians(lat))
    cx, cy = to3857.transform(lon, lat)
    q = (cx - half_m*k, cy - half_m*k, cx + half_m*k, cy + half_m*k)
    hier = {}
    def load(key):
        hier.update(sess.get(base + "ept-hierarchy/%s.json" % key, timeout=60).json())
    load("0-0-0-0")
    todo = [(0, 0, 0, 0)]; nodes = []
    while todo:
        d, x, y, z = todo.pop()
        key = "%d-%d-%d-%d" % (d, x, y, z)
        if key not in hier: continue
        if hier[key] == -1:
            load(key)
        s = size / 2**d
        x0, y0 = b[0] + x*s, b[1] + y*s
        if x0 > q[2] or x0 + s < q[0] or y0 > q[3] or y0 + s < q[1]: continue
        if hier[key] > 0: nodes.append(key)
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    todo.append((d+1, 2*x+dx, 2*y+dy, 2*z+dz))
    parts = []; maxd = 0
    for key in nodes:
        r = sess.get(base + "ept-data/%s.laz" % key, timeout=120)
        las = laspy.read(io.BytesIO(r.content))
        X, Y = np.asarray(las.x), np.asarray(las.y)
        m = (X >= q[0]) & (X <= q[2]) & (Y >= q[1]) & (Y <= q[3])
        if m.any():
            maxd = max(maxd, int(key.split("-")[0]))
            parts.append(np.column_stack([X[m], Y[m], np.asarray(las.z)[m], np.asarray(las.classification)[m], np.asarray(las.return_number)[m], np.asarray(las.number_of_returns)[m], np.asarray(las.gps_time)[m]]))
    P = np.vstack(parts)
    a_m2 = (2*half_m)**2
    cls, cnt = np.unique(P[:, 3].astype(int), return_counts=True)
    print("\n%s @ (%.4f, %.4f), %dx%d m box" % (col, lon, lat, 2*half_m, 2*half_m))
    print("  nodes read %d (max depth %d), points %d -> %.1f pts/m2 all returns, %.1f first returns" % (len(nodes), maxd, len(P), len(P)/a_m2, np.sum(P[:, 4] == 1)/a_m2))
    print("  classification:", {int(c): "%.1f%%" % (100*n/len(P)) for c, n in zip(cls, cnt)})
    g = P[P[:, 3] == 2, 2]
    print("  Z all: p1 %.1f p50 %.1f p99 %.1f | ground(class 2) n=%d min %.1f max %.1f" % (*np.percentile(P[:, 2], [1, 50, 99]), g.size, g.min() if g.size else float("nan"), g.max() if g.size else float("nan")))
    print("  returns per pulse: " + ", ".join("%d:%.0f%%" % (i, 100*np.mean(P[:, 5] == i)) for i in range(1, 6)))
    # crude height above ground: 5 m cells, subtract cell ground minimum
    if g.size:
        G = P[P[:, 3] == 2]
        ci = ((P[:, 0] - q[0]) // (5*k)).astype(int); cj = ((P[:, 1] - q[1]) // (5*k)).astype(int)
        gi = ((G[:, 0] - q[0]) // (5*k)).astype(int); gj = ((G[:, 1] - q[1]) // (5*k)).astype(int)
        n = int(2*half_m/5) + 2
        zmin = np.full((n, n), np.nan)
        for i, j, z in zip(gi, gj, G[:, 2]):
            if np.isnan(zmin[i, j]) or z < zmin[i, j]: zmin[i, j] = z
        h = P[:, 2] - zmin[ci, cj]
        h = h[~np.isnan(h) & (P[:, 3] != 7) & (P[:, 3] != 18)]
        print("  height above ground: p50 %.1f p90 %.1f p99 %.1f max %.1f m | share of returns >2 m: %.0f%%" % (*np.percentile(h, [50, 90, 99]), h.max(), 100*np.mean(h > 2)))
    t = P[:, 6]
    print("  gps_time range: %.0f .. %.0f (adjusted standard GPS seconds if ~1e8-4e8)" % (t.min(), t.max()))

pts = {
    "OLD TRAILS": (Bc, (fires["OLD TRAILS"] & cols[Bc]).representative_point()),
    "FAIRVIEW": (A, (fires["FAIRVIEW"] & cols[A]).representative_point()),
}
both = fires["AUTUMN LANE"] & cols[A] & cols[Bc]
p = both.representative_point()
for name, (col, pt) in pts.items():
    print("\n### %s" % name); sample(col, pt.x, pt.y)
print("\n### AUTUMN LANE (same spot in both collections)")
sample(A, p.x, p.y); sample(Bc, p.x, p.y)
