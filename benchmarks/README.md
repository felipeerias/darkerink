# CPU evaluation bench for watercolour and Japanese ink

The bench compares published material observations, numerical limits and refinements, and frozen CPU field replays. The 17 controlled scenes contain 117 physical-time checkpoints. Each input specifies a mark, drop, material preparation or dry sheet with known dimensions. A future implementation can be faster, match the CPU fields closely and still reproduce a documented error against experiment. Read the three results together. [Material evidence and scope](../research/evaluation-foundation.md) · [Experimental scores](evidence/README.md) · [Scene definitions and paired controls](scenes/README.md)

## Reproduce and check

Run from the repository root with Python, NumPy, SciPy and Pillow. The frozen scene comparisons run offline. A full run exports cell fields as compressed NumPy archives, plain JSON manifests, mass CSVs and a one-pixel-per-cell RGB PNG at every specified time.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m benchmarks.tools.evidence > /tmp/darkerink-evidence.json
python3 -m benchmarks list
python3 -m benchmarks run /tmp/darkerink-run
python3 -m benchmarks check /tmp/darkerink-run --report /tmp/darkerink-errors.json
python3 -m benchmarks refine > /tmp/darkerink-refinement.json
python3 -m reference.cases.painting.column_drying
```

The standard CPU unit suite also replays every scene against the frozen fields. It exercises the same check as the CLI in a temporary directory. [Regression test](tests/test_frozen_bench.py)

Use `--case wet-cross-tooth` on `run`, `check`, `refine` or `time` to select one case, or repeat `--case` to select several. Keep `holdout-asymmetric` out of parameter selection. It is a reserved combination of scripted mechanisms; experimental holdouts have their own splits in the original studies. The gallery and its rendering scripts are independent of every scene and score.

### Comparing another backend

The [WebGPU transport pilot](webgpu/README.md) runs two candidate solvers in Chromium and exports v1 checkpoints through this contract.

Replay the scene and export each observation in the [version 1 checkpoint format](contract/v1/README.md). The comparator verifies physical time, coordinates, species, inventory and optical layer accounting, and compares both fields and RGB. Its exit code describes same-grid CPU replay. Per-checkpoint errors and the numerical refinements below inform future quality targets for other backends.

### Numerical sensitivity

`refine` holds the material, inputs and observation times fixed. It halves the time steps, then halves cell spacing at the shorter time step. Fine cells are area-averaged back onto the original observation grid. It reports integrated displacement of both water stores and retained pigment per species, budget residuals and display RMSE averaged over all pixels and channels. The refinement driver averages fine **encoded RGB** pixel values for this particular image diagnostic. A difference at the instant of deposition can reflect source rasterisation or nonlinear colour conversion before any transport has occurred. [Refinement calculation](tools/refinement.py)

For example, the wet crossing on flat paper changes by at most 0.59 RGB levels RMS when the steps are halved and 2.28 levels when the grid is refined at the shorter step. For the partly prewetted pore case the corresponding peaks are 5.07 and 6.08 levels. A single absolute RGB tolerance would assign different significance to the same error in these two cases. The uniform-column control independently quantifies how integration changes the depth at which colour binds across film extinction. Use `refine --summary` to reproduce the 34-row CSV. [All refinement results in summary](expected/cpu-v1/refinement.csv) · [Column equations, solution and residuals](../reference/cases/painting/column-drying.md)

### Performance workloads

The [performance workloads](performance/README.md) time CPU construction, stepping and rendering separately with the same material, actions and observation times as the correctness bench.

### Frozen inputs and provenance

The [manifest](expected/cpu-v1/manifest.json) records the source revision, numerical runtime and SHA-256 of the scene files, core model files and archive. The canonical scene files also run individually through `reference.painting`. The ZIP contains only project-generated numerical arrays, observations and previews. Re-running the bench reads the frozen expectations. To reconstruct a candidate set for review from committed model code, generate it separately and compare its manifest and archive before replacing any baseline.

```sh
OPENBLAS_NUM_THREADS=1 python3 -m benchmarks freeze /tmp/darkerink-rebuilt-fixtures
```
