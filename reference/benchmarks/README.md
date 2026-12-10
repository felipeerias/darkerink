# CPU evaluation bench for watercolour and Japanese ink

The bench compares published material observations, numerical limits and refinements, and frozen CPU field replays. The 17 controlled scenes contain 117 physical-time checkpoints. Each input specifies a mark, drop, material preparation or dry sheet with known dimensions. A future implementation can be faster, match the CPU fields closely and still reproduce a documented error against experiment. Read the three results together. [Material evidence and scope](../../studies/reference/evaluation-foundation.md) · [Experimental scores](evidence.md) · [Scene definitions and paired controls](scenes/README.md)

## Reproduce and check

Run from the repository root with Python, NumPy, SciPy and Pillow. The frozen scene comparisons run offline. A full run exports cell fields as compressed NumPy archives, plain JSON manifests, mass CSVs and a one-pixel-per-cell RGB PNG at every specified time.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m reference.bench_evidence > /tmp/darkerink-evidence.json
python3 -m reference.bench list
python3 -m reference.bench run /tmp/darkerink-run
python3 -m reference.bench check /tmp/darkerink-run --report /tmp/darkerink-errors.json
python3 -m reference.bench refine > /tmp/darkerink-refinement.json
python3 -m reference.column_drying
```

The standard CPU unit suite also replays every scene against the frozen fields. It exercises the same check as the CLI in a temporary directory. [Regression test](../test_frozen_bench.py)

Use `--case wet-cross-tooth` on `run`, `check`, `refine` or `time` to select one case, or repeat `--case` to select several. Keep `holdout-asymmetric` out of parameter selection. It is a reserved combination of scripted mechanisms; experimental holdouts have their own splits in the original studies. The gallery and its rendering scripts are independent of every scene and score.

### Comparing another backend

Export a directory for each scene ID using the existing [Painting v1 file convention](../painting-v1.md#run-a-scene-or-embed-the-cpu-model). The [frozen archive](cpu-v1.zip) is an example. Scene actions use physical seconds and millimetres, a top-left origin, and water and species masses in µg. Fields are cell-average µg/mm² on a (y, x) grid, elevations in µm, colours in encoded sRGB. An impulse at a checkpoint is included in that observation and a brush contact has delivered through that time. Several impulses at the same instant run in input order. Reporting additional intermediate frames must not insert extra integration boundaries into the canonical CPU replay. [Scene runner](../painting.py)

The comparator reads `run.json`, the named arrays and RGB images, and aligns pigments by name. For each time and reservoir it reports both the integrated absolute field difference in µg and the largest local density difference in µg/mm². It checks delivered and remaining brush inventories, evaporated and lifted masses, pore-origin deposits, all physical and visibility-weighted glaze layers, and the rendered image. Pore-origin deposit already belongs to total bound mass. Old glaze layers partition the inventory and must not be added to that total again. A conservation check can pass even if pigment is displaced within the sheet. Adversarial tests move pigment and permute species to exercise both cases. [Comparator and CPU tolerances](../bench_compare.py) · [Comparator tests](../test_bench_compare.py)

The `check` exit code describes **same-grid CPU replay**. Its strict numerical tolerances and exact 8-bit RGB check are suitable for regression on this revision. The per-time errors are available independently of that verdict for compatible outputs. Set future production quality budgets from numerical sensitivity, measurement uncertainty and the intended material regime. Direct comparison currently requires the same physical observation grid. An implementation with a different internal mesh can export conservative cell averages on the agreed grid. For colour, declare how the linear spectral result was rendered and sampled.

### Numerical sensitivity

`refine` holds the material, inputs and observation times fixed. It halves the time steps, then halves cell spacing at the shorter time step. Fine cells are area-averaged back onto the original observation grid. It reports integrated displacement of both water stores and retained pigment per species, budget residuals and display RMSE averaged over all pixels and channels. The refinement driver averages fine **encoded RGB** pixel values for this particular image diagnostic. A difference at the instant of deposition can reflect source rasterisation or nonlinear colour conversion before any transport has occurred. [Refinement calculation](../paint_scene_check.py)

For example, the wet crossing on flat paper changes by at most 0.59 RGB levels RMS when the steps are halved and 2.28 levels when the grid is refined at the shorter step. For the partly prewetted pore case the corresponding peaks are 5.07 and 6.08 levels. A single absolute RGB tolerance would assign different significance to the same error in these two cases. The uniform-column control independently quantifies how integration changes the depth at which colour binds across film extinction. Use `refine --summary` to reproduce the 34-row CSV. [All refinement results in summary](refinement.csv) · [Column equations, solution and residuals](../column-drying.md)

### Performance workloads

```sh
OPENBLAS_NUM_THREADS=1 python3 -m reference.bench time --repeat 5 \
  --case dry-idle --case brush-turn-edge --case flooded-sheet --case holdout-asymmetric
OPENBLAS_NUM_THREADS=1 python3 -m reference.bench time --repeat 3 --grid-scale 2 --case wet-cross-flat
```

`time` measures construction, simulation and RGB rendering separately with a monotonic clock. It replays the same input and observation clock each time, renders at those checkpoints and excludes ZIP compression, file export and comparison. It records each sample, the median, environment and physical seconds advanced per stepping second. The first run is the first for that case in the current process. `--grid-scale` multiplies the cell count in each direction at the same physical sheet size. The default fixtures are small enough for routine regression. These CPU measurements establish how to run a fixed workload. Interactive latency, GPU memory, device limits and sustained frame times must later be measured on actual target devices.

### Frozen inputs and provenance

The [manifest](manifest.json) records the source revision, numerical runtime and SHA-256 of the scene files, core model files and archive. The canonical scene files also run individually through `reference.painting`. The ZIP contains only project-generated numerical arrays, observations and previews. Re-running the bench reads the frozen expectations. To reconstruct a candidate set for review from committed model code, generate it separately and compare its manifest and archive before replacing any baseline.

```sh
OPENBLAS_NUM_THREADS=1 python3 -m reference.bench freeze /tmp/darkerink-rebuilt-fixtures
```
