# fuelscape: did pre-fire fuel structure predict what burned in the 2026 Spokane fires?

GEOG 582 final project. Rough spec and proposal draft, 2026-11-08. Revised 2026-11-09 after the consultation with Dr. Nara: terrain layers, the weather limitation, and outputs a weather package can use. Revised 2026-11-16 with four decisions: cross-fire direction, cell model, lidar density, and thresholds. Status: implemented on 2026-11-29. The plan's deviations log records where the build differs from this spec, and its section 6a has the results.

`fuelscape` is a working name. Part 1 is written to the Assignment 10 outline (two pages maximum, due Mon Nov 16, 23:59). Part 2 is the working spec behind it.

---

## Part 1. Proposal draft

### Background

On August 1, 2026, three wildfires ignited within four hours of each other around Spokane, Washington: Old Trails, Autumn Lane, and Fairview. Together they burned about 9,900 acres, forced roughly 67,000 people to evacuate, and destroyed about 950 structures, most of them homes on the edge of the city. Old Trails crossed the Spokane River into northwest Spokane neighborhoods.

Two kinds of public data bracket the event. Airborne lidar flown in 2019 and 2022 recorded the three-dimensional structure of vegetation before the fires at 14 to 27 points per square meter. Satellite imagery and a building-by-building damage assessment recorded the outcome afterward. No existing tool connects the two: getting from a raw lidar point cloud to a statement about what burned takes many manual steps across several programs.

### Problem statement

This project builds a Python package that automates that workflow and uses it to answer one question:

> Did pre-fire fuel structure, measured from lidar, predict what burned?

The question is asked of two outcomes:

1. **Vegetated land.** Does fuel structure in a grid cell relate to that cell's burn severity?
2. **Buildings.** Among buildings the fire reached, did the fuel structure surrounding a building separate those lost from those that survived?

The GIS tasks to automate are: reading a subset of a cloud-hosted lidar collection, normalizing point heights to the ground, deriving terrain slope, summarizing points into fuel metrics on a grid and in rings around building footprints, computing burn severity from before-and-after imagery, and joining all of it into tables that can be tested.

**Limitation.** Wind drove these fires. On August 1, four weather stations around Spokane recorded southwest-to-west winds of 15 to 30 mph, with gusts near 40 mph and humidity near 20%. This project does not process weather or simulate fire spread. It asks how much fuel structure and terrain explain on their own, and it writes its layers in a form that a separate weather package could use later.

### Data sources

All sources are free and public. Each was sampled on 2026-11-08 to confirm it is usable.

| Data | Source | Notes |
|---|---|---|
| Fire perimeters | NIFC WFIGS interagency perimeters | Three polygons, mapped from infrared flights |
| Pre-fire lidar | USGS 3DEP on AWS (Entwine Point Tiles): `WA_DNR_3DEP_Processing_1_2019`, `WA_NorthEast_2_B22` | Quality Level 1; together cover 100% of the burned area |
| Before and after imagery | Sentinel-2 L2A via the Earth Search STAC catalog | Jul 27 and Sep 20, 2026, both cloud-free, tile 11TMN |
| Building outcomes | City of Spokane GIS and Spokane County EOC structure damage layer | 4,372 footprints with damage status |
| Reference severity | Washington DNR State BAER soil burn severity | Autumn Lane only; used as a check |

### Package design

One package with two subpackages, one per sensor, a `utils` subpackage for the behavior they share, and a workflow layer that joins them.

```
fuelscape/
    utils/        shared by both subpackages
        grid.py       shared analysis grid, cell ids, tiling
        crs.py        reproject points and bounds
        raster.py     read and write layers
        download.py   cached download with retry
        plotting.py   map a layer
    lidar/        point-cloud stream
        ept.py        read a bounding box from a cloud-hosted lidar collection
        ground.py     ground surface, height above ground, slope and aspect
        metrics.py    fuel metrics from height-normalized points
    optical/      imagery stream
        stac.py       fetch the before and after scene records
        scene.py      windowed reads, cloud mask, resample to the grid
        indices.py    NBR, dNBR, severity classes
    fires.py      fire table from the perimeter file
    buildings.py  footprints, rings around footprints, damage labels
    analysis.py   join tables; fit on two fires, score on the third
    figures.py    result figures
    workflow.py   end-to-end pipelines
    data/         event settings, Spokane inputs, small test subset
```

The problem decomposes into these key tasks:

1. Define the study area and a 20 m analysis grid from the fire perimeters.
2. Fetch lidar points for one tile at a time from the cloud collection.
3. Build a ground surface, convert each point's elevation to height above ground, and derive slope and aspect.
4. Compute fuel metrics per grid cell: canopy height, canopy cover, canopy base height, ladder fuel density, understory density.
5. Compute the same metrics in rings around each building footprint.
6. Fetch before and after imagery, compute dNBR, and resample it to the grid.
7. Join fuel metrics to outcomes: one table of cells, one table of buildings.
8. Fit a simple model on two fires and score it on the third.
9. Write each layer as a georeferenced file on the shared grid, and produce maps, plots, and a summary table.

Custom implementation covers the lidar tile reader, the fuel metric and slope functions, the ring summaries, the burn-severity functions, the cross-fire test, and the workflow. Existing libraries handle file formats, projections, and model fitting.

### Existing Python modules

`numpy`, `scipy`, `pandas`, `laspy` (with `lazrs`), `requests`, `rasterio`, `shapely`, `pyproj`, `geopandas`, `scikit-learn`, `matplotlib`.

### References

Citation details below were written from memory and need to be checked before submission.

- Andersen, H.-E., McGaughey, R. J., and Reutebuch, S. E. (2005). Estimating forest canopy fuel parameters using LIDAR data. *Remote Sensing of Environment*, 94, 441–449.
- Key, C. H., and Benson, N. C. (2006). Landscape Assessment (LA): Sampling and analysis methods. USDA Forest Service General Technical Report RMRS-GTR-164-CD.
- Knapp, E. E., Valachovic, Y. S., Quarles, S. L., and Johnson, N. G. (2021). Housing arrangement and vegetation factors associated with single-family home survival in the 2018 Camp Fire, California. *Fire Ecology*, 17, 25.
- Miller, J. D., and Thode, A. E. (2007). Quantifying burn severity in a heterogeneous landscape with a relative version of the delta Normalized Burn Ratio (dNBR). *Remote Sensing of Environment*, 109, 66–80.
- Syphard, A. D., Brennan, T. J., and Keeley, J. E. (2014). The role of defensible space for residential structure protection during wildfire. *International Journal of Wildland Fire*, 23, 1165–1175.

---

## Part 2. Working spec

### 2.1 Decisions made so far

| Decision | Choice |
|---|---|
| Scope | A reusable fuel-layer pipeline, with the Spokane fire analysis layered on top |
| Structure | One package, two subpackages (lidar, optical), per Dr. Nara's advice. Behavior shared by both lives in `utils/` |
| Study event | Old Trails, Autumn Lane, and Fairview fires, analysed together |
| Built-up areas | Included. Buildings get their own outcome (damage status) instead of being masked out |
| Meaning of "predictable" | Among buildings the fire reached, did surrounding fuel structure separate lost from surviving? |
| Terrain | Elevation, slope, and aspect layers from the lidar ground surface. Slope is a predictor (raised by Dr. Nara, Nov 9) |
| Weather | Not processed. Stated as a limitation. Outputs are written so a separate, unbuilt weather package can use them |
| Simplicity | Keep the packages as simple as possible so the code is easy to read: plain functions, standard file formats, few options |
| Priority | The package comes first. The analysis is a distant second |
| Cross-fire test | Fit on two fires, score on the third, rotating through all three |
| Cell model | Ordinary least squares on dNBR, scored by R² on the held-out fire |
| Lidar density | Full density everywhere. One code path, no density option |
| Add-ons | Uncertainty layer and Sentinel-1 radar are not in the plan |
| Stretch goal | Only after Stop 3: fuel in the upwind sector of each building (section 2.7) |

### 2.2 Study area facts

| Fire | Acres | Buildings inside perimeter | Destroyed | Undamaged |
|---|---|---|---|---|
| Old Trails | 3,176 | 1,027 | 656 | 339 |
| Autumn Lane | 5,764 | 435 | 187 | 228 |
| Fairview | 992 | 161 | 67 | 88 |
| Total | 9,932 | 1,623 | 910 | 655 |

The remaining 58 buildings inside the perimeters have partial damage or no status. Buildings just outside the perimeters survived at 97% or better, so the comparison group is the buildings inside.

### 2.3 Data details

**Lidar**

| Collection | Flown | Covers | Sampled density |
|---|---|---|---|
| `WA_DNR_3DEP_Processing_1_2019` | Apr 29 – May 3, 2019 | Fairview 100%, Autumn Lane 88% | 23–27 pts/m² |
| `WA_NorthEast_2_B22` | Apr 6 – Jul 24, 2022 | Old Trails 100%, Autumn Lane 42% | 14–18 pts/m² |

- Access: public Entwine Point Tiles at `https://s3-us-west-2.amazonaws.com/usgs-lidar-public/<collection>/ept.json`. No login.
- Stored in EPSG:3857 with elevations in meters. At 47.7°N, Web Mercator inflates distances by about 1.49, so every distance, area, and ring must be computed after reprojecting to UTM zone 11N (EPSG:32611).
- Classification holds ground (2), unclassified (1), and noise (7, 18). The 2022 collection also has a few water (9) and class 20 points, found during the build; they are treated as non-ground returns. Vegetation and buildings are not separated.
- 30% of Autumn Lane is in both collections. Where both exist, use 2022. The overlap doubles as a consistency check: at one test location the two agreed on ground elevation and canopy height to within about half a meter.
- Volume: the burned area is about 40 km², roughly 0.6 to 1 billion points at full density.

**Imagery**

- Pre-fire: `S2B_11TMN_20260727_0_L2A`. Post-fire: `S2C_11TMN_20260920_0_L2A`. Same orbit track, 0% cloud, and the tile covers all three fires.
- Avoid Aug 11, 2026: smoke haze over the burn areas.
- The Aug 1, 2026 scene was acquired at 19:01 UTC, two minutes after Old Trails was reported.
- Backups: Landsat 8/9 on Jul 26 and Sep 20; NAIP aerial imagery (0.6 m) from Jul 2023 for pre-fire context.
- Preview dNBR already computed: burn scars match the official perimeters, and unburned land averages near zero (mean −0.04, standard deviation 0.12).

**Buildings**

- Feature service: `Structure_Damage_SpoCoEOC` (City of Spokane GIS, Spokane County Emergency Operations Center).
- Fields used: `DamageStatus`, `FireName`, `FeatureCode`, `PrimaryStructure`, `Confidence`.
- The layer is labelled preliminary and draft. `Confidence` runs 1 to 7 and its meaning is not documented.
- It contains street addresses and parcel numbers. Strip those fields from the test subset, the slides, and the report. Credit the source.

Local copies are in `Project/data/spokane_2026/`.

### 2.4 Fuel and terrain layers

**Fuel metrics**

All metrics are computed from height above ground, after dropping noise points.

| Metric | Definition (first draft) |
|---|---|
| Canopy height | 95th percentile of height among first returns |
| Canopy cover | Share of first returns above 2 m |
| Ladder fuel density | Returns between 1 and 4 m as a share of all returns below 4 m |
| Understory density | Returns between 0.5 and 2 m as a share of all returns below 2 m |
| Canopy base height | 10th percentile of height among returns above 2 m |

Thresholds are starting values to be checked against the literature.

Because buildings are not classified in the lidar, roof points would be counted as canopy. Points that fall inside any building footprint are removed before computing vegetation metrics.

**Terrain**

| Layer | Definition |
|---|---|
| Elevation | Mean ground elevation in each 20 m cell (m) |
| Slope | Steepness of the elevation grid (degrees) |
| Aspect | Downslope direction of the elevation grid (degrees clockwise from north) |

Slope is a predictor in both comparisons. Elevation and aspect are written as layers but are not predictors.

### 2.5 Analysis design

**Cells (vegetation outcome)**

- Unit: 20 m cells aligned to the Sentinel-2 20 m grid, inside the perimeters.
- Excluded: cells overlapping building footprints, and water.
- Outcome: dNBR, plus a severity class.
- Test: rank correlation of each fuel metric, and of slope, with dNBR; an ordinary least squares regression on dNBR, fitted on two fires and scored by R² on the third, rotating through all three.

**Buildings (loss outcome)**

- Unit: buildings whose centroid is inside a fire perimeter.
- Outcome: destroyed versus undamaged. Partial damage (55 buildings) is left out of the main comparison.
- Predictors: the fuel metrics in three rings around each footprint (0–10 m, 10–30 m, 30–100 m), slope at the building's cell, distance to the nearest building, and the number of buildings within 30 m.
- Test: logistic regression fitted on two fires and scored on the third, rotating through all three. The score is AUC, where 0.5 means no better than chance. A model using building spacing alone is the baseline, so the result shows what vegetation adds.

The ring distances follow the defensible-space zones used in home-ignition guidance (roughly 0–30 ft and 30–100 ft), with a wider ring for neighborhood context. The first two guidance zones are merged because footprint outlines and roof overhangs make the first 1.5 m unreliable in lidar.

**What counts as a result**

These are starting values, set before the full data is processed. The package is the priority, so they can be revised, with the change recorded in the plan's deviations log.

| | Cells | Buildings |
|---|---|---|
| Supported if | At least one fuel metric has a rank correlation with dNBR of 0.2 or more in absolute value in all three fires, with the same sign | The fuel-plus-spacing model beats the spacing-only baseline by 0.03 AUC or more, averaged over the held-out fires |
| Not supported if | No metric reaches 0.1 in any fire | The gain is 0.01 or less, or negative |
| Otherwise | Mixed | Mixed |

**What the analysis can and cannot say**

- It measures association, not cause.
- Where the fire went depended on ignition points and wind, and weather is not in the model (section 2.7). The claim is limited to buildings the fire reached.
- Building loss is also driven by embers, construction materials, and house-to-house spread. A weak vegetation signal would be a real finding.
- The lidar is four to seven years older than the fire, and the three fires do not share one survey year.
- dNBR at 20 m is unreliable in neighborhoods, which is why buildings use the damage layer.

### 2.6 Processing design

- **Lidar reader.** A small custom reader for Entwine Point Tiles built on `laspy` and `requests`, in place of PDAL. PDAL has no pip wheel, and the package has to install and run on the instructor's machine. The reader walks the collection's octree index and downloads only the tiles that intersect a bounding box. A prototype of this already ran against both collections.
- **Tiling.** The study area is split into tiles of about 500 m with a small overlap. Each tile is fetched, processed to metrics, and written out; results are mosaicked at the end.
- **Density.** Every tile is read at full density (14 to 27 pts/m²), for cells and for building rings alike. There is no density option. The full download is estimated at well under 100 GB; Task 1.6 of the plan measures it on one tile before the full run.
- **Caching.** Downloaded tiles are cached on disk so a rerun does not download again.
- **Outputs.** Each layer is one GeoTIFF on the shared grid, with a fixed name and with its units and the date it describes written in the file's tags. The two tables are CSV files keyed by `cell_id` and `building_id`. Another package needs nothing else to use the results.

### 2.7 Weather and wind

**Decision.** Weather is not processed in this project. Dr. Nara's advice on Nov 9 was to focus the package on processing key data layers for fire analysis and to state weather as a limitation.

**What the records show** (checked 2026-11-09)

Hourly observations from four airports around Spokane (Spokane International, Felts Field, Fairchild AFB, Deer Park) come from the Iowa Environmental Mesonet archive. A local copy is in `Project/data/spokane_2026/asos_wind_aug2026.csv`. From noon to 8 pm on Aug 1 the four stations agree: sustained wind of 15 to 30 mph, gusts of 25 to 40 mph, and humidity near 20%. The direction swung from southwest at noon to west by evening.

| Fire | Reported (local time) | Wind blowing toward | Fire stretched from its origin toward |
|---|---|---|---|
| Old Trails | 11:59 am | Northeast (40–60°) | Northeast (41–47°) |
| Fairview | 2:12 pm | Northeast to east (30–80°) | East-southeast (96–117°) |
| Autumn Lane | 3:33 pm | East-northeast to east (60–90°) | East (76–95°) |

- Two fires line up with the wind. Fairview is 15–40° off, which is not explained.
- Wind speed was about the same for all three fires, so speed cannot be tested as a predictor with this event. Only direction differs, per fire and over time.
- The HRRR weather model archive on AWS (3 km, hourly) also has that day. It is not used.

**Limitation statement** (for the proposal, report, and slides)

Wind drove these fires, and this project does not process weather or simulate fire spread. The results show how much fuel structure and terrain explain on their own. A prediction model would need weather.

**How the outputs stay usable by a weather package**

Each item is kept as small as possible.

1. **Shared grid.** Every raster is a GeoTIFF on the same 20 m grid, so the file itself carries the projection, origin, and cell size. A weather package resamples wind onto that grid.
2. **Keyed tables.** The cell and building tables carry `cell_id` and `building_id`, so wind values can be joined as new columns.
3. **Terrain layers.** Elevation, slope, and aspect are written alongside the fuel layers, because wind models need terrain.
4. **Fire table.** One row per fire: name, ignition time, ignition point, perimeter. All four are already in the perimeter file. This tells a weather package which hours to fetch.
5. **Dates on layers.** Each file's tags record the date it describes (lidar survey year, image date).
6. **Direction option on the ring summary.** Optional `bearing` and `width` arguments restrict a ring to a sector. `bearing` uses the same convention as a reported wind direction (degrees clockwise from north, the direction the wind comes from), so the upwind sector for a 240° wind is `bearing=240`. Left out, the full ring is used.

**Fire-model layer stack**

Fire-spread models such as FARSITE and FlamMap read a standard set of eight layers. This project writes six of them.

| Layer | Written by this project |
|---|---|
| Elevation | Yes |
| Slope | Yes |
| Aspect | Yes |
| Surface fuel model | No. Categorical; available from LANDFIRE |
| Canopy cover | Yes |
| Canopy height | Yes |
| Canopy base height | Yes |
| Canopy bulk density | No |

The first-draft metric definitions are proxies and would need calibrating before they feed a spread model.

**What a weather package would do** (not built)

Fetch wind for the hours in the fire table, put it on the shared grid, and return a wind bearing per fire or per hour.

**Stretch goal** (only after Stop 3, about 2–3 days)

Take one wind direction per fire from the station records. Add the fuel metrics in the upwind sector of each building as predictors, and compare AUC with and without them.

A time-resolved analysis is not planned. It would need to know when each place burned, and no check has been made of what fire-progression data exist for these fires.

### 2.8 Stopping points

Each stopping point is a complete, runnable submission.

| Stop | Delivers | Target |
|---|---|---|
| 1 | Fuel and terrain layers for any 3DEP area: lidar subpackage, grid, test subset, one fire processed | Nov 22 |
| 2 | Burn-severity comparison: optical subpackage, cell table, all three fires | Nov 29 |
| 3 | Building comparison: rings, damage labels, cross-fire test | Dec 5 |

Stretch, only if Stop 3 is done early: the upwind-sector comparison in section 2.7.

Other dates:

- Nov 9: consultation with Dr. Nara. Done; he approved the design.
- Nov 16, 23:59: proposal due.
- Dec 2, 7, or 9: presentation (slot not yet assigned). If the slot is Dec 2, present Stop 2 results with a preview of Stop 3.
- Dec 10–13: final report, README, clean-install test.
- Dec 14, 17:00: submit the package and slides as one zip, and the report separately.

### 2.9 Submission requirements checklist

| Requirement | How it is met |
|---|---|
| Original package that automates a GIS task | The workflow in Part 1 |
| Custom functions or classes | Lidar reader, fuel metrics, ring summaries, severity functions, cross-fire test |
| The program runs | pip-only dependencies; one command runs the test subset end to end |
| No large datasets | Full data is fetched from public sources at run time and never shipped |
| Small test subset | One window of about 500 m in Old Trails with both outcomes: thinned lidar, clipped imagery, footprints without addresses. Target under 25 MB |
| Report, 3 pages single-spaced | Background, problem, design, implementation, accomplishments, challenges |
| Disclose work that is not your own | AI assistance, libraries, and data sources named in the report; AI-assisted code marked in comments |
| Slides and package in one zip; report separate | Packaging step before Dec 14 |

### 2.10 Out of scope

- Estimating the value of structures lost.
- Predicting where a fire will spread.
- Processing weather data. A separate package could do this using this project's outputs (section 2.7).
- Analysing when each place burned.
- Building materials, roof type, or other construction attributes.
- Uncertainty layers and Sentinel-1 radar.
- The San Diego lidar collections from the earlier research notes.

### 2.11 Open questions

1. Which presentation slot, and where to sign up for it.
2. What the `Confidence` field means in the damage layer; ask City of Spokane GIS.
3. Final package name.
4. Whether to treat "Major Damage" as lost in a secondary comparison.
5. Whether metric thresholds should follow a specific published method.
6. Why Fairview spread 15–40° off the recorded wind. This matters only for the stretch goal.
