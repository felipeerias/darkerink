# WebGPU consolidation checks

The [measurement record](measurements/consolidation.json) covers prescribed
trajectories on one Linux desktop. The [runtime](../../webgpu/README.md) remains
private. The test target is repeatable simulation behaviour under a stated
workload. These measurements do not establish real-paper accuracy, input
latency, phone performance or the time a pixel reaches the display.

## Comparison boundaries

- `c04dd6d` is the original scripted checkpoint. `9aca7d0` revised target
  identity and integrity checks. Ordered pigments, lighting and the target
  writer now contribute to the cache key. Old target identities are incompatible.
- `e3c6793` rejected overlapping writes and made the GPU fault status explicit.
  `6354b7b` corrected prewet overflow, unsplit flow after local blotting and a
  tiny accidental extra sweep at a time boundary. Those fixes change behaviour
  on their focused tests. The timing baseline includes all three fixes.
- `5e232b7` extracted the painting session. The pace runner and diagnostic
  replay retain separate clocks for measurement, lighting choices and setup
  policies. The long runner compiles a renderer once and lends it to successive trials.
  Session setup includes construction of the brush clock. The CPU reference
  and acceptance tolerances stayed fixed throughout.

## Short trajectories

All 64 same-grid checks passed. Four cases (crossing, carbon, meeting washes
and 水) each ran at four settings. We compared at ticks 30, 72, 108 and 144.
All 64 diagnostic PNGs were byte-identical across the runtime extraction.
All recorded control scores, including the field distances, brush errors,
mass residuals and colour errors, also matched exactly. This comparison did
not retain raw field bytes across builds. Within each browser run, uninterrupted
and diagnostic endpoint bytes and the independent prefix still had to agree.

| Stock | Starting water | Grid | Checks passed | Max channel difference from CPU |
|---|---|---|---:|---:|
| Flat | Dry | 960 × 640 | 16 | 1 |
| Cold press | Dry | 960 × 640 | 16 | 1 |
| Cold press | Pores | 480 × 320 | 16 | 1 |
| Cold press | Surface | 480 × 320 | 16 | 1 |

The wrapper added no explicit GPU buffer bytes. The 960 × 640 cold-press
sheet used 73,892,904 bytes with two pigments and 51,774,240 with carbon.
These totals exclude driver allocations, canvas textures, CPU arrays and
temporary diagnostic readback.

## Longer trajectories

At the nominal physical step, all **19 directional cases** passed their basic
controls, including all brush and material pair checks. All 134 observations
had a maximum channel error of one level or less against the same-grid CPU
replay. **No complete case passed strict CPU field compatibility.** The largest
integrated absolute error for a single field in this group was approximately
0.0001734 µg of surface water on the flooded sheet. Existing budgets remain
unchanged. Only the still-film profile and the contact-only test have separate
passing quality verdicts in this group. The other 14 remain unresolved.

| Inputs | Cases | Observations | Effective choices with `--parallel` |
|---|---:|---:|---|
| Brushes and rewetting | 7 | 58 | Parallel transport and sparse optics. Four clipped trajectories use the ordinary brush map. Three rewetting tests have no strokes. |
| Ink, mixtures, glazes and flood | 8 | 48 | Sparse optics throughout. The three-pigment stack requires serial sweeps. No brush. |
| Relief and prewet controls | 3 | 20 | Parallel transport and sparse optics. Clipped crossing uses the ordinary map. Both wetting layers use impulses. |
| Crossing with margins | 1 | 8 | Parallel transport, strip raster and sparse optics through 150 s. Fresh same-grid CPU replay. |

The original blue and yellow handles stay inside the 16 × 12 mm sheet.
Their trailing prints cross its edge. The strip raster rejected
both archived crossings during initial checks. At the nominal grid the CPU
brush also clipped eight blue and twenty yellow contact intervals. The
supplemental `wet-cross-margin` keeps the same motion, timings and loads,
translating both paths by 4 mm on each axis and extending the page to
24 × 20 mm. Its eight images matched its own CPU replay exactly. The archived
cases are unchanged. The runner selects compatible kernels before
replay and records the reasons under `exclusions`. An unexpected GPU failure stops the run.

Three flat **unsplit** controls also passed their basic checks. They remain
experimental. The largest RGB RMSE was 9.09 levels on the pore-prewetted
case. Five additional default directional controls retained the earlier
configuration, including the relief case with parallel transport and ordinary
optics. Their 35 observations matched CPU RGB exactly.

### Drop refinement

At maximum step divided by eight, parallel sweeps and sparse optics passed
[fixed-drop-v1](qualification.md). The dry sheet, flooded prefix, three drops
and all 50 analytical observations passed. No brush is present. The three
drop verdicts require agreement with the time and space refinement comparisons.
They are not strict nominal-step CPU matches. Their worst nominal RGB RMSE
was 7.79 levels. Keep both measurements when comparing candidate methods.

## Cost of the session extraction

Chromium 159.0.8154.58 ran on Wayland with an NVIDIA RTX A1000 and driver
620.73.04. The viewport was 1056 × 652 at device pixel ratio 1. All cost
comparisons below used the same 960 × 640 dry cold-press inputs. We left
desktop power settings alone. Clocks and background load were uncontrolled.

For this comparison A is `6354b7b` and B is `5e232b7` with A's
`benchmarks/webgpu/pace/run.js` in a temporary checkout. This pins the
timing code and device request while each build supplies its own player
and engine. Both require only baseline device features. The separate 64-check
integration runs above used the unmodified hosts, including B's new device
negotiation. All reports match on the input, CPU target, scorer, adapter,
browser, platform, viewport and mode within a pair.

Each paced block contained three warm replays per case. We pooled two blocks
per build in A, B, A, B order, giving 864 frame starts per case and build.
The two builds started frames at about 60 fps with no gaps over 25 ms.
Completion includes the queue callback and can exceed the 16.67 ms budget
even while two queued frames sustain the requested start rate.

| Case | Paced p95 A → B, ms | Completions over budget A → B | Serial p95 A → B, ms | Serial throughput A → B, fps |
|---|---:|---:|---:|---:|
| Crossing | 14.30 → 15.10 | 17 → 22 | 11.95 → 11.85 | 107.6 → 109.6 |
| Ink | 11.50 → 12.10 | 2 → 5 | 10.10 → 9.95 | 145.3 → 143.1 |
| Wash | 16.20 → 19.39 | 29 → 49 | 16.40 → 16.80 | 84.5 → 82.6 |
| 水 | 12.19 → 12.60 | 1 → 0 | 9.00 → 9.00 | 154.3 → 154.2 |

The single-frame queue measurements used one block of three warm replays
per case and build, A then B. The [raw summary](measurements/consolidation.json)
retains per-block p95, cold setup times, warm rates, late counts, frame gaps
and explicit buffers. Cold setup includes resource and pipeline construction
after acquiring the device. Across paced blocks it ranged from 147 to 445 ms
for A and 171 to 189 ms for B.

The wash showed a slowdown in this comparison. The [follow-up investigation](wash-timing.md)
isolated a setup cost and found that both builds can exhibit the same long
completion times. In these original runs, paced wash p95 rose
from 16.20 to 19.39 ms, with B's two blocks at 19.90 and 16.45 ms.
An additional reverse-order check on just the wash measured B at 19.79 ms
and A at 16.45 ms (three replays each, kept separate above). The smaller
serial change of 0.40 ms points to the need for a closer look at frame
scheduling and queue delays as well as submission cost. These runs do not
isolate the cause. Keep the same inputs, clocks and quality checks when
profiling it. The late-frame counts are queue completions beyond 16.67 ms,
not a direct measurement of missed display refreshes.

To repeat the extraction comparison, prepare isolated trees for both commits,
copy only A's `benchmarks/webgpu/pace/run.js` into B and point both to one
absolute `--cache` path. Alternate the cold-press command below with fresh
output paths, then omit `--paced` to measure the single-frame queue. Use
`python3 -m benchmarks.webgpu pace --compare BEFORE AFTER` on matched pairs.
For multiple blocks, pool their frame traces using [summarize](pace/__main__.py)
before calculating percentiles.

## Reproduce

Run from the project root with the reference dependencies and a WebGPU
browser. Use fresh output directories. These commands select Wayland.
Use the same browser, driver, viewport and display throughout a comparison.
Headless, virtual-display and software results need separate labels.

```sh
python3 -m pytest -q
node --test benchmarks/tests/webgpu-brush.test.mjs benchmarks/tests/webgpu-runtime.test.mjs
python3 -m benchmarks.webgpu smoke --ozone wayland

python3 -m benchmarks.webgpu pace tmp/check-cold --ozone wayland --width 960 --paper coldpress --paced --repeat 3
python3 -m benchmarks.webgpu pace tmp/check-flat --ozone wayland --width 960 --paper flat --paced --repeat 1
python3 -m benchmarks.webgpu pace tmp/check-pore --ozone wayland --width 480 --paper coldpress --prewet pore --paced --repeat 1
python3 -m benchmarks.webgpu pace tmp/check-film --ozone wayland --width 480 --paper coldpress --prewet surface --paced --repeat 1

python3 -m benchmarks.webgpu tmp/check-brush --ozone wayland --parallel --brushes --repeat 1
python3 -m benchmarks.webgpu tmp/check-material --ozone wayland --parallel --materials --repeat 1
python3 -m benchmarks.webgpu tmp/check-paper --ozone wayland --parallel --repeat 1 \
  --case wet-cross-tooth --case prewet-surface --case prewet-pore --case wet-cross-margin
python3 -m benchmarks.webgpu tmp/check-drop --ozone wayland --parallel --campaign --solver-step-divisor 8 --repeat 1
python3 -m benchmarks.webgpu tmp/check-explicit --ozone wayland --candidate unsplit --repeat 1 \
  --case prewet-pore --case prewet-surface --case rewet-mobile
python3 -m benchmarks.webgpu tmp/check-default --ozone wayland --candidate sweeps --repeat 1 \
  --case glaze-stack --case brush-turn-edge --case wet-cross-tooth --case prewet-surface --case prewet-pore
```

The smoke test requires a browser. An unavailable adapter or failed
shader produces a nonzero exit code. It exercises independent sessions,
prewet spillover, blotting, sweep order, full coat history, direct pore
overflow, forced failures in both relief iterations, and the rendering paths. The plain static example and the studio can be
checked separately for replay, switching studies, changing grid size and
displaying the previous frame until the replacement is ready.
