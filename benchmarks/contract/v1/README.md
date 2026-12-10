# Painting v1 checkpoint contract

A backend consumes a [scene JSON](../../scenes/README.md) and exports one directory named for that scene. The scene uses millimetres, seconds and micrograms. Position coordinates are (x, y) measured right and down from the top-left corner of the page. The observation grid is cell-centred with square cells of side `spacing_mm`. A solver using another mesh can export conservative cell averages on this grid. [Scene inputs and CPU API](../../../reference/painting-v1.md#run-a-scene-or-embed-the-cpu-model)

## Observation clock

Export exactly the physical times in `observations_s` in order. An impulse scheduled at an observation has already occurred, simultaneous impulses run in input order, and a brush has delivered through the observation time. Additional display frames must preserve the integration boundaries of the canonical replay. [CPU scene runner](../../../reference/painting.py)

## Run and frame files

| File | Contents |
|---|---|
| `run.json` | `model` set to `darkerink-painting`, version 1, the input scene, effective paper and colourant parameters, paint names, and the time-stamped observations and mass ledgers. Relief scenes also carry a measured relief summary. |
| `frame-NNN.npz` | One NumPy archive for each observation, indexed from zero. It contains scalar `time_s` and `spacing_mm`, a `paints` list and the arrays below. Species indices follow that file’s paint names. |
| `frame-NNN.png` | An 8-bit encoded sRGB image with one pixel per observation cell. |
| `observations.csv` | The CPU exporter also writes a compact mass ledger rounded to six decimals in µg. The comparator cross-checks the CSV if supplied. |

| Array | Axes | Units |
|---|---|---|
| `elevation_um` | y, x | Signed µm |
| `surface_water`, `pore_water` | y, x | µg/mm² |
| `surface_pigment`, `pore_pigment`, `deposited`, `pore_deposit` | paint, y, x | µg/mm² |
| `optical_layers`, `visible_optical_layers` | layer, paint, y, x | µg/mm² |

Integrating a mass density over all cell areas gives the corresponding ledger entry in µg. Pore-origin deposit is a subset of deposited paint. Physical glaze layers partition the total surface, pore and deposited pigment. The visibility-weighted layers discount the configured fraction of pigment in pores and pore-origin deposits. Layer indices run from bottom to top and include the current unsealed layer. The run records supplied, evaporated and lifted material, remaining brush inventories, and budget residuals at each checkpoint. [Frozen example](../../expected/cpu-v1/cpu-v1.zip)

## Comparing a candidate

From the repository root, run `python -m benchmarks check /path/to/exports --report /tmp/errors.json`. The comparator aligns pigments by name, checks the ledgers and field integrals, then reports integrated absolute error in µg and maximum local error in µg/mm² per field. It compares elevations and RGB separately. The default verdict uses the frozen CPU regression tolerances and exact 8-bit RGB. Another backend can use the exported error metrics to evaluate an approximation alongside the numerical sensitivity and physical evidence. [Comparator and tolerance values](../../tools/compare.py) · [Comparator tests](../../tests/test_bench_compare.py) · [Numerical sensitivity](../../README.md#numerical-sensitivity) · [Material evidence](../../evidence/README.md)
