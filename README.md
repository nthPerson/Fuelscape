# fuelscape

`fuelscape` turns airborne lidar into maps of wildfire fuel structure, computes burn severity from before-and-after Sentinel-2 images, and tests whether the fuel that stood before a fire relates to what burned.

It was built to study three wildfires that burned around Spokane, Washington on August 1, 2026 (Old Trails, Autumn Lane, and Fairview). It asks two questions:

1. **Vegetated land.** Does fuel structure in a 20 m cell relate to that cell's burn severity?
2. **Buildings.** Among buildings the fire reached, did the fuel around a building separate those lost from those that survived?

GEOG 582 final project, Fall 2026. Robert Ashe.

## Quick start

Requires Python 3.10 or newer. From this folder:

```
pip install .
python main.py
```

`main.py` is a worked example on a small test area that ships with the package. It calls the package's functions step by step, so it also shows how to use them. It needs no internet connection and takes under a minute. The seven steps are:

1. **Study area.** Read the fire perimeter and the buildings, and make the 20 m grid.
2. **Lidar.** Ground surface, height above ground, the five fuel metrics, elevation, slope and aspect.
3. **Imagery.** NBR before and after the fire, dNBR, severity classes, and water.
4. **Cells.** The cell table: fuel, slope, dNBR and severity of each 20 m cell in the fire, leaving out footprints and water.
5. **Buildings.** Fuel in three rings around each building, and the spacing between buildings.
6. **Save.** The layers, the tables and the maps.
7. **Correlations.** Rank correlations of fuel with dNBR and with building loss. They show association only.

Results are written to `output/example/`:

| Folder | Contents |
|---|---|
| `layers/` | Eleven GeoTIFF layers on one 20 m grid |
| `tables/` | `cells.csv` and `buildings.csv` |
| `figures/` | One map per layer, and a map of canopy height with the buildings by outcome |

The test area is a 500 m square inside the Old Trails fire with 89 destroyed and 69 surviving buildings. Its lidar is thinned to 8 points per square meter to keep the package small.

## The full Spokane event

This command processes the three fires from public data. It needs an internet connection.

```
python run_spokane.py
```

- **Lidar step.** Downloads about 11 GB of lidar into `cache/` and takes about four hours for all three fires. Each 500 m tile is saved as it finishes, so a run that is stopped continues where it left off. If a run is stopped in the middle of a download, delete the newest file in `cache/` before starting again.
- **Optical step.** Reads the two Sentinel-2 scenes and takes a few seconds.
- **Analysis step.** Builds the tables, runs the tests, and draws the figures. It takes about 15 seconds.

Results are written to `output/spokane_2026/`: the saved lidar tiles in `tiles/`, twelve layers (the example's eleven and `lidar_year`), the tables with `rings.csv` and the rank-correlation tables, a map of each fire with its buildings, and one box plot per fuel metric. The cross-fire tests fit a model on two fires and score it on the third, so they need the full event. They add `cell_cross_fire.csv`, `building_cross_fire.csv`, `summary.csv`, and `auc_by_model.png`.

## What the package computes

**Layers** (20 m cells, UTM zone 11N)

| Layer | Meaning | Units |
|---|---|---|
| `canopy_height` | 95th percentile of first-return heights | m |
| `canopy_cover` | Share of first returns above 2 m | 0 to 1 |
| `canopy_base_height` | 10th percentile of heights above 2 m | m |
| `ladder_fuel_density` | Returns from 1 to 4 m as a share of returns below 4 m | 0 to 1 |
| `understory_density` | Returns from 0.5 to 2 m as a share of returns below 2 m | 0 to 1 |
| `elevation`, `slope`, `aspect` | Terrain from the lidar ground surface | m, degrees |
| `lidar_year` | Year of the lidar survey used | year |
| `dnbr` | Drop in the Normalized Burn Ratio from before to after the fire | unitless |
| `severity` | Burn-severity class from dNBR (Key and Benson 2006) | 0 to 4 |
| `water` | Water in the pre-fire image | 1 or 0 |

**Tables**

| Table | One row per | Main columns |
|---|---|---|
| `cells.csv` | Cell inside a fire perimeter | `cell_id`, fire, fuel metrics, slope, dNBR, severity (the full event also records the lidar year) |
| `buildings.csv` | Building inside a fire perimeter | `building_id`, fire, damage, fuel metrics in three rings (0–10, 10–30, 30–100 m), slope, spacing |

Every layer is a GeoTIFF on the same grid, and both tables carry an id column, so another program can add its own data to them.

## How the code is organized

```
main.py               worked example on the bundled test area
run_spokane.py        the full Spokane event
fuelscape/
    utils/            shared by the lidar and optical subpackages
        grid.py           the shared grid, cell ids, tiles
        crs.py            reproject points and bounds
        raster.py         read and write layers, rasterize shapes
        download.py       cached download with retry
        plotting.py       map a layer
        save.py           save layers with their maps, and tables
    lidar/            point-cloud stream
        ept.py            read a bounding box from a cloud lidar collection
        ground.py         ground surface, height above ground, slope and aspect
        metrics.py        fuel metrics from height-normalized points
    optical/          imagery stream
        stac.py           fetch a scene's record and band addresses
        scene.py          read a band onto the grid, cloud and water masks
        indices.py        NBR, dNBR, severity classes
    fires.py          fire table from the perimeter file
    buildings.py      footprints, damage labels, spacing, rings
    analysis.py       tables, rank correlations, cross-fire tests
    figures.py        result figures
    workflow.py       the full-event pipeline that run_spokane.py runs
    data/             event settings, Spokane inputs, test area
tests/                one test file per module
```

The code is deliberately plain: ordinary functions, one small class (`Grid`), simple loops, and very little error handling. A wrong input raises a normal Python error.

## Running on another fire

An event is a small JSON file like `fuelscape/data/spokane_2026.json`. It names a fire-perimeter file, a building-footprint file, one or more USGS 3DEP lidar collections, and the before and after Sentinel-2 scenes. File paths in it are relative to the JSON file's own folder. The package assumes UTM zone 11N.

## Tests

```
pip install ".[dev]"
python -m pytest
```

## Limitations

- **Weather is not included.** Wind drove these fires. The package measures how much fuel structure and terrain explain on their own, and it does not simulate fire spread.
- **Association, not cause.** The tests show whether fuel and outcome go together, not why.
- **Old lidar.** The surveys were flown in 2019 and 2022, four to seven years before the fire.
- **Preliminary damage data.** The building damage layer is labelled preliminary by its publisher.
- **Water.** Over water the ground surface is filled in from the nearest bank, so a few cells along the river show small negative heights. Water cells are left out of the cell table.

## Data sources

| Data | Source |
|---|---|
| Fire perimeters | National Interagency Fire Center, WFIGS interagency perimeters |
| Lidar | USGS 3D Elevation Program, public Entwine Point Tiles on AWS (`WA_NorthEast_2_B22`, `WA_DNR_3DEP_Processing_1_2019`) |
| Satellite imagery | Copernicus Sentinel-2 L2A, through the Earth Search STAC catalog |
| Building damage | City of Spokane GIS and Spokane County Emergency Operations Center, structure damage assessment |

The building and perimeter files shipped in `fuelscape/data/` keep only the fields the package reads. Street addresses and parcel numbers were removed.

## Disclosure

This package was developed with AI assistance (Claude, by Anthropic) for planning, writing, testing, and reviewing the code, under Robert Ashe's direction and review. Each module's first comment says so. The libraries used are numpy, scipy, pandas, laspy, requests, rasterio, shapely, pyproj, geopandas, scikit-learn, and matplotlib.
