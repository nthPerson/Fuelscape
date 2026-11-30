import json, sys, urllib.request
bbox=[-117.6232, 47.6846, -117.3031, 47.8311]
def search(coll, dt, maxcc=None, limit=200):
    body={"collections":[coll],"bbox":bbox,"datetime":dt,"limit":limit}
    if maxcc is not None: body["query"]={"eo:cloud_cover":{"lt":maxcc}}
    req=urllib.request.Request("https://earth-search.aws.element84.com/v1/search",data=json.dumps(body).encode(),headers={"Content-Type":"application/json"})
    return json.load(urllib.request.urlopen(req,timeout=90))
out={}
for coll,dt in [("sentinel-2-l2a","2026-06-15T00:00:00Z/2026-10-31T23:59:59Z"),("landsat-c2-l2","2026-06-15T00:00:00Z/2026-10-31T23:59:59Z")]:
    r=search(coll,dt)
    feats=sorted(r["features"],key=lambda f:f["properties"]["datetime"])
    out[coll]=feats
    print("==",coll,"n=",len(feats),"matched",r.get("context",{}).get("matched", r.get("numberMatched")))
    for f in feats:
        p=f["properties"]
        tile=p.get("grid:code") or p.get("landsat:wrs_path","")+"/"+p.get("landsat:wrs_row","")
        print(p["datetime"][:16], f["id"], "cc=%s"%round(p.get("eo:cloud_cover",-1),1), tile, p.get("platform"), "nodata=%s"%p.get("s2:nodata_pixel_percentage",""))
json.dump(out,open(sys.argv[1],"w"))
