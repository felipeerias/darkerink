# Which finite-drop measurements can distinguish the solvers?

This study records the first measured shader builds. The subsequent directional solver revision passes the five pigment-budget regressions identified here. [Pigment exchange revision](pigment-exchange.md)

On the common prescribed drop, the unsplit solver gives a closer early surface-water field and a closer final pigment distribution than the nominal directional sweeps. This ordering survives the last four combinations of space and time refinement on both prescribed doses. Some observables are much less decisive. At 8 s the position of the wet edge gives little separation, and at 150 s the dry image alone leaves the ranking sensitive to the observation grid. These findings concern the equations and materials in the pilot. The physical validation of a named paper belongs to the material studies. [Numerical results](measurements/drop-ordering.csv) · [Material evidence](../../research/evaluation-foundation.md)

## From the first wet edge to the dry pigment

Errors are relative to the finest CPU run with the initial 0.4 mm cell densities held fixed. Field error is the area-integrated absolute difference in µg. The radius encloses 90% of the remaining surface water around the prescribed drop centre. A lower error can separate the two candidates on one observable while leaving others open.

| Canonical drop | Directional sweeps | Unsplit | Last CPU change in time / space | Observed separation |
|---|---:|---:|---:|---|
| Surface-water field at 2.5 s | 23.621 µg | 2.595 µg | 1.182 / 1.193 µg | Unsplit |
| Surface-water radius at 2.5 s | 0.177 mm | 0.038 mm | 0.008 / 0.014 mm | Unsplit |
| Surface-water radius at 8 s | 0.052 mm | 0.042 mm | 0.003 / 0.011 mm | Unresolved |
| Deposited pigment field at 150 s | 0.509 µg | 0.208 µg | 0.025 / 0.096 µg | Unsplit |
| Pore-origin deposit field at 150 s | 0.075 µg | 0.015 µg | 0.004 / 0.006 µg | Unsplit |
| Dry image RMS at 150 s, 0–255 levels | 6.64 | 3.39 | 0.36 / 1.52 | Unresolved |

Both candidates retain the prescribed 3.8 µg of dry pigment within 0.000002 µg. They place different amounts in pigment last bound from pore water. The finest fixed-source CPU produces 0.438 µg in that subset, the sweeps 0.497 µg and the unsplit solver 0.433 µg. At 150 s the surface is dry and its radius is undefined. On the displaced dose the early surface-water field errors are 16.621 and 2.476 µg, and the final deposited-field errors are 0.564 and 0.236 µg. [Per-observable results for both doses](measurements/drop-ordering.csv)

## How the references were varied

The study crosses three spacings (0.4, 0.2, 0.1 mm) with six maximum steps (1.25 s divided by 1, 2, 4, 8, 16 and 32). It observes the same physical times through 150 s on each grid. Two initial conditions distinguish transport error from source geometry.

- **Fixed cells.** Subdivide each original cell and copy its density to all its children. This reproduces the exact piecewise-constant field supplied to both GPU solvers.
- **Native disk.** Rasterise the prescribed physical circle independently on each mesh with the existing source quadrature. On the canonical finest grid this choice alone changes the initial surface field by 1.347 µg and the field at 2.5 s by 2.299 µg. Both sources contain 135 µg of water.

All comparisons integrate fine fields back to the 40 × 30 observation grid. The study records both mobile pigment reservoirs, total deposit and its pore-origin subset. It renders restricted pigment mass with the single-pigment optical model and compares it with the actual GPU image. It measures the 50%, 90% and 95% mass radii, axial spans, centroid displacement and contrast between x and y variances for surface water, pore water and both deposit fields. A radius uses exact disk–cell intersection areas sampled every 0.0125 mm and linear interpolation within that bracket. Normalised shapes are omitted below 1% of the relevant supplied water or pigment mass. Wet areas at 0.1, 1 and 5 µg/mm² are reported on both native and observation grids as threshold-sensitive diagnostics. [Experiment implementation](drop_refinement.py)

The **separation screen** requires passing controls at the checkpoint, the same lower-error candidate on the finest two spacings crossed with the finest two steps, and positive last changes in each direction at most two-thirds the previous changes. The difference in candidate errors on the finest run must exceed twice the sum of those last changes. The multiplier describes a sensitivity screen on the sampled grids. It provides neither an extrapolated continuum error bound nor an acceptable error for a painting. Equal errors, weak contraction, vanishing mass and ambiguous rankings are reported explicitly. [Numerical screening data](measurements/drop-ordering.csv)

## Can the measurements catch wrong physics?

Two deliberately perturbed CPU runs use the finest grid, the fixed source and the same observational comparison. A perturbation is detected when its distance from **each** of the four finest references exceeds the same numerical margin on a contracting observable.

- Changing the crossgrain pore mobility ratio from 0.65 to 1.0 passes mass conservation. The directional variance of **pore water at 8 s** detects the error on both doses. On the canonical case its smallest measured change is 0.00681 against a margin of 0.00340. Directionality in the dry pore deposit also detects it on the canonical dose. The displaced dry deposit is less discriminating.
- Increasing surface diffusivity by 10% is detected by the surface-water field at 8 s on both doses. On the canonical dose the minimum difference is 1.683 µg against a margin of 0.673 µg. The dry observations alone do not detect it under this screen.

These controls identify which times and fields deserve a place in an optimisation loop. A conserved final mass or a single dry image would miss both mechanisms. [Negative controls and detection margins](measurements/drop-negative-controls.csv)

## Cost during 1.5 seconds of wet spreading

The RTX A1000 replay now covers injection at 1 s through the first wet observation at 2.5 s on three resolutions. Each timing is the median of seven completed replays, including three scheduled renders. Each solver receives the same native input as its partner at that resolution. The solver step divisor changes only its maximum step. The independent CPU scoring clock, physical schedule, renderer and conservation limits stay fixed. The following field errors are relative to a CPU replay at the **same resolution** with the nominal maximum step divided by 256.

| Canonical drop | Candidate / step divisor | Median | Surface-water field error | Pigment conservation |
|---|---|---:|---:|---|
| 40 × 30 | Sweeps / 8 | 3.9 ms | 2.498 µg | Pass |
| 40 × 30 | Unsplit / 1 | 1.6 ms | 2.098 µg | Pass |
| 160 × 120 | Sweeps / 8 | 5.5 ms | 7.450 µg | Pass |
| 160 × 120 | Unsplit / 1 | 6.3 ms | 0.283 µg | Pass |
| 320 × 240 | Sweeps / 8 | 16.2 ms | 23.856 µg | Pass |
| 320 × 240 | Sweeps / 128 | 239.1 ms | 0.211 µg | Fail |
| 320 × 240 | Unsplit / 1 | 58.4 ms | 0.223 µg | Pass |

All five measured sweeps configurations with divisors 32 or 128 failed the pigment budget. At 40 × 30 with divisor 32, the discrepancy was 0.00000434 µg against the original 0.00000191 µg limit. At 320 × 240 the last CPU time halving alone changes the canonical surface-water field by 0.211 µg. Differences of the size of the last two errors in the table consequently need a tighter reference. Divisor 8 for sweeps and the default unsplit setting passed all three displaced wet windows. Two additional displaced runs through 150 s passed the controls, with final pigment residual magnitudes of 0.00000151 µg (40 × 30 sweeps / 8) and 0.00000303 µg (160 × 120 unsplit / 1). The changed source is a repeatability check using a known perturbation. A previously unseen input is still needed for promotion. These runs establish cost at measured error on one GPU. A speed winner at equal quality remains open. [All samples, scores and conservation limits](measurements/wet-window.csv) · [CPU time sensitivity](measurements/wet-window-cpu.csv) · [Build and adapter](measurements/wet-window-builds.json)

## Where pigment goes missing

Six short hardware replays isolate mechanisms on the canonical 40 × 30 drop with divisor 32. The signed residual is supplied pigment minus the sum of surface, pore and deposited pigment. Every run starts with the same input-rounding residual of −0.029 × 10⁻⁶ µg. The limit at 2.5 s is 1.906 × 10⁻⁶ µg.

| Enabled mechanisms | Sweeps residual (10⁻⁶ µg) | Unsplit residual (10⁻⁶ µg) |
|---|---:|---:|
| Full model | +4.345 | +0.138 |
| All local mechanisms, lateral flow off | +5.290 | −0.559 |
| Lateral flow only | −0.955 | +0.022 |
| Pigment capture only | +4.880 | +0.201 |
| Infiltration only, including filtration | −0.364 | −0.343 |
| All mechanisms off | −0.029 | −0.029 |

Capture alone reproduces the directional solver's failure. With this configuration all the suspended pigment starts in the surface reservoir, the capture rate is constant, and every unit lost from suspension must enter the deposit. This supplies a small regression for a change to the GPU exchange arithmetic. The unsplit solver passes all six at the same maximum step. [Control implementation](pigment_controls.py) · [Measured residuals](measurements/pigment-controls.csv)

## Reproduce and extend

Start with complete canonical and displaced GPU runs using the [pilot commands](README.md#run-the-comparison). The following example uses fresh output directories. Add `--windowed` to browser commands when the physical adapter needs a desktop display. The CPU study also runs by itself when candidate exports are omitted.

```sh
export OPENBLAS_NUM_THREADS=1
python -m benchmarks.webgpu.drop_refinement /tmp/drop-study --jobs 4 \
  --candidate-run /tmp/ink-gpu/sweeps/finite-drop --candidate-run /tmp/ink-gpu/unsplit/finite-drop
python -m benchmarks.webgpu.drop_refinement /tmp/shift-study --shifted --jobs 4 \
  --candidate-run /tmp/ink-shift/sweeps/finite-drop --candidate-run /tmp/ink-shift/unsplit/finite-drop
python -m benchmarks.webgpu /tmp/wet-s8 --browser chromium --case finite-drop --until 2.5 \
  --scale 4 --candidate sweeps --solver-step-divisor 8 --repeat 7
python -m benchmarks.webgpu /tmp/wet-u --browser chromium --case finite-drop --until 2.5 \
  --scale 4 --candidate unsplit --repeat 7
python -m benchmarks.webgpu.wet_window /tmp/wet-scores \
  /tmp/wet-s8/sweeps/finite-drop /tmp/wet-u/unsplit/finite-drop
python -m benchmarks.webgpu.pigment_controls /tmp/capture.csv --browser chromium --candidate sweeps
```

The CPU study writes checkpoint observables, successive changes by axis, source sensitivity, negative controls and, when supplied, candidate scores and ordering. The wet-window comparison reads finished browser runs and computes the same-grid CPU steps /64, /128 and /256 once per dose and resolution. The pigment diagnostic writes all six results and exits with status 1 if any residual exceeds the existing limit. For the next solver revision, test computing a single transferred pigment quantity for both sides of capture, then verify release and the full wet-to-dry sequence. For the next material extension, use two prescribed overlapping pigment doses with separate species budgets and an optical overlap check before adding the timed blue and yellow brush paths. [Crossed-stroke input](../scenes/wet-cross-flat.json)
