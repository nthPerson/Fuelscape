# fuelscape: simplicity rules

The first design constraint of this project is that the code is simple and easy to read and reason about. A reader who has taken one Python course and has used numpy and pandas a little should be able to follow every function from top to bottom.

These rules apply to everything under `fuelscape/`, `tests/`, `main.py`, and `run_spokane.py`. Every implementer follows them. A separate reviewer checks them and nothing else.

When a rule and the plan disagree, the plan's list of functions wins on *what* to build and these rules win on *how* to write it.

## 1. Build only what the plan lists

- Write the functions the task names, with the arguments the task names. Private helper functions are fine when they make a function shorter or remove repeated code.
- No extra features, options, flags, keyword arguments, return values, or command-line switches.
- No code "for later". If the pipeline does not call it, it does not exist. The exceptions are the things the spec lists for a later weather package: the ignition point and time in the fire table, and the direction option on `in_ring`.
- Do not generalize. The package handles this project's case: UTM zone 11N, 20 m cells, three fires.

## 2. Plain Python

- Plain functions. The only class is `Grid`, and it has only an `__init__` that stores its values.
- Not allowed: inheritance, decorators, `@property`, generators and `yield`, `lambda`, closures and nested functions, `*args` and `**kwargs`, `async`, threads or multiprocessing, `functools` and `itertools`, the walrus operator, `match` statements, global mutable state, type hints, custom exception classes, `with` blocks other than opening a file or a rasterio dataset (`np.load` of a saved tile counts as opening a file).
- Data structures are lists, tuples, dictionaries, numpy arrays, and pandas DataFrames. A point cloud is a dictionary of numpy arrays. A layer is a 2-D numpy array.
- File paths are plain strings handled with `os.path` and `os.makedirs`. In tests, `tmp_path` is turned into a string with `str(tmp_path)` and joined with `os.path.join`.
- Imports sit at the top of the file, with no `import *`. Names from one module share one statement (`from fuelscape.lidar import ground_surface, read_laz`), wrapped in parentheses when it is long. The aliases are the standard ones: `import numpy as np`, `import pandas as pd`, `import geopandas as gpd`, `import matplotlib.pyplot as plt`.
- Each `__init__.py` lists the public names of its package (functions, and the constants `main.py` uses): `fuelscape/__init__.py` for the top-level modules, and one each for `lidar`, `optical` and `utils`. `main.py` and `run_spokane.py` import from these (`from fuelscape import read_fires`, `from fuelscape.lidar import read_laz`). Modules inside the package and tests import from the module that defines the name, such as `fuelscape.lidar.ept`, and never from `fuelscape`, `fuelscape.lidar`, `fuelscape.optical` or `fuelscape.utils` themselves. This keeps the package free of circular imports, because `fuelscape/__init__.py` imports `workflow`, which imports the rest.
- No `*` or `**` unpacking in a call (`f(*bounds)`). Unpack into named variables first.
- To sort by a field, pass a small named function as `key`.

## 3. Simple control flow

- `for` and `while` loops and `if` statements. Early `return` and `continue` are fine.
- At most three levels of indentation inside a function, counting the function's own body as level 0.
- A function does one job and fits on one screen (about 40 lines of code). Split it if it grows.
- A list comprehension is allowed when it has one `for`, at most one `if`, and fits on one line. Otherwise write the loop.
- No conditional expressions (`a if b else c`) nested or chained. No boolean flags that make one function do two different jobs. The two planned exceptions are the optional `bearing` and `width` on `in_ring`, and the optional `buildings` on `plot_layer`.
- One statement per line. No clever one-liners. Name intermediate results instead of nesting calls more than two deep: `len(np.unique(cell_id(grid, row, col)))` becomes two lines.
- Write every dictionary key out in full, so a search finds every use. No keys built from string pieces (`"bands_" + when`).
- A function that changes one of its arguments (adds a key to a dictionary, fills an array) says so in its docstring.
- Nothing in the package tells the bundled test area from the full event. `main.py` reads the bundled files directly and calls the building blocks step by step; `workflow.py` runs only the full event. `main.py` repeats the pipeline's lidar steps on purpose, so the reader sees each one, and a test checks that both give the same canopy height.

## 4. Minimal error handling

- Let errors raise. A traceback is the error message.
- No `try`/`except` anywhere except the retry loop in `utils/download.py`.
- No checking of argument types or shapes. No defensive `if x is None` guards for cases the pipeline never produces.
- Handle only the cases the data really contains, and say so in a comment: a cell with too few points returns `NaN`; a tile with no ground points is skipped.
- No `logging` module and no `warnings`. `print` is used for progress, and only in `workflow.py` and `main.py`.

## 5. Libraries

- Use only the libraries in `pyproject.toml`, and the most common, best-known function of each.
- numpy array operations are the right tool wherever a plain loop over points would be too slow, because the data has about a billion points. Each such line gets a comment saying what it does in plain words.
- Not allowed in numpy: `einsum`, stride tricks, structured arrays, `np.vectorize`, `np.frompyfunc`, masked arrays. Boolean masks, `argsort`, `unique`, and slicing are fine.
- Apply one boolean mask at a time and name the result before masking again. No `a[mask1][mask2]`.
- pandas: no method chains longer than two calls, no `apply` with a function, no multi-level indexes. Join tables with `merge` on a key column; pass `how=` only when rows can be missing, and say why in a comment.
- matplotlib: do not choose a backend. Figures are saved with `savefig` and closed.
- No new dependencies.

## 6. Naming and comments

- Names are full words: `canopy_height`, not `ch`. Loop counters `i`, `row`, `col` and coordinates `x`, `y`, `z` are fine.
- Prefer a library's named attributes to single-letter or positional ones: `dataset.bounds.left`, not `transform.c`.
- Thresholds and analysis settings are named constants in capitals at the top of the module (`MIN_POINTS = 20`), not written inline. Display settings passed by a named keyword (`figsize=`, `dpi=`, `linewidth=`, `color=`) stay inline, because the keyword already names them.
- Every module starts with a docstring: what the module does, and the line "Developed with AI assistance (Claude); reviewed by Robert Ashe."
- Every function has a short docstring. The first line is one short summary sentence on one line, saying what the function does or returns. What it takes, and the units, follow in the body. `test_` functions do not need a docstring; test helper functions do.
- A variable or argument does not share its name with a function in the same module. The one accepted exception is the `dnbr` argument of `severity_class`.
- A comment above each step says what the step does. Comments describe the code as it is, not its history.

## 7. No repeated code, and no early abstraction

- Code needed by both `lidar/` and `optical/` lives in `utils/`. `utils/` imports nothing from the rest of the package.
- A constant used by more than one module is defined once and imported. Tests import it too. Constants shared by `lidar/` and `optical/`, such as the CRS code, live in `utils/`. Pipeline settings that `main.py` also uses (`MARGIN`, `GROUND_CELL`, `CELL_PREDICTORS`) live in `workflow.py`. The layer tables `LAYER_UNITS` and `LAYER_COLORMAPS` live in `utils/save.py`.
- Do not wrap a single library call in a function of your own unless at least two places use it or the plan lists the function.
- Do not create a helper for something used once unless it makes a long function readable.

## 8. Tests

- Plain pytest functions with `assert`. Small made-up inputs whose answers can be worked out by hand.
- Allowed: `tmp_path` and `numpy.isclose`. Not allowed: other fixtures, `parametrize`, mocks, monkeypatching, test classes.
- No random numbers in tests, except in the analysis tests, where a seeded generator makes the made-up tables.
- Tests do not use the network.
- A test that needs real lidar uses the bundled test area and runs the lidar step as few times as possible. Everything else uses made-up arrays.

## What the simplicity reviewer reports

For each problem: the file and line, the rule broken, and the simpler code that should replace it. The reviewer does not ask for added features, added validation, or added tests, and does not judge whether the science is right. The verdict is PASS or FAIL.
