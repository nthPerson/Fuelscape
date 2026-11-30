# fuelscape: implementation plan

GEOG 582 final project. Plan drafted 2026-11-09. Revised 2026-11-16 with the four decisions in section 1. Status on 2026-11-29: Stages 0 to 3 are built, reviewed, and run on the full data; the README and the Windows install check of Stage 4 are done. The final slides, the report, and the submission remain.

This plan implements [fuelscape-spec.md](fuelscape-spec.md). Work one task at a time, tick its boxes, and run its check before moving on. Record any change of scope or method in the deviations log at the end.

---

## 1. Decisions (settled 2026-11-16)

| # | Question | Decision |
|---|---|---|
| 1 | Direction of the cross-fire test | Fit on two fires, score on the third, rotating through all three |
| 2 | Model and score for the cell comparison | Ordinary least squares on dNBR, scored by R² on the held-out fire |
| 3 | Lidar density | Full density everywhere, for cells and for building rings. One code path, no density option |
| 4 | Thresholds in section 2 | Kept as starting values. The package is the first priority and the analysis a distant second |

## 2. What the analysis will test

Stated before the full data is processed, so the results cannot shape the question. The thresholds are starting values; a change is recorded in the deviations log.

| | Cells | Buildings |
|---|---|---|
| Question | Does fuel structure in a cell relate to its burn severity? | Among buildings the fire reached, did surrounding fuel separate lost from surviving? |
| Supported if | At least one fuel metric has a rank correlation with dNBR of 0.2 or more in absolute value in all three fires, with the same sign | The fuel-plus-spacing model beats the spacing-only baseline by 0.03 AUC or more, averaged over the held-out fires |
| Not supported if | No metric reaches 0.1 in any fire | The gain is 0.01 or less, or negative |
| Otherwise | Reported as mixed | Reported as mixed |

Two looks at the data have already happened and are disclosed in the report: the preview dNBR map, and the Old Trails zoom figure, where losses appeared to cluster on the more heavily treed side.

A weak or null result is a valid outcome and is reported as such.

## 3. Project layout

`Project/` is the project root. `Project/fuelscape/` is the importable package.

```
Project/
    pyproject.toml        dependencies and package metadata
    README.md             install, run the test subset, run a full fire
    main.py               worked example on the bundled test area, step by step
    run_spokane.py        the full three-fire event
    fuelscape/
        __init__.py
        utils/            shared by the lidar and optical subpackages
            __init__.py
            grid.py           the shared grid, cell ids, tiles
            crs.py            reproject points and bounds
            raster.py         read and write layers, rasterize shapes
            download.py       cached download with retry
            plotting.py       map a layer with perimeters and buildings
            save.py           save layers with their maps, and tables
        lidar/            point-cloud stream
            __init__.py
            ept.py            read a bounding box from a cloud lidar collection
            ground.py         ground surface, height above ground, slope and aspect
            metrics.py        fuel metrics from height-normalized points
        optical/          imagery stream
            __init__.py
            stac.py           fetch the before and after scene records
            scene.py          read a band onto the grid, cloud and water masks
            indices.py        NBR, dNBR, severity classes
        fires.py          fire table from the perimeter file
        buildings.py      footprints, rings, damage labels, spacing
        analysis.py       cell and building tables, rank correlations, cross-fire tests
        figures.py        result figures
        workflow.py       the full-event pipeline that run_spokane.py calls
        data/
            spokane_2026.json     event settings: lidar collections, scene ids
            subset/               small test area: lidar, footprints, perimeter, image bands
    tests/                one test file per module
    prototypes/           working scripts from the data search (reference only, not shipped)
    data/spokane_2026/    raw downloads (not shipped; contains addresses)
    docs/                 spec, plan, slides
    cache/, output/       created at run time (not shipped)
```

### What goes in `utils/`

The rule: a function goes in `utils/` when both subpackages need it. `utils/` never imports from `lidar/`, `optical/`, or the top-level modules, so the dependency runs one way.

| Module | Lidar uses it to | Optical uses it to |
|---|---|---|
| `grid.py` | Assign points to 20 m cells; split the area into tiles | Read image pixels onto the same 20 m cells |
| `crs.py` | Convert a tile's bounds to Web Mercator for the query, and points back to UTM | Convert the study area to longitude and latitude for the scene search |
| `raster.py` | Write fuel and terrain layers | Write dNBR and severity layers |
| `download.py` | Fetch the collection index and point tiles once, then reuse them | Fetch scene metadata once, then reuse it |
| `plotting.py` | Map a fuel or terrain layer | Map dNBR and severity |

The top-level modules (`fires`, `buildings`, `analysis`, `workflow`) use the same helpers.

### Conventions

- **Simplicity.** Plain functions. One small class (`Grid`). No other classes, no configuration framework, no options the analysis does not use. The full rules are in [simplicity-rules.md](simplicity-rules.md), and a separate reviewer checks every module against them.
- **Coordinates.** Everything inside the package is in UTM zone 11N (EPSG:32611), in meters. Conversion happens only at the edges, in `crs.py`.
- **Points.** A point cloud is a dictionary of numpy arrays: `x`, `y`, `z`, `classification`, `return_number`, and later `height`.
- **Layers.** A layer is a 2-D `float32` array on a `Grid`, with `NaN` for no data.
- **Tables.** pandas DataFrames, saved as CSV.
- **Docstrings.** Every function says what it takes, what it returns, and the units.
- **AI disclosure.** Each module's docstring states that it was developed with AI assistance (Claude) and reviewed by Robert Ashe.
- **Tests.** pytest, with small made-up inputs whose answers are known by hand.
- **Environment.** `uv` for development. The environment, the download cache, and the run outputs are kept outside the OneDrive folder (`~/.venvs/fuelscape`, `~/fuelscape_runs`). The package must also install with plain `pip install .`.

### Dependencies

`numpy`, `scipy`, `pandas`, `laspy[lazrs]`, `requests`, `rasterio`, `shapely`, `pyproj`, `geopandas`, `scikit-learn`, `matplotlib`. Development only: `pytest`.

`scipy` and `pandas` are additions to the spec's list. Both are already installed by `scikit-learn` and `geopandas`.

## 4. Schedule

| Stage | Delivers | Dates |
|---|---|---|
| 0 | Project skeleton and `utils/` | Nov 10–12 |
| 1 | Stop 1: fuel and terrain layers, test subset, one fire | Nov 12–22 |
| 2 | Stop 2: burn severity, cell comparison, all three fires | Nov 23–29 |
| 3 | Stop 3: building comparison | Nov 30–Dec 5 |
| 4 | README, clean install, slides, report, zip | Dec 6–13 |

Fixed dates: proposal due Nov 16, 23:59. Presentation Dec 2, 7, or 9. Final submission Dec 14, 17:00.

Proposal tasks (not code, due Nov 16):

- [ ] Check the five references in the spec against the published papers.
- [ ] Trim Part 1 of the spec to two pages and export it.

---

## 5. Tasks

### Stage 0. Skeleton and `utils/`

**Task 0.1 Project skeleton**
Files: `pyproject.toml`, `README.md`, `main.py`, every `__init__.py`

- [x] Create the folders and empty modules in section 3.
- [x] Write `pyproject.toml` with the dependencies in section 3.
- [x] Check: the package installs and `python -c "import fuelscape"` runs. The development environment is kept outside OneDrive, at `~/.venvs/fuelscape`.

**Task 0.2 `utils/grid.py`**

- [x] `Grid`: a plain class holding `x_min`, `y_max`, `cell`, `n_cols`, `n_rows`, `crs`. Functions `grid_bounds(grid)` and `grid_transform(grid)`.
- [x] `grid_from_bounds(bounds, cell=20.0)`: snaps outward to multiples of the cell size, which lines the grid up with Sentinel-2's 20 m pixels.
- [x] `cell_index(grid, x, y)` returns row and column arrays. `cell_id(grid, row, col)` returns one integer per cell.
- [x] `tiles(grid, size=500.0)` returns a list of `(tile_id, bounds)`.
- [x] Check (`tests/test_grid.py`): a point at a known coordinate lands in the expected cell; the tiles cover the grid with no gaps or overlaps.

**Task 0.3 `utils/crs.py`**

- [x] `reproject_xy(x, y, src, dst)` and `reproject_bounds(bounds, src, dst)`.
- [x] Check (`tests/test_crs.py`): a 100 m UTM square near Spokane becomes about 149 m wide in Web Mercator; a round trip returns the starting coordinates to within 1 cm.

**Task 0.4 `utils/raster.py`**

- [x] `write_layer(path, array, grid, name, units, date)` writes a GeoTIFF with those three tags.
- [x] `read_layer(path)` returns the array, its `Grid`, and the tags.
- [x] `rasterize(shapes, grid)` returns a true/false mask.
- [x] Check (`tests/test_raster.py`): write then read returns the same array, grid, and tags.

**Task 0.5 `utils/download.py`**

- [x] `fetch(url, cache_dir)` downloads once, tries three times with a short wait between tries, and returns the local path. `fetch_json(url, cache_dir)` returns the parsed content.
- [x] Check (`tests/test_download.py`): a second call for the same address does not touch the network.

### Stage 1. Stop 1: fuel and terrain layers (target Nov 22)

**Task 1.1 `lidar/ept.py`**
Start from `prototypes/eptsample.py`, which already ran against both collections.

- [x] `ept_info(url, cache_dir)` returns the collection's bounds.
- [x] `nodes_in_bounds(url, bounds_3857, cache_dir)` walks the index and lists the tiles that touch the bounds.
- [x] `read_points(url, bounds_utm, cache_dir)` returns a point dictionary in UTM at full density, clipped to the bounds (west and north edges included, east and south not), with noise classes 7 and 18 removed. A tile outside the collection gives empty arrays.
- [x] `read_laz(path)` returns the same dictionary from a local file, for the test subset.
- [x] Check: a 150 m square in Old Trails from `WA_NorthEast_2_B22` gives 18.3 points/m². The classes present are 1 and 2, plus a few class 9 (water) and class 20 points elsewhere in the collection.

**Task 1.2 `lidar/ground.py`**

- [x] `ground_surface(points, grid_1m)`: mean elevation of ground-class points in each 1 m cell, with empty cells filled from the nearest filled cell.
- [x] `height_above_ground(points, ground, grid_1m)`: each point's elevation minus the ground surface beneath it.
- [x] `mean_elevation(ground, cells_per_side)`: the 1 m ground surface averaged into 20 m cells.
- [x] `slope_aspect(elevation, cell)`: slope in degrees and aspect in degrees clockwise from north.
- [x] Check (`tests/test_ground.py`): made-up points on a tilted plane give heights within 5 cm of the truth; a plane rising 1 m per 10 m to the north gives a slope of 5.7° and an aspect of 180°.

**Task 1.3 `lidar/metrics.py`**

- [x] One function per metric in spec section 2.4: `canopy_height`, `canopy_cover`, `canopy_base_height`, `ladder_fuel_density`, `understory_density`. Each takes the heights of one group of points and returns one number, or `NaN` when there are fewer than 20 points.
- [x] `fuel_metrics(height, first_return)` returns all five in a dictionary.
- [x] `cell_metrics(points, grid)` returns one layer per metric.
- [x] Check (`tests/test_metrics.py`): made-up heights with known answers, for example half the first returns above 2 m gives a canopy cover of 0.5.

**Task 1.4 `fires.py` and event settings**
Files: `fires.py`, `data/spokane_2026.json`

- [x] `read_fires(path)` returns one row per fire: name, ignition time, ignition point, perimeter, all in UTM. The Old Trails perimeter in the source file overlaps itself and is repaired on reading.
- [x] `spokane_2026.json` holds the two lidar collection addresses in priority order (2022 first), the two scene ids, and the file locations.
- [x] Check: three fires; areas of 3,176, 992, and 5,764 acres to within 1%; ignition times of 11:59, 14:12, and 15:33 local time.

**Task 1.5 Test subset**
Files: `data/subset/`

- [x] Pick a 500 m window entirely inside Old Trails, snapped to the grid, that holds at least 30 destroyed and 30 surviving buildings. Chosen: x 462320–462820, y 5285460–5285960, with 89 destroyed and 69 undamaged.
- [x] Save the window plus its 150 m margin as one compressed lidar file thinned to 8 points/m², the footprints without address or parcel fields, the clipped perimeter, and the six clipped image bands.
- [x] Check: the folder is 18 MB, and no address or parcel field remains.

**Task 1.6 Lidar pipeline for one tile, then one fire**
Files: `workflow.py`, `main.py`

- [x] `process_tile(points, tile_bounds, footprints, labelled)`: ground surface, heights, drop points on footprints, cell metrics, elevation, ring metrics. Every tile is read with a 150 m margin.
- [x] `run_lidar(event, fire_name, out_dir, cache_dir)`: loop over the tiles that touch the perimeter. For each tile, use the first collection whose ground points fill at least 95% of its cells, or else the one that fills the most. Save each tile's result so a rerun skips finished tiles.
- [x] `write_lidar_layers(event, out_dir)`: mosaic the tiles, compute slope and aspect on the mosaicked elevation, and write the layers.
- [x] The bundled test area runs with no network. Since 2026-11-29 this is `main.py`, which calls the building blocks step by step; `run_subset` was removed.
- [x] Time one tile, measure its download size, and estimate the full run before starting it. Measured: 91 MB and about 3 minutes for one Old Trails tile; estimated 16 GB and 10 hours for all 270 tiles, at most 51 GB.
- [x] Check: `python main.py` finishes in 35 seconds and writes eleven layers (five fuel, three terrain, three from imagery).

**Task 1.7 Maps and Stop 1 check**
Files: `utils/plotting.py`

- [x] `plot_layer(array, grid, title, cmap, fires, path, buildings=None)`.
- [x] Run Old Trails and map each layer.
- [x] Check: no visible seams at tile edges; canopy height is near zero on the river and on open fields; in the Autumn Lane overlap, the 2019 and 2022 collections agree on canopy height to within about half a meter at a test location.

**Stop 1 is met when** the subset runs offline, the tests pass, and Old Trails has eight layers on disk.

### Stage 2. Stop 2: burn severity and the cell comparison (target Nov 29)

**Task 2.1 `optical/stac.py`**
Start from `prototypes/stac.py`.

- [x] `search_items(bbox_lonlat, start, end, max_cloud)` and `get_item(item_id, cache_dir)`.
- [x] `asset_href(item, name)`.
- [x] Check: a search of July 20 to Sept 30, 2026 with cloud under 5% returns both scenes named in the spec.

**Task 2.2 `optical/scene.py`**
Start from `prototypes/s2check.py`.

- [x] `read_band(href, grid)` returns the band's raw values on the grid. The image pixels line up with the grid, so it is a plain windowed read with no resampling. `read_reflectance(href, grid)` multiplies by 0.0001. The catalog has already applied the −0.1 offset to both scenes, so it is not applied again.
- [x] `clear_mask(scl)` and `water_mask(scl)` from the scene classification band.
- [x] Add the clipped bands for the test subset to `data/subset/`.
- [x] Check: reflectance lies between 0 and 1; the array shape equals the grid shape.

**Task 2.3 `optical/indices.py`**

- [x] `nbr(nir, swir)`, `dnbr(nbr_pre, nbr_post)`, `severity_class(dnbr)`. Take the class breaks from Key and Benson (2006) and cite them in the docstring.
- [x] Check (`tests/test_indices.py`): hand-computed values. On the real scenes, land outside the perimeters averages about −0.04 with a standard deviation near 0.12, and the share of each fire at 0.27 or above is about 54% (Fairview), 44% (Old Trails), and 36% (Autumn Lane).

**Task 2.4 Optical pipeline**
Files: `workflow.py`

- [x] `run_optical(event, out_dir, cache_dir)` writes `dnbr.tif`, `severity.tif`, and `water.tif` on the shared grid.
- [x] Check: the burn scars match the three perimeters on a map. Compare the Autumn Lane severity classes with the state soil burn severity map and report the agreement.

**Task 2.5 Lidar for the other two fires**

- [x] Run `run_lidar` for Fairview and Autumn Lane.
- [x] Check: every cell inside a perimeter has a lidar year recorded; the cell table later shows which collection each cell used.

**Task 2.6 Cell table and tests**
Files: `analysis.py`

- [x] `cell_table(layers, grid, fires, exclude)`: one row per cell whose center is inside a perimeter, leaving out cells that touch a footprint, water, and cloud. Columns: `cell_id`, fire, lidar year, the five fuel metrics, slope, dNBR, severity class.
- [x] `rank_correlations(table, predictors, outcome)` per fire.
- [x] `cross_fire_r2(table, predictors, outcome)` and `cross_fire_auc(table, predictors, outcome)`: fit on two fires and score on the third, for each of the three fires. Two plain functions in place of one function with a mode. The models leave out canopy base height, which is undefined where there is no canopy.
- [x] Check (`tests/test_analysis.py`): a made-up table where one predictor drives the outcome gives a high score, and a shuffled outcome gives a score near chance.

**Stop 2 is met when** `cells.csv` exists for all three fires and the cell results table and plots are written.

### Stage 3. Stop 3: the building comparison (target Dec 5)

**Task 3.1 `buildings.py`: footprints and labels**
Start from `prototypes/dl_damage.py` and `prototypes/byfire.py`.

- [x] `read_buildings(path)` returns `building_id`, damage status, and footprint in UTM, with address and parcel fields dropped. `label_fires(buildings, fires)` adds the fire each building is in.
- [x] `spacing(buildings, all_buildings)`: distance to the nearest building and the number within 30 m, measured against all 4,372 footprints.
- [x] Check: 1,623 buildings inside the perimeters, 910 destroyed and 655 undamaged; by fire, 1,027, 435, and 161.

**Task 3.2 `buildings.py`: rings**

- [x] `in_ring(x, y, footprint, inner, outer, bearing=None, width=None)` returns a true/false array. With no bearing, the full ring is used.
- [x] `ring_metrics(points, buildings, rings)`: the five fuel metrics for each building in the 0–10, 10–30, and 30–100 m rings.
- [x] Check (`tests/test_buildings.py`): for a 10 m square footprint, evenly spaced points give ring areas within 2% of the geometric answer; `bearing=90, width=90` keeps about a quarter of the ring, all of it east of the footprint.

**Task 3.3 Building pipeline**
Files: `workflow.py`

- [x] In the tile loop, ring metrics are computed for the labelled buildings whose center is in the tile. Every tile is read with a 150 m margin, so the outer ring is complete for buildings near a tile edge.
- [x] Write `buildings.csv` with `building_table` in `analysis.py`: `building_id`, fire, damage, slope at the building, spacing, ring metrics.
- [x] Check: one row per building inside the perimeters; no building is missing ring metrics without a recorded reason.

**Task 3.4 Building test**
Files: `analysis.py`

- [x] Logistic regression on destroyed versus undamaged, scored by AUC with `cross_fire_auc`.
- [x] Three models: spacing only (baseline), fuel only, fuel plus spacing.
- [x] Check: the baseline and full models are scored on the same held-out buildings, and the result table lists every train and test combination.

**Task 3.5 Figures and summary**

- [x] Maps: each fuel layer, dNBR, and the zoom view with buildings coloured by outcome (blue survived, orange destroyed, as in the slides).
- [x] Plots: each metric by severity class; AUC by model and held-out fire. They are in a new module, `figures.py`.
- [x] `summary.csv` with the numbers in section 2.
- [ ] Check: every figure states its fire, date, and units, and none shows an address. Met except that the whole-event layer maps show the fires as outlines without naming them; three names do not fit in a one-line title.

**Stop 3 is met when** `buildings.csv` exists and the three-model comparison is written.

### Stage 4. Package and submit (Dec 6–13)

**Task 4.1 README and clean install**

- [x] README: what the package does, install, run the subset, run a full fire, outputs, data credits, AI disclosure.
- [x] Check: in a fresh environment on Windows (not WSL), `pip install .` then `python main.py` runs with no network. Passed on 2026-11-29 with Python 3.14.

**Task 4.2 Final slides and report**

- [ ] Slides from the proposal deck, updated with results and the weather limitation.
- [ ] Report, three pages single-spaced: background, problem, design, implementation, accomplishments, challenges, the weather limitation, and the disclosure of AI assistance, libraries, and data sources.

**Task 4.3 Submission**

- [ ] Zip the slides with `pyproject.toml`, `README.md`, `main.py`, `run_spokane.py`, `fuelscape/`, and `tests/`. Leave out `data/spokane_2026/`, `prototypes/`, `docs/`, `cache/`, and `output/`.
- [ ] Check: unzip to a new folder, repeat the Task 4.1 check, and confirm the zip is under 30 MB.
- [ ] Submit the zip and the report separately by Dec 14, 17:00.

**Stretch, only if Stop 3 is done before Dec 3.** The upwind-sector comparison in spec section 2.7: one wind direction per fire from the station records, fuel metrics in the upwind 30–100 m sector added as predictors, AUC compared with and without them.

---

## 6. The project is complete when

- [x] `python main.py` runs offline from a clean install.
- [x] All tests pass (65 tests).
- [x] The outputs exist for all three fires: nine lidar layers, three optical layers, `cells.csv`, `buildings.csv`, `summary.csv`, and the figures.
- [x] Each question in section 2 is reported as supported, not supported, or mixed (section 6a).
- [ ] Every row of the requirements checklist in spec section 2.9 is met.
- [ ] The zip and the report are submitted.

## 6a. Results of the full run (2026-11-29)

All 278 tiles of the three fires were processed: 3.8 billion points read, 11 GB downloaded, about four hours of tile processing. No tile was skipped. Three Autumn Lane tiles fell below 95% ground coverage in both collections and used the better one (82%, 96%, 99%). Outputs are in `~/fuelscape_runs/output/spokane_2026`, with a copy of the tables and figures in [results/spokane_2026/](results/spokane_2026/).

| | Cells | Buildings |
|---|---|---|
| Size | 95,817 cells | 1,623 buildings; 1,565 destroyed or undamaged in the models |
| Main numbers | Ladder fuel density and understory density correlate with dNBR at 0.17 to 0.38 in every fire, always positive. Held-out R²: 0.16 (Old Trails), 0.13 (Autumn Lane), −0.11 (Fairview) | Mean AUC: spacing only 0.527, fuel and terrain 0.609, both 0.604. Gain of the full model over spacing: 0.077 |
| Result by the section 2 thresholds | Mixed. The two strongest metrics reach 0.2 in two fires but 0.18 and 0.17 in Fairview | Supported. The gain is above 0.03 |

- The building models are weak in absolute terms: AUC is about 0.6, where 0.5 is chance.
- Spacing alone scores below chance on Old Trails (0.42), so the spacing pattern learned on the other two fires runs the other way there.
- State soil burn severity check, Autumn Lane: mean dNBR is 0.01 in the state's "very low or unburned" class, 0.23 in "low", 0.78 in "moderate", and 1.01 in "high" (`prototypes/compare_baer.py`).
- A few cells along the river show negative canopy heights (11 cells below −2 m), because the ground surface over water is filled in from the nearest bank. One such cell is in the cell table.

## 7. Deviations log

Record changes of scope, method, or data here, with the date and the reason.

| Date | Change | Reason |
|---|---|---|
| 2026-11-09 | `grid.py` moved into `utils/`; `utils/crs.py`, `raster.py`, `download.py`, `plotting.py` and top-level `fires.py` added to the spec's package tree | Shared behavior between the subpackages is kept in `utils/` |
| 2026-11-09 | `scipy` and `pandas` added to the module list | Ground-surface sampling, rank correlation, tables |
| 2026-11-16 | Cross-fire test fits on two fires and scores on the third; cell model is OLS scored by R²; lidar is read at full density everywhere, and the density test (old Task 3.3) is removed | Decisions by Robert; simplicity first |
| 2026-11-29 | `Grid` is a plain class with `grid_bounds` and `grid_transform` functions, not properties | Simplicity rules |
| 2026-11-29 | Image bands are read with a plain window and no resampling; the −0.1 reflectance offset is not applied | The image pixels line up with the grid; the catalog has already applied the offset to both scenes |
| 2026-11-29 | Elevation comes from `mean_elevation` of the ground surface, not from `cell_metrics` | Gives a value in every cell, including under buildings, so slope is defined at buildings |
| 2026-11-29 | Every tile is read with a 150 m margin | One code path; the outer ring is measured from the footprint's edge, and footprints reach up to 43 m from their center |
| 2026-11-29 | Collection choice falls back to the collection with the most ground coverage when none reaches 95% | River tiles and survey edges never reach 95% |
| 2026-11-29 | `cross_fire` became `cross_fire_r2` and `cross_fire_auc` | A function with a mode argument does two jobs |
| 2026-11-29 | The models leave out canopy base height; rank correlations keep it | It is undefined where there is no canopy and would drop most rows |
| 2026-11-29 | The three building models are scored on the same buildings: rows missing any predictor are dropped once | Plan Task 3.4 check |
| 2026-11-29 | The test subset is a second event file run through the same functions; lidar thinned to 8 points/m², 18 MB | One pipeline for the subset and the full run |
| 2026-11-29 | `fires.py` repairs the Old Trails perimeter, which overlaps itself in the source file | Its area was 9% too large without the repair |
| 2026-11-29 | `label_fires` added to `buildings.py`; `building_table` added to `analysis.py`; `mean_elevation` added to `ground.py`; `write_lidar_layers` added to `workflow.py` | Needed by the pipeline |
| 2026-11-29 | The downloader writes straight to the cache with no temporary file, and waits 5 seconds between tries | Simplicity rules. If a run is interrupted mid-download, delete the last file in the cache |
| 2026-11-29 | The 2022 lidar collection also holds class 9 (water) and class 20 points | Found during the build; they are treated as non-ground returns |
| 2026-11-29 | One buildings map per fire, zoomed to that fire, in place of one map of the whole event | Footprints vanish on a map 24 km wide |
| 2026-11-29 | Result figures are in a new module, `figures.py`; `cell_result` and `building_result` added to `analysis.py`; `summary.csv` also lists each metric's largest correlation | Task 3.5 |
| 2026-11-29 | Tiles within one cell of a perimeter are also processed: 278 tiles, up from 270 | Slope needs a neighbour on each side; without them 6 cells and 2 buildings had no slope |
| 2026-11-29 | Address-free copies of the perimeter and building files ship inside the package (`fuelscape/data/spokane_2026/`) | The full event can be run from the submitted zip |
| 2026-11-29 | `ept_info` and the `size` argument of `tiles` removed | Nothing called them |
| 2026-11-29 | `stac.search_items` removed. The two scene ids are fixed in the event file | Nothing in the pipeline called it; decided by Robert for simplicity |
| 2026-11-29 | `main.py` is a worked example: seven numbered steps on the bundled test area, calling the building blocks directly, with the modeling as a brief last step framed by the missing wind. The full event moved to `run_spokane.py`. `workflow.py` lost `run_subset` and the two subset branches | The project is about the package; `main.py` should show how it is used. Decided by Robert |
| 2026-11-29 | `drop_building_points` is a public function in `buildings.py` | `main.py` calls it |
| 2026-11-29 | The saving helpers (`save_layer`, `save_table`, `save_results`) and the layer unit and colormap tables are in a new `utils/save.py`; `main.py` and `workflow.py` both use them. `brief_look` in `main.py` is now `correlate_fuel_with_outcomes` | Asked by Robert: `main.py` holds the example's steps, not general helpers |
