# San Diego 3DEP Lidar Datasets: Summary and Project Notes

Notes for the Python GIS final project, which is to build a Python package that performs a geospatial task.

---

## 1. The datasets

| | **CA_SanDiegoQL2_2014** | **CA_SanDiego_2015_C17_1** |
|---|---|---|
| Survey dates | 2014-10-27 to 2015-02-17 | 2015-10-30 to 2016-11-23 |
| Survey area | ~3,157 km² | ~4,666 km² |
| Point density | 3.93 pts/m² | 6.26 pts/m² |
| Total points | ~12.4 billion | ~29.2 billion |
| Coordinate precision (EPT scale) | 0.001 m | 0.01 m |
| Z range (conforming bounds) | about −927 to 2,048 m | about −208 to 2,754 m |
| Lon/lat extent | −117.41 to −116.80, 32.48 to 33.39 | −117.28 to −116.28, 32.54 to 33.44 |
| Publication date | 2023-12-14 | 2023-04-20 |
| OpenTopography page | [link](https://portal.opentopography.org/usgsDataset?dsid=CA_SanDiegoQL2_2014) | [link](https://portal.opentopography.org/usgsDataset?dsid=CA_SanDiego_2015_C17_1) |
| Full USGS metadata | [link](https://prd-tnm.s3.amazonaws.com/index.html?prefix=StagedProducts/Elevation/metadata/San_Diego_CA_2014_LiDAR/CA_SanDiegoQL2_2014) | [link](https://prd-tnm.s3.amazonaws.com/index.html?prefix=StagedProducts/Elevation/metadata/CA_SanDiego_2015_C17/CA_SanDiego_2015_C17_1) |

The negative Z minimums and the 59 km Z maximums in the raw bounds come from noise and outlier points. Filter them out (noise is class 7 or 18, or use an outlier filter) before computing any statistics.

### Geographic coverage

- **2014 (western / urban county):** Downtown, SDSU, La Jolla, Del Mar, Mira Mesa, Poway, Escondido, Carlsbad, Oceanside, Chula Vista, Otay Mesa, El Cajon, Santee.
- **2015 (eastern / backcountry):** Ramona, Lakeside, Alpine, Julian, and the east county out to about −116.28° longitude.

### Overlap between the two collections

I intersected the published footprint polygons. The overlap is about **615 km²**, roughly 20% of the 2014 footprint. It comes in two pieces:

- An inland north–south band, about −117.04 to −116.80° longitude and 32.54 to 33.26° latitude (~455 km² of the overlap). It includes the Jamul area and the San Pasqual Valley / Safari Park area.
- A northern strip, about −117.26 to −116.95° longitude and 33.25 to 33.39° latitude (~138 km²). It includes the Bonsall area and the Rosemary Mountain quarry area.

The urban core is **not** covered by both collections. The two flights are only 1–2 years apart.

### Related San Diego collections (not selected, but useful for context)

- `USGS_LPC_CA_SanDiegoQL1_2014_LAS_2016`: a small, higher-density QL1 collection around the south bay, ~0.67 billion points.
- `USGS_LPC_CA_E_SanDiegoCo_2016_LAS_2017`: east county, ~15 billion points.

These could add a third time step or higher-density test patches if you need them.

---

## 2. Technical details for working with the data

### Access

- **OpenTopography's point-cloud tools need a login.** Access is restricted to US academic (.edu) accounts, approved applicants, and OT+ members. Your SDSU account should qualify.
- **You don't need that login, though.** The same data is on AWS as an open, public Entwine Point Tile (EPT) dataset that requires no credentials:
  - `https://s3-us-west-2.amazonaws.com/usgs-lidar-public/CA_SanDiegoQL2_2014/ept.json`
  - `https://s3-us-west-2.amazonaws.com/usgs-lidar-public/CA_SanDiego_2015_C17_1/ept.json`
- **EPT supports spatial subsetting.** PDAL's `readers.ept` fetches only the octree nodes that intersect a given bounds or polygon, so you never download a whole collection.
- **Browser preview:** each dataset can be viewed in the Entwine/Potree viewer at `https://usgs.entwine.io/data/view.html?r="<ept url without /ept.json>"`.
- **Derived product:** 3DEP 1 m hydro-flattened bare-earth DEMs exist for both areas. They're useful as a baseline or for validation, and for any idea that only needs bare earth.
- **Footprint polygons** for all 3DEP EPT collections: `resources.geojson` in [hobuinc/usgs-lidar](https://github.com/hobuinc/usgs-lidar) (`boundaries/`). It's handy for checking coverage in code.

### Coordinate reference system

- Native CRS for both EPT datasets is **EPSG:3857 (Web Mercator)**, in meters.
- Web Mercator distorts distances and areas. At San Diego's latitude, scale is inflated by about 1/cos(33°) ≈ 1.19×. **Reproject to UTM Zone 11N** (EPSG:26911, or EPSG:6340 for NAD83(2011)) before any distance, area, slope, or volume calculation.
- The EPT metadata doesn't specify a vertical datum. Check the full USGS metadata. 3DEP is typically NAVD88 (GEOID12B/18) orthometric heights in meters. Confirm this before differencing the two epochs, because a datum or geoid mismatch would show up as false change.

### Point attributes (EPT schema, identical in both)

`X, Y, Z, Intensity, ReturnNumber, NumberOfReturns, ScanDirectionFlag, EdgeOfFlightLine, Classification, ScanAngleRank, UserData, PointSourceId, GpsTime, ScanChannel, ClassFlags`

- **Classification:** the field exists in both datasets, but I couldn't sample a tile to see which classes are populated. QL2-era 3DEP collections usually label only ground (2), noise (7/18), water (9), bridge decks (17), and unclassified (1). If that holds here, **buildings and vegetation will need to be classified by your package.**
- **ReturnNumber / NumberOfReturns:** these are useful for separating vegetation (multiple returns) from hard surfaces (single returns).
- **PointSourceId / GpsTime:** these identify individual flight lines, which helps with strip-alignment checks and change detection.

### Data volume and performance

- 1 km² holds roughly **4 million (2014) to 6 million (2015) points**.
- Any package that works over more than a neighborhood needs a tiled or chunked processing design. That means streaming tiles through PDAL, processing each, and mosaicking the results. It's worth documenting in the project write-up.
- Keep raw subsets as LAZ or COPC on disk. Rasterize early (e.g., 0.5–1 m grids) where the algorithm allows it.

### Suggested Python stack

- **PDAL** (`pdal` Python bindings): EPT reading, cropping, reprojection, filters (outliers, SMRF/PMF ground classification, height above ground), and gridding.
- **laspy:** lightweight LAS/LAZ reading and writing when you don't need a full PDAL pipeline.
- **rasterio / rioxarray, numpy, scipy:** raster products and analysis.
- **geopandas / shapely / pyproj:** vector outputs, footprints, and reprojection.
- **open3d** (optional): plane segmentation (RANSAC) and point-cloud registration (ICP).

### Minimal starter pipeline (PDAL JSON)

```json
[
  {
    "type": "readers.ept",
    "filename": "https://s3-us-west-2.amazonaws.com/usgs-lidar-public/CA_SanDiegoQL2_2014/ept.json",
    "bounds": "([xmin, xmax], [ymin, ymax])"
  },
  { "type": "filters.outlier" },
  { "type": "filters.reprojection", "out_srs": "EPSG:26911" },
  { "type": "writers.las", "filename": "subset.laz" }
]
```

`bounds` is given in the dataset's native EPSG:3857 coordinates unless you pass a different SRS. Next step: run `pdal info --stats subset.laz` on one small tile and check which Classification values actually appear.

### Caveats from this review

- I couldn't access the S3 bucket from my environment, so the classification contents and vertical datum above are unverified expectations, not confirmed facts.
- Point counts differ slightly between OpenTopography (12.41 B for 2014) and the EPT metadata (12.30 B). The footprint areas I computed (~3,063 and ~4,662 km²) also differ slightly from OpenTopography's figures. Both gaps are minor and probably come from noise filtering or boundary generalization.

---

## 3. Project ideas (overview)

1. **Two-epoch terrain change detection.** This is the only idea that uses both datasets together. The package would align the 2014 and 2015 point clouds where they overlap and difference them. It would separate real change, such as grading, earthwork, quarrying, and vegetation loss, from measurement and alignment error, and report where and how much the ground changed.

2. **Wildfire fuel structure mapping.** This idea suits the 2015 data, given its backcountry coverage and higher density. The package would turn vegetation returns into gridded descriptors of fuel structure, such as how tall, dense, and continuous the vegetation is from the ground up. Those are the kinds of layers used in fire-risk modeling.

3. **Building and rooftop analysis.** This idea suits the 2014 data's urban coverage. The package would extract buildings from the point cloud, break roofs into planar faces, and describe their geometry. Rooftop solar potential is a natural application.

4. **Roadside line-of-sight / sign visibility.** The package would build a surface model that includes trees, walls, and structures. It would then determine what a driver can see from points along major roads, such as how long a roadside sign stays in view. This connects to driver-distraction research.

5. **Hydrologic DEM conditioning.** Road embankments in lidar DEMs act like dams and block water that actually flows through culverts. The package would find likely road–stream crossings and correct the terrain so flow modeling behaves realistically. It works on either dataset.

---

## Sources

- [OpenTopography: CA SanDiegoQL2 2014](https://portal.opentopography.org/usgsDataset?dsid=CA_SanDiegoQL2_2014)
- [OpenTopography: CA SanDiego 2015 C17 1](https://portal.opentopography.org/usgsDataset?dsid=CA_SanDiego_2015_C17_1)
- [EPT metadata, 2014](https://s3-us-west-2.amazonaws.com/usgs-lidar-public/CA_SanDiegoQL2_2014/ept.json)
- [EPT metadata, 2015](https://s3-us-west-2.amazonaws.com/usgs-lidar-public/CA_SanDiego_2015_C17_1/ept.json)
- [hobuinc/usgs-lidar: 3DEP EPT boundaries](https://github.com/hobuinc/usgs-lidar), used for the coverage and overlap calculations
- [USGS 3DEP on the AWS Open Data Registry](https://registry.opendata.aws/usgs-lidar/)
