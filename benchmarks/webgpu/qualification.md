# Numerical qualification of a transport candidate

Run this from a checkout with Chromium and the reference dependencies. Each campaign requires a fresh directory. Repeat `--candidate` to compare several solvers at the same maximum step. Set `--software` for SwiftShader checks or `--windowed` to access the desktop GPU.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m benchmarks.webgpu /tmp/qualification --campaign --windowed \
  --candidate sweeps --solver-step-divisor 8 --repeat 7
python3 -m benchmarks.webgpu.drop_quality /tmp/regenerated-drop-targets.npz
```

The second command independently reconstructs the [CPU archive](drop-targets.npz). Generating the archive takes considerably longer than loading it. The runner checks its SHA-256 and matches the complete scene by digest. The browser receives the prescribed raster and material parameters. The numerical targets stay in Python.

## What qualifies

`comparison.json` reports each candidate's status, analytical failures, device, build and input hashes, explicit solver and renderer allocations, and all warm timing samples. Per-case `evaluation.json` reports the individual limits and errors. A campaign succeeds only if every selected candidate qualifies. For development, a single replay exits according to its basic controls and prints the separate quality verdict. This allows investigation of incomplete or different workloads.

The **fixed-drop-v1** profile requires the dry sheet and flooded-column controls, all 50 analytical pigment observations at the selected maximum step, and three complete drops on the 40 × 30 grid. The third input was reserved after the initial solver work. It uses a 1.29 mm radius at (10.73, 4.62) mm, 111.25 µg of water and 2.95 µg of ultramarine. It is now a regression case. Reserve another input before selecting a future winner.

For every drop, check blank paper and the exact initial footprint. Check conservation, nonnegative inventories, deposit subsets, wet evolution and the independent spectral render. At 2.5, 8, 25 and 150 s compare six integrated absolute field errors, RGB RMSE, the surface radius enclosing 90% of the water and the directional variance contrast of pore water. Shape requires 1% of the supplied water in the relevant reference reservoir. The absolute field checks apply throughout drying.

The engineering target is the accuracy of a CPU replay with eight time subdivisions on the observation grid. We chose it as a reproducible intermediate target in the [refinement series](drop-study.md). It defines one cost comparison at a stated quality. Keep the frozen CPU compatibility score and [physical residuals](../evidence/README.md) alongside it.

For each metric and physical time, perform two comparisons. Keep the input piecewise constant under subdivision and area-average densities back to 0.4 mm before rendering.

| Comparison | Target | Previous refinement |
|---|---|---|
| Time | 0.4 mm, nominal step / 32 | 0.4 mm, step / 16 |
| Space | 0.1 mm, step / 32 | 0.2 mm, step / 32 |

The allowed error against each target equals the CPU /8 error against that target plus the change from the previous refinement and a rounding allowance. For fields the allowance is the existing mass screen at the observation time, for RGB one digital level in one channel of one pixel expressed as RMS, and for shapes one float32 epsilon times the larger of one and the baseline error in the reported units. The last change measures sampled numerical sensitivity. It supplies no continuum error bound.

Agreement on both comparisons gives a pass or a failure. Disagreement gives an unresolved metric. Any failure excludes the build, and any remaining uncertainty keeps it pending. A grid, dose or clock outside the archive also stays unresolved. This prevents a speed claim based solely on a conserved final image. The regression suite moves an otherwise correct wet frame by one cell, removes pore anisotropy and increases film diffusivity by 10%. All three preserve mass and fail qualification. [Scoring](drop_quality.py) · [Negative controls](../tests/test_webgpu_pilot.py)

## Pigment arithmetic

At a permanent capture rate of 13.01/s the original unsplit solver's first 1.25 s step left about 8.66 × 10⁻⁸ of the suspension. Subtracting the captured amount lost precision in the remaining mobile pigment. At 2.5 s the integrated relative error was 24.5% on SwiftShader against a 0.1% limit, even with an acceptable total pigment inventory. The revision uses positive survival probabilities for nearly depleted reservoirs and shared net transfers for small exchanges. It passed all 250 SwiftShader observations at divisors 1, 8, 12, 32 and 128. [Exchange equations and assays](pigment-exchange.md)

## First hardware campaign

Chromium 158 on the desktop NVIDIA Ampere adapter ran the two builds serially. All six configurations passed the basic controls and all 300 analytical observations. The times are medians of seven warm replays including rendering, in milliseconds. One configuration met the full comparison target. [All samples, source hashes and verdicts](measurements/qualification.json)

| Solver | Step divisor | Original | Shifted | Reserve | Overall |
|---|---:|---:|---:|---:|---|
| Sweeps | 1 | 8.1 | 7.8 | 8.0 | Failed |
| Unsplit | 1 | 10.4 | 9.7 | 8.0 | Failed |
| Sweeps | 8 | 43.3 | 43.0 | 44.8 | Passed |
| Unsplit | 8 | 10.8 | 9.2 | 8.2 | Failed |
| Sweeps | 32 | 163.7 | 162.9 | 157.9 | Unresolved |
| Unsplit | 32 | 18.7 | 18.0 | 18.3 | Unresolved |

The /8 target favours methods with similar discretisation error to CPU sweeps. At /32 the directional candidate closely matched the time-refined fields, yet its early pore-water error against the spatial target was 0.650 µg against a 0.605 µg limit. Further time subdivision alone can remove cancellation between spatial and temporal errors. Keep disagreements visible when choosing the eventual production method.

For the separate 320 × 240 wet window through 2.5 s, sweeps /8 took 16.6 ms with 23.856 µg surface-water error. Sweeps /128 took 230.7 ms at 0.211 µg and unsplit /1 took 55.4 ms at 0.223 µg. All three passed conservation. The last same-grid CPU step halving changed that field by 0.211 µg. The two smallest errors remain too close to rank. Use the [wet-window commands](drop-study.md#reproduce-and-extend) at scale 8 to repeat this measurement.
