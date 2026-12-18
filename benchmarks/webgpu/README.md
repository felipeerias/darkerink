# WebGPU transport pilot

Two candidate solvers advance water and pigment on paper in Chromium. They receive the same prescribed inputs and share a spectral renderer. The Python evaluator compares their output with the [v1 checkpoint contract](../contract/v1/README.md). [First measurements](results.md) · [Drop refinement, negative controls and wet-window costs](drop-study.md)

The directional solver's pigment transfer revision passes the five earlier conservation regressions. An independent analytical suite also checks capture, pore binding and release on rewetting. [Pigment exchange results and replay commands](pigment-exchange.md)

## Check the runtime

The [private browser runtime](../../webgpu/README.md) has a [standalone example](../../examples/webgpu/). The [consolidation report](consolidation.md) gives the tested combinations, hardware results and repeatable checks. Run `python3 -m benchmarks.webgpu smoke --ozone wayland` for a short GPU check on a Wayland desktop. Omit `--ozone wayland` for headless Chromium. Use `--software` for a separately labelled software run.

On longer controls, `--parallel` requests accelerated sweeps, spectral rendering with empty-cell shortcuts and strip raster where possible. Each report includes the effective `config` and `exclusions`. A clipped print needs the ordinary brush map even when its handle stays on the sheet. Use `--parallel --case wet-cross-margin` to run the full combination through drying.

## Measure complete frames

Use the [four fixed studies](pace/README.md) for work on interactive performance. They measure brush handling, water and pigment transport, spectral colour and canvas submission together. Each run saves the frame trace and checks four times against an independent CPU replay at the same resolution.

```sh
python3 -m benchmarks.webgpu pace --serve
python3 -m benchmarks.webgpu pace tmp/pace/first --width 960 --paced
```

## Check paper through drying

Use the [short studies](pace/README.md#change-the-paper) for visual comparisons. For longer runs, compare the two starting water layers with both solvers, then run the relief crossing with parallel sweeps. These three scenes use the original v1 illumination and retain the original strict CPU tolerances.

```sh
python3 -m benchmarks.webgpu tmp/pace/wetting --windowed --case prewet-surface --case prewet-pore
python3 -m benchmarks.webgpu tmp/pace/tooth --windowed --case wet-cross-tooth --candidate sweeps
```

The wetting controls check fractional coverage and the selected reservoir at time zero. The crossing checks the supplied float32 elevations, stroke order, wet overlap, final deposits, mass balance and colour. The archive uses a different, synthetic 3 mm relief pattern and uniform pore mobility. These checks supplement the full field comparison. Passing the controls alone leaves strict CPU agreement open.

In the [archived-case measurements](measurements/paper.json) the directional solver reproduced all 20 images exactly across the three scenes. Its fields and water budgets still exceed the original strict tolerances at some checkpoints. The explicit unsplit solver passed the prewet input and conservation controls, but its worst channel differences reached 46 levels for surface wetting and 144 for pore wetting. Use the directional solver for these comparisons.

## Paint and test moving strokes

Run `python3 -m benchmarks.webgpu.studio` from the checkout and open [the loopback page](http://127.0.0.1:8073/). The live study uses the shared painting session with a separate input clock. It includes a freehand sheet. For reproducible evaluation, run the [seven brush and rewetting cases](brushes.md) and inspect the fields offline.

```sh
python3 -m benchmarks.webgpu /tmp/ink-brushes --brushes --windowed --repeat 7
python3 -m benchmarks.webgpu.viewer /tmp/ink-brushes /tmp/ink-brushes.html
```

## Inspect the material cases

Run the eight [ink, overlap, glaze and flooded-sheet tests](materials.md) on each candidate. The second command produces an offline viewer for the CPU and WebGPU checkpoints. Select a field, scrub the time slider or play the observations in order.

```sh
python3 -m benchmarks.webgpu /tmp/ink-materials --materials --windowed --repeat 7
python3 -m benchmarks.webgpu.viewer /tmp/ink-materials /tmp/ink-comparison.html
```

## Qualify an optimisation

Use the [fixed-drop-v1 campaign](qualification.md) to compare costs only for builds that meet the numerical target. The campaign checks each candidate on a dry sheet, a uniform flooded column, three complete drop trajectories and analytical pigment exchange. It writes `comparison.json` with eligibility and measured costs. A nonzero exit covers both failed and unresolved candidates.

```sh
python3 -m benchmarks.webgpu /tmp/ink-qualification --campaign --windowed \
  --candidate sweeps --solver-step-divisor 8 --repeat 7
```

## Run the comparison

From the checkout, install the [reference dependencies](../../README.md#run-one-case) and use an installed Chromium-family browser with WebGPU. Each invocation below uses a new output directory. The browser opens a private loopback URL and a temporary profile. On Linux the runner requests hardware acceleration. Use `--windowed` to exercise the desktop adapter if it is unavailable headless. Pass `--software` explicitly to measure SwiftShader. [Chromium headless GPU support](https://chromium.googlesource.com/chromium/src/+/HEAD/docs/gpu/using-gpu-hardware-in-headless-chrome.md)

```sh
export OPENBLAS_NUM_THREADS=1
python -m benchmarks.webgpu /tmp/ink-gpu --browser chromium --repeat 5 --refine-reference 8
python -m benchmarks.webgpu /tmp/ink-shift --browser chromium --case finite-drop --shifted
python -m benchmarks.webgpu /tmp/ink-large --browser chromium --case finite-drop --scale 16 --until 1.01
```

The canonical drop covers 150 simulated seconds at 40 × 30 cells. The last command covers the same sheet at 640 × 480, deposits the drop at 1 s and advances it for 0.01 s. The explicit solver's stable integration step shrinks as the square of cell spacing. Cost and accuracy should be compared at the same resolution, endpoint and rendering schedule. Repeat `--candidate` to select implementations and their measurement order.

Each candidate and case gets a directory with v1 frames, a time-stamped ledger, `pilot-run.json` and `evaluation.json`. The first records the actual adapter, browser, workload, input and shader hashes, explicit buffer allocations and all timing samples. The second includes strict CPU replay, the independent controls, and optionally a same-grid CPU run with a smaller time step. A zero CLI exit means the selected controls passed. Field and appearance errors are available even when strict CPU parity fails.

## Implement a candidate

Add an ES module at `webgpu/candidates/<name>/index.js`. The CLI discovers that module and runs it with `--candidate <name>`. Candidate authors can develop in separate worktrees and compare reports from the same input bundle and device. Record the base revision and candidate changes with the results.

| Entry point | Contract |
|---|---|
| `requirements`, `capabilities`, `capabilitiesFor(variant)` | Export a WebGPU device descriptor and a declaration for the private `flat-transport-v1` experiment. Resolve per-variant limits before creating the device. Declare maximum pigments and coats, axis size, raster, lift and relief support. |
| `await create(device, spec, variant)` | Create a blank sheet with `nx`, `ny`, `spacing` in mm, nominal maximum `step` in seconds, and resolved paper and colourant parameters. A single pigment uses `colourant`. Larger palettes use `paints` in dose order and the corresponding `colourants` array. Return a solver with `allocatedBufferBytes`, the total size of its explicit GPU buffers. |
| `apply(water, pigment, pore=false)` | Add prescribed densities (µg/mm²) to the surface. A true third argument requests a clear pore dose within capacity. Water is one row-major Float32Array. The pigment Float32Array concatenates one such plane per species in palette order. The evaluator rasterises impulse disks. A shared browser brush generates stroke doses during replay. All transfers to the candidate count toward replay time. |
| `prewetPores(water, pigment)` | Scripted clear water fills available pore capacity, then spills onto the surface. |
| `status.buffer`, `await status.check()` | Keep a persistent GPU fault mask and reject observations on failure. Report errors without requiring a readback on every frame. |
| `lift(water)`, `lifted` | When `spec.lifting` is set, remove at most the local demand from surface water, taking suspended pigment in proportion. Declare `capabilities.lift` and expose cumulative removals in a COPY_SRC GPUBuffer in the same plane order as the dose. |
| `advance(durationSeconds)` | Advance from the current physical time. The candidate chooses internal steps, layout, precision, shaders and queue submissions. It receives only the current interval and actions that have already occurred. |
| `pack()` | Expose the current observation in a GPUBuffer with STORAGE and COPY_SRC usage. Pack cell records in (y, x) row-major order with the layout below. Packing must preserve future evolution and may encode conversion work. |
| `dispose()` | Release the solver's GPU allocations. |

For N pigments and C sealed coats, store surface and pore water, then a group of four floats per pigment (surface suspension, pore suspension, total deposit and its pore-origin subset). Follow these with cumulative evaporation and C sealed coats in bottom-to-top order with N values each. Pad to an even number of floats. The default remains one coat for a single pigment (eight floats total) or two coats for a larger palette (4 + 6N floats). `spec.coats` overrides this for repeated wetting. Exceeding the declared local history must give a rejected observation. All densities use µg/mm². Each sealed amount belongs to the deposit. It contributes only once to the image. The renderer combines absorption and scattering within each wet mixture, then composes optical layers over the backing. [Layout](../../webgpu/transport.js) · [Shared rendering](../../webgpu/optics.js) · [CIE attribution](../../reference/materials/paint-d65-weights.csv)

The relief extension supplies `spec.surface` as row-major pairs of float32 height (µm) and pore mobility (dimensionless). The replay selects parallel sweeps for this input. Archive runs retain uniform illumination. The unsplit solver requires flat paper.

The [directional solver](../../webgpu/candidates/sweeps/index.js) solves implicit lines along alternating axes, transports pigment with the resulting water transfers, and runs local exchange and drying. The [unsplit solver](../../webgpu/candidates/unsplit/README.md) transports water and pigment across all four faces from a common initial state, with a step bound that keeps donor inventories nonnegative. The shared observation buffer constrains only what the experiment can inspect.

## Interpret a run

- **Dry idle** checks zero inventories throughout and the calibrated paper colour.
- **Finite drop** checks off-centre deposition, continued transport, drying, pigment retention and rendered colour. `--shifted` changes both position and dose. The original CPU fields come from the frozen archive. Off-grid endpoint, shifted or rescaled inputs use a fresh CPU replay.
- **Flooded prefix** stops at 1 s before any pigment is added. A known uniform column starts at 18 µg/mm² and retains 17.05 µg/mm² at the endpoint. The two paint names in the original input have zero mass in this control.

The host integrates fields in float64. It checks water against the scripted dose and accumulated evaporation, and pigment against each scripted species mass. The provisional conservation screen uses an absolute floor plus a relative allowance that scales with the supplied mass and elapsed nominal steps. The same allowance applies to either candidate. Strict CPU replay retains its original tolerances. Fixed-grid temporal refinement measures sensitivity to the reference time step. These measurements qualify particular controls; they leave overall physical accuracy and production backend selection open. [Independent evaluator](oracle.py) · [Material evidence](../evidence/README.md)

Timing runs use the same solver and physical observation schedule as the diagnostic replay. The diagnostic pass fences individual stages and exports fields. A separate uninterrupted warm-up precedes the measured runs. Each timed sample includes advancing, packing, rendering and waiting for GPU completion. Only after timing does the host read the final state and image and compare their bytes with the diagnostic replay. A separate run ends at an intermediate observation where available and audits that output too. The byte checks exercise determinism for these two candidates. The reported buffer counts cover explicit allocations and exclude the browser and driver. The replay supports 16 of the 17 CPU scenes across the two solvers. The asymmetric combination stays reserved. Live pointer input is exploratory.
