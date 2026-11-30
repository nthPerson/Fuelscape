import json, sys
from shapely.geometry import shape
from shapely.ops import transform, unary_union
from shapely.validation import make_valid
import pyproj
fires_path, res_path = sys.argv[1], sys.argv[2]
to_utm = pyproj.Transformer.from_crs(4326, 32611, always_xy=True).transform
fires = {}
for f in json.load(open(fires_path))['features']:
    g = make_valid(shape(f['geometry']))
    fires[f['properties']['poly_IncidentName']] = g
allf = unary_union(list(fires.values()))
env = allf.envelope
res = json.load(open(res_path))
print('collections total', len(res['features']))
hits = []
for f in res['features']:
    try:
        g = make_valid(shape(f['geometry']))
    except Exception as e:
        continue
    if not g.intersects(env): continue
    hits.append((f['properties'], g))
for p, g in hits:
    row = []
    for name, fg in fires.items():
        fa = transform(to_utm, fg).area
        ia = transform(to_utm, fg.intersection(g)).area
        row.append('%s %.1f%%' % (name, 100*ia/fa))
    print(p['name'], '| points', p.get('count'), '|', ' ; '.join(row))
    print('   ', p.get('url'))
for name, fg in fires.items():
    u = transform(to_utm, fg)
    print(name, 'area km2 %.2f' % (u.area/1e6), 'acres %.0f' % (u.area/4046.86))
