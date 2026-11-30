import json, sys, collections, warnings
warnings.filterwarnings("ignore")
import numpy as np, shapely, pyproj
from shapely.geometry import shape
from shapely.validation import make_valid
from shapely.ops import unary_union
tr = pyproj.Transformer.from_crs(4326, 32611, always_xy=True)
def utm(g): return shapely.transform(g, lambda c: np.column_stack(tr.transform(c[:,0], c[:,1])))
fires = unary_union([utm(make_valid(shape(f["geometry"]))) for f in json.load(open(sys.argv[1]))["features"]])
dmg = json.load(open(sys.argv[2]))["features"]
t = collections.defaultdict(collections.Counter); prim = collections.Counter()
for f in dmg:
    p = f["properties"]; c = utm(make_valid(shape(f["geometry"]))).centroid
    if fires.contains(c):
        t[p["FireName"]][p["DamageStatus"]] += 1
        prim[(p["PrimaryStructure"], p["DamageStatus"])] += 1
for k, v in t.items(): print(k, dict(v), "total", sum(v.values()))
print("inside by primary:", dict(prim))
print("all destroyed", sum(1 for f in dmg if f["properties"]["DamageStatus"]=="Destroyed"), "all", len(dmg))
