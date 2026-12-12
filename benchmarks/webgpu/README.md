# WebGPU transport pilot

Two candidate solvers advance water and pigment on a flat sheet in Chromium. They receive the same prescribed inputs and share a spectral renderer. The Python evaluator compares their output with the [v1 checkpoint contract](../contract/v1/README.md). [First measurements](results.md) · [Drop refinement, negative controls and wet-window costs](drop-study.md)

The directional solver's pigment transfer revision passes the five earlier conservation regressions. An independent analytical suite also checks capture, pore binding and release on rewetting. [Pigment exchange results and replay commands](pigment-exchange.md)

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
| `requirements`, `capabilities` | Export a WebGPU device descriptor with required features/limits, and a declaration for the private `flat-transport-v1` experiment (one active colourant, at most one sealed coat). |
| `await create(device, spec)` | Create a blank sheet with `nx`, `ny`, `spacing` in mm, nominal maximum `step` in seconds, and resolved paper and colourant parameters. Return a solver with `allocatedBufferBytes`, the total size of its explicit GPU buffers. |
| `apply(water, pigment)` | Add prescribed densities (µg/mm²) to the surface. Each argument is a row-major Float32Array with one value per cell. The evaluator rasterises the prescribed source once. The candidate owns any CPU work and uploads needed to apply it. |
| `advance(durationSeconds)` | Advance from the current physical time. The candidate chooses internal steps, layout, precision, shaders and queue submissions. It receives only the current interval and actions that have already occurred. |
| `pack()` | Expose the current observation in a GPUBuffer with STORAGE and COPY_SRC usage. Pack eight float32 values per cell in (y, x) row-major order. Packing must preserve future evolution and may encode conversion work. |
| `dispose()` | Release the solver's GPU allocations. |

The eight values are surface water, pore water, surface pigment, pore pigment, total deposited pigment, pore-origin deposited pigment, cumulative evaporation and sealed-coat pigment, all in µg/mm². Pore-origin and sealed pigment are subsets of deposited pigment. The common renderer reads the packed observation on the GPU at each scheduled display time. For one pigment with equal pore and surface visibility, the successive optical depths compose into the same spectrum as their sum; the field export still preserves coat history. A second resolvable sealed coat exceeds this pilot contract and must produce an explicit error or rejected observation. [Shared rendering](../../webgpu/optics.js) · [Fitted optical data and CIE attribution](../../reference/materials/paint-d65-weights.csv)

The [directional solver](../../webgpu/candidates/sweeps/index.js) solves implicit lines along alternating axes, transports pigment with the resulting water transfers, and runs local exchange and drying. The [unsplit solver](../../webgpu/candidates/unsplit/README.md) transports water and pigment across all four faces from a common initial state, with a step bound that keeps donor inventories nonnegative. The shared observation buffer constrains only what the experiment can inspect.

## Interpret a run

- **Dry idle** checks zero inventories throughout and the calibrated paper colour.
- **Finite drop** checks off-centre deposition, continued transport, drying, pigment retention and rendered colour. `--shifted` changes both position and dose. The original CPU fields come from the frozen archive. Off-grid endpoint, shifted or rescaled inputs use a fresh CPU replay.
- **Flooded prefix** stops at 1 s before any pigment is added. A known uniform column starts at 18 µg/mm² and retains 17.05 µg/mm² at the endpoint. The two paint names in the original input have zero mass in this control.

The host integrates fields in float64. It checks water against the scripted dose and accumulated evaporation, and pigment against each scripted species mass. The provisional conservation screen uses an absolute floor plus a relative allowance that scales with the supplied mass and elapsed nominal steps. The same allowance applies to either candidate. Strict CPU replay retains its original tolerances. Fixed-grid temporal refinement measures sensitivity to the reference time step. These measurements qualify particular controls; they leave overall physical accuracy and production backend selection open. [Independent evaluator](oracle.py) · [Material evidence](../evidence/README.md)

Timing runs use the same solver and physical observation schedule as the diagnostic replay. The diagnostic pass fences individual stages and exports fields. A separate uninterrupted warm-up precedes the measured runs. Each timed sample includes advancing, packing, rendering and waiting for GPU completion. Only after timing does the host read the final state and image and compare their bytes with the diagnostic replay. A separate run ends at an intermediate observation where available and audits that output too. The byte checks exercise determinism for these two candidates. The reported buffer counts cover explicit allocations and exclude the browser and driver. Interactive brush latency, multi-pigment glazes, paper relief and the rest of the 17-scene suite are outside this pilot's coverage.
