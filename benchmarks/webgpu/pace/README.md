# Frame performance studies

Use a prescribed trajectory to reproduce a slow frame. Keep the same physical sheet, brush motion, observation clock and output grid throughout a comparison. The [older suites](../README.md) still cover conservation, longer drying, lifting, glazes and refinement. These short studies focus on the path from a handle pose to a submitted canvas.

The [consolidation report](../consolidation.md) records the 64-checkpoint matrix, before and after timings, and the longer drying and exchange checks. The [painting session](../../../webgpu/README.md) is shared with the diagnostic runner. The frame schedule and timing policy live in [playback.js](playback.js) and [run.js](run.js).

## See the studies

From a checkout with the [reference dependencies](../../../README.md#run-one-case), run

```sh
python3 -m benchmarks.webgpu pace --serve
```

Open [the viewer](http://127.0.0.1:8074/) in a WebGPU browser. Choose a mark and replay at 480 × 320 or 960 × 640. The selected grid drives transport, optics and the canvas backing store. CSS fits large sheets to the window. The preview uses the same player as the timed tests and does no CPU reference work. Use `--variant sweeps` to see the original algorithm, which can be very slow.

| Case | What to watch |
|---|---|
| `crossing` | Ultramarine then permanent carmine. The second stroke runs through a wet, moving mark. |
| `ink` | A loaded, curved carbon stroke and a dilute one. Look at the dark edge, turn and taper. |
| `wash` | Two broad brushes deposit Prussian blue and yellow ochre together. A third mark starts before they lift. This is the highest brush workload. |
| [`mizu`](http://127.0.0.1:8074/#mizu) | Four separate carbon strokes write 水. Inspect a vertical hook, the left fold without lifting, an inward slash and the long outward sweep. |

The fourth drawing follows [Kaku Navi's Japanese stroke order](https://kaku-navi.com/kanji/kanji07733.html). The handle paths and contact depths are original. Frames 30, 72, 108 and 144 show one more completed stroke each. The turns and lifts are simulated. There is no glyph mask or prerecorded paint.

All four use a 48 × 32 mm page. Each run covers 2.4 simulated seconds with 144 prescribed stops and one canvas draw per stop. Handle positions follow cubic splines with monotone pressure interpolation between extrema. Finite reservoirs, pressure, brush speed and the transfer length determine the dose. These are short wet trajectories. The materials and gestures are engineering inputs. Claims about a real paper stock, a particular ink formulation, fully dried colour, screen scanout and live pen latency need separate evidence.

## Change the paper

The preview starts on dry **Cold press**. Switch to **Flat** for the original sheet. **Prewet** adds 1,653 µg of clear water to a 28.5 × 5.8 mm strip before the first stroke. **Surface** leaves a film available for immediate mixing. **Pores** puts the same dose inside the sheet. Try the wet crossing and watch the blue edge as the second stroke arrives. The path, brush load, timing and pigments stay fixed across all six settings.

Timed runs keep the original dry flat default for reproducibility. Specify the stock and optional wetting layer in the command. Each combination has a separate CPU target and input hash. Compare optimisations using identical combinations.

```sh
python3 -m benchmarks.webgpu pace tmp/pace/tooth-dry --width 960 --paper coldpress --paced
python3 -m benchmarks.webgpu pace tmp/pace/tooth-wet --width 480 --paper coldpress --prewet surface --paced
python3 -m benchmarks.webgpu pace --serve --paper flat --prewet pore
```

The [paper input](paper.py) uses the [scan-fitted generator](../../../reference/paper/coldpress.py) with seed 31. The 0.5 µm RMS amplitude is an illustrative choice on the native 960 × 640 sheet. Coarser grids average the same heights over each cell. The pore mobility field uses the reference formation model with log standard deviation 0.18. A hash protects each unpainted binary sheet. Its two float32 values per cell add 4.69 MiB at 960 × 640. Generation runs on the host. Fetch, verification and upload are part of cold setup.

Only `parallel` handles cold press. The [surface solve](../../../webgpu/candidates/sweeps/relief.wgsl) lets water cross a face once it clears the higher bed. It recomputes which sides can spill at the end of the step, limits roundoff overdrafts, then carries pigment with the accepted fluxes. A line that still changes after 12 solves flags an invalid checkpoint. The CPU can also shorten a step and retry. Pore flow uses harmonic face mobility. The renderer reads the same sheet and applies illustrative raking light to the paper spectrum before composing the paint. Full brush contact is still assumed. Dry-brush contact, clogging and surface dispersion need separate work.

### Paper measurements

The [paper run](../measurements/paper.json) records a single warm replay per setting and study on an NVIDIA RTX A1000 with Chromium 159. The timings use Xvfb, where even a simple redraw fell below the requested 60 Hz. The table shows how much this varies. Use a visible desktop for frame-rate decisions.

| Study at 960 × 640 | Flat fps | Cold press fps | Flat redraw fps | Cold press redraw fps | Change in surface pigment |
|---|---:|---:|---:|---:|---:|
| Crossing | 35.2 | 33.7 | 44.5 | 43.2 | 3.01% |
| Carbon | 33.9 | 25.0 | 43.7 | 28.9 | 5.01% |
| Washes | 32.4 | 32.3 | 43.4 | 43.5 | 2.62% |
| 水 | 38.7 | 29.5 | 42.7 | 33.8 | 4.65% |

All 64 checkpoints passed the existing field, load, mass and colour checks. These cover the four dry studies on each paper at 960 × 640 and both prewet layers on cold press at 480 × 320. Maximum sRGB channel error was one 8-bit level. The virtual display has different scheduling costs from the earlier Wayland measurement below.

Both sheets started dry. The last column isolates transport from lighting. It sums absolute differences between CPU surface pigment fields over all cells and colours at 2.4 s and divides by the suspended surface mass on the flat sheet. This measures the effect of changing the paper. Each GPU result is scored separately against its own CPU fields.

## First desktop measurement on flat paper

On an NVIDIA RTX A1000, Chromium 159 on Wayland, a 960 × 640 sheet fit inside a 1056 × 652 viewport at device pixel ratio 1. The [measurement record](../measurements/pace.json) preserves the build, reference identities, buffer sizes, errors and timing distributions. One timed baseline and three timed optimised replays per case used the same display, inputs and CPU checks. This first comparison estimates the scale of the change. Small differences need more repeats and alternating order.

| Case | Baseline fps | Parallel fps | Baseline p95 start gap | Parallel p95 start gap | Parallel p95 completion | Completions over 16.67 ms |
|---|---:|---:|---:|---:|---:|---:|
| Crossing | 10.6 | 60.0 | 289.1 ms | 16.8 ms | 13.4 ms | 5 / 432 |
| Carbon | 14.8 | 60.0 | 247.6 ms | 16.9 ms | 14.2 ms | 7 / 432 |
| Washes | 4.1 | 60.1 | 575.2 ms | 16.8 ms | 22.0 ms | 29 / 432 |
| 水 | 19.0 | 60.0 | 126.9 ms | 16.8 ms | 12.9 ms | 0 / 432 |

All 16 parallel checkpoints passed. The worst channel error was one 8-bit level. No parallel start gap exceeded 25 ms. A redraw alone took 3.7–4.9 ms at p95. The largest remaining spikes occur during simultaneous contact in the wash. Profile those frames before increasing resolution. The parallel solver needs about 66 MiB of explicit buffers for two colours at this resolution, excluding textures and browser allocations. Mobile performance remains unmeasured.

```sh
python3 -m benchmarks.webgpu pace tmp/pace/original --width 960 --ozone wayland --paced --variant sweeps --repeat 1
python3 -m benchmarks.webgpu pace tmp/pace/optimised --width 960 --ozone wayland --paced --variant parallel --repeat 3
python3 -m benchmarks.webgpu pace --compare tmp/pace/original tmp/pace/optimised
```

## Measure an optimisation

Choose fresh directories. The first measurement at each resolution builds four CPU checkpoints for each requested case. This can take several minutes. The default cache in `tmp/pace/targets` is keyed by the physical scene, checkpoint schedule, cache version and reference sources. Use `--cache` to share it across worktrees. The cache and all local runs under `tmp/` are ignored by Git.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m benchmarks.webgpu pace tmp/pace/before --width 480 --windowed --variant sweeps
python3 -m benchmarks.webgpu pace tmp/pace/after --width 480 --windowed --variant parallel
python3 -m benchmarks.webgpu pace --compare tmp/pace/before tmp/pace/after
python3 -m benchmarks.webgpu pace tmp/pace/desktop --width 960 --paced --repeat 3
```

- **Serial** waits for each frame's queue completion before starting the next. This measures throughput without a refresh-rate ceiling. The recorded fps uses the entire timed interval.
- **Paced** uses a visible browser window, display callbacks with a 60 Hz target and at most two frames outstanding. A slow run takes longer. Every physical step and draw still runs. The fps figure uses start-to-start intervals. The page must fit the sheet and remain visible. A separate 60-frame redraw of the last image after the last audit estimates presentation overhead. Queue completion includes browser scheduling. It cannot establish when a pixel reached the display.
- **Iteration** can use `--case wash`, repeated `--width`, `--case` or `--variant` flags, and `--repeat 1` for scouting. For comparisons use one variant per directory. The comparator rejects a failed checkpoint or a change of inputs, reference, scoring code, mode, adapter metadata, browser, platform or viewport. Add `--max-regression 5` to fail if any p95 completion time increases by more than 5%. This is a configurable threshold. Repeat measurements and alternate run order before acting on small differences.
- **Environment** matters. Select Chromium with `--browser`, or an explicit Linux display backend with `--ozone wayland` or `--ozone x11`. `--ozone xvfb` uses a separate virtual X display for automation and requires Xvfb and xauth. It can have very different presentation costs. These flags imply a windowed run. A locked or unavailable desktop can prevent playback. `--software` requests a software adapter explicitly. The large parallel workgroups can exceed software driver limits. Use the same physical machine, driver, power state and browser settings for paired runs. WebGPU adapter strings alone do not identify an individual GPU.

Each case has a `run.json` containing every frame, explicit GPU buffer bytes, setup times, browser details and SHA-256 source and input identities. The four PNGs are diagnostic WebGPU outputs. The root `summary.json` holds metrics and errors without the raw traces. FPS is the median of per-run rates. Percentiles pool warm frames. `advance_js_ms` includes brush preparation and any submission backpressure during physical advancement. `submit_ms` extends through the canvas submit. Completion time extends to the queue callback. `over_budget` is the fraction over 16.67 ms. A long gap is more than 25 ms between frame starts. A stable start rate can coexist with late completions.

## Hold quality fixed

The browser gets prescribed paths, loads, paint, paper and optical parameters. Python independently integrates the same schedule and resolution in float64. The runner does a diagnostic trajectory, a complete warm-up, timed trajectories and an uninterrupted prefix. Readbacks happen outside measured intervals. Each uninterrupted endpoint must reproduce the corresponding diagnostic bytes, including the remaining brush loads. A missing or reordered tick fails the trace check. Reports preserve failures.

At every checkpoint the [screen](quality.py) checks finite nonnegative inventories, deposit partitions, total water and each pigment, the brush reservoirs, surface and pore fields, bound and pore-bound mass, sealed coats, evaporation and sRGB. Mass residuals must stay within 0.000001 µg plus 0.001% of supply. Integrated absolute field errors and evaporation have the same absolute floor plus 0.01% of supply. The reservoir limit is 0.0000001 µg. On an 8-bit scale the RGB root mean square limit is 0.1 and the maximum channel error is 2. These tolerances guard compatibility with the CPU at this grid and step. They do not qualify an approximation against a refined continuum solution.

The [wash timing investigation](../wash-timing.md) separates a warm setup cost from a delay in callback delivery. `warm_setup_ms` records session setup for each timed replay. `metrics.callbacks_after_next_submit` counts callbacks that ran strictly after the following frame's recorded submission in the same replay. A callback can wait behind the next frame's JavaScript even when GPU work finishes earlier. Treat completion percentiles as end-to-end queue observations. Render timing on the GPU and display scanout require separate measurements.

## Where to experiment

1. `sweeps` retains the JavaScript footprint map and serial Thomas solves along each row or column. `unsplit` exercises the existing explicit solver under the same screen.
2. `raster` sends weighted strips to GPU workgroups. [The rasteriser](../../../webgpu/raster.js) shares the brush poses and equal-area samples with the map implementation. It uses split fixed-point coordinates and bounded unsigned integer accumulation. Normalising the sampled sum to each release keeps the dose independent of the order of parallel additions.
3. `parallel` adds [cyclic reduction](../../../webgpu/candidates/sweeps/parallel.wgsl) for the implicit water and upstream pigment systems. One workgroup owns a line, with 16 KiB of shared equations. Dry lines skip the solve. Empty paper uses the integrated backing colour and painted pixels skip empty leading coats. The active layers still use all 31 spectral bands.

The accelerated brush needs fully on-sheet contacts and at most 65,535 strips per brush interval. The parallel solver handles two pigments and up to 1,024 cells per axis. These limits are explicit failures. The default preview uses this variant. The existing freehand studio remains independent. To evaluate another implementation, add a named configuration to `VARIANTS`, keep the input and measurement code fixed, and compare all four cases at matching resolutions.

### Target integrity

The target identity includes the ordered palette, reference sources, target writer, paper and lighting code, effective illumination, physical inputs and clock. Old keys remain separate. Each complete entry has a checksum manifest. Concurrent generators publish by directory rename and verify the winner. If validation fails, use a fresh cache directory. Browser-only solver changes reuse the same CPU targets. A configuration that changes how a reference is produced needs a fresh comparison baseline.
