import json, urllib.request, urllib.parse, sys, collections
def q(base, **p):
    return json.load(urllib.request.urlopen(base+"/query?"+urllib.parse.urlencode(p),timeout=120))
def download(base, out):
    feats=[]; off=0
    while True:
        r=q(base, where="1=1", outFields="*", outSR=4326, f="geojson", resultOffset=off, resultRecordCount=1000, orderByFields="OBJECTID")
        fs=r.get("features",[])
        feats+=fs; off+=len(fs)
        if len(fs)<1000: break
    json.dump({"type":"FeatureCollection","features":feats}, open(out,"w"))
    return feats
dmg=download("https://services.arcgis.com/3PDwyTturHqnGCu0/arcgis/rest/services/Structure_Damage_SpoCoEOC/FeatureServer/32", sys.argv[1])
print("structures", len(dmg))
ct=collections.Counter((f["properties"]["FireName"], f["properties"]["DamageStatus"]) for f in dmg)
fires=sorted({k[0] or "None" for k in ct}); sts=["Destroyed","Major Damage","Minor Damage","Affected/Undamaged",None]
print("%-14s"%"fire"+"".join("%20s"%str(s) for s in sts)+"   total")
for fn in sorted({k[0] for k in ct}, key=str):
    row=[ct.get((fn,s),0) for s in sts]
    print("%-14s"%str(fn)+"".join("%20d"%v for v in row)+"   %d"%sum(row))
for fld in ["Confidence","PrimaryStructure","InsideCity","FeatureCode","VantorStatus","FEMAStatus","Cal7Status","StateRollupStatus","SelfReportStatus","ReviewFlag","DwellingUnit"]:
    c=collections.Counter(f["properties"].get(fld) for f in dmg)
    print(fld, dict(c.most_common(8)))
sbs=download("https://services.arcgis.com/4x406oNViizbGo13/arcgis/rest/services/SBAER_soilburnseverity/FeatureServer/0", sys.argv[2])
print("\nsoil burn severity polygons", len(sbs))
agg=collections.defaultdict(float)
for f in sbs:
    p=f["properties"]; agg[(p["Firename"],p["Description"])]+=p["Acres"] or 0
for k in sorted(agg, key=str): print("  ", k, round(agg[k]))
