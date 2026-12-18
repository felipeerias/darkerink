# Moving brushes, crossings and blotting

## Try the brush

Run `python3 -m benchmarks.webgpu.studio` from a [configured checkout](../../README.md#run-one-case) and open [the brush study](http://127.0.0.1:8073/) in a WebGPU browser. The server binds to loopback and serves only the study files, inputs, shaders and modules. Ctrl+C stops it. Use `--port 0` for a free port or `--scale 3` for a smaller grid.

The study starts with ultramarine followed by lemon yellow. Switch to simultaneous application or watch the carbon brush turn, lift and touch down again. Compare that turn with **Contact alone** to isolate the brush. Changing the solver restarts the study. **Freehand** accepts a mouse, touch or pen. Each stroke starts with a fresh load. Mouse and touch use a 1.7 mm contact depth, and pen pressure maps linearly to 0.3–2.7 mm. These are exploratory input settings. No pressure calibration is implied.

The initial live view covers a flat 16 × 12 mm sheet at 240 × 180 cells. The scripted views show the first 12 physical seconds. They use 1/64 s brush intervals, a transport ceiling of 1/32 s and idle stops every 1/8 s between scheduled boundaries. Freehand uses 1/64 s ticks. The display draws the current spectral image directly from the GPU. Long display stalls slow playback. Live views reserve eight local sealed coats and flag overflow in red. The evaluation below uses its own fixed clock and grid.

## Reproduce the comparisons

Choose a fresh path for each output. Use `--software` in place of `--windowed` for Chromium's SwiftShader. The first two commands produce a paired report and an offline CPU versus WebGPU inspector. The last two exercise a higher resolution and an endpoint inside an ongoing brush pass.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m benchmarks.webgpu /tmp/brushes --brushes --windowed --repeat 7
python3 -m benchmarks.webgpu.viewer /tmp/brushes /tmp/brushes.html
python3 -m benchmarks.webgpu /tmp/brushes-double --brushes --scale 2 --windowed --repeat 2
python3 -m benchmarks.webgpu /tmp/brush-prefix --case wet-cross-flat --scale 6 --until 4.41 --windowed
```

`brushes.json` records the input and code hashes, timings, buffers, control results and paired tests. Each case directory includes its v1 manifest and fields, strict CPU comparison and independent checks. A nonzero exit reports failed controls. The numerical quality verdict is separate. The JavaScript unit tests run with `node --test benchmarks/tests/webgpu-brush.test.mjs` on a recent Node installation. The Python evaluator tests run with the rest of the project suite.

## What is compared

| Workload | What would fail the test |
|---|---|
| `brush-deposit-only` | A shifted footprint, unexpected loss or flow, or a mismatched reservoir during a clipped turn, dwell, airborne interval and touchdown. |
| `brush-turn-edge` | Changed supply relative to isolated contact, a missing mark at the left edge, missing uptake, evaporation or retention, or incomplete drying. |
| `wet-cross-flat`, `simultaneous` | A premature or missing colour, reversed stroke axes, absent wet overlap, insufficient dry overlap or different total doses when starting both strokes together. |
| `rewet-permanent`, `rewet-mobile`, `rewet-unblotted` | A wet sheet before the second drop, lost dry history, incorrect release, removal from the pores or deposit, displaced blot, different water removal between inks or lifting permanent pigment. |

Five inputs are [frozen v1 scenes](../scenes/README.md). Two controls start the yellow stroke three seconds earlier or omit the blot while preserving the 145 s observation. These variants and rescaled inputs get fresh CPU replays. A prefix keeps the future handle knots intact so the final partial contact uses the same quadrature as the complete stroke.

### Source, clock and ledger

The input adapter resolves named [hand movements](../../reference/brush/movements.py) to timed handle points in mm. The [browser brush](../../webgpu/brush.js) computes pressure-dependent geometry, the trailing pivot during a turn, subcell coverage and finite-reservoir loss. Clipping reduces the rate of supply. Off-page and airborne motion transfer nothing. Each pigment leaves in the same proportion as the water. A separate Python evaluation integrates [reference contact](../../reference/brush/contact.py) without running a sheet solver.

The [physical clock](../../webgpu/painting.js) delivers all active brushes before transport over an interval, applies its ending impulses in order, then permits observation. Step subdivision inside a solver leaves the brush clock fixed. The uninterrupted prefix audit additionally polls at 60 Hz and requires identical output bytes, including remaining loads. The unit tests compare 7, 30, 60 and 144 Hz polling and exercise the same path as a stream of individual poses.

The timed run includes browser contact, rasterisation, dense dose uploads, transport, blotting, scheduled rendering and queue completion. Gesture authoring and disk rasterisation happen during input preparation. The [blot shader](../../webgpu/blot.js) removes the lesser of surface water and demand at each cell and the corresponding fraction of each surface suspension. It records removed mass separately from evaporation. The unsplit solver also resets the fine part of the affected film. The evaluator reconstructs the expected removals from the unblotted run and checks both the remaining fields and the separate `lifted-*.npy` maps. Those maps contain water then each pigment in µg/mm². Brush inventories remain in the v1 observation ledger. Repeated local wetting uses four sealed coat slots for brush and lift replays. An overflow fails evaluation.

The **flat-brush-v1** verdict covers isolated delivery. It requires remaining loads within 10⁻⁹ µg of independent contact, zero dose outside the expected support, and integrated absolute density errors within 10⁻⁶ µg plus eight float32 epsilons times each delivered mass. The paired blot check uses the same absolute floor and four epsilons of the incoming surface load. These engineering tolerances cover rounding in the prescribed source and removal operations. Moving films retain an unresolved transport quality status. The [drop qualification](qualification.md) applies only to its measured inputs.

## Results

The desktop and SwiftShader runs each covered 58 checkpoints per solver. Both solvers also passed the double-resolution desktop run. At 40 × 30 cells, the largest desktop discrepancy in remaining water or pigment was below 1.2 × 10⁻¹³ µg. The carbon brush supplied 121.529 µg water and 12.153 µg carbon, with the same supply at 3.6 and 4.4 seconds. The two solvers retained the clipped trace of 0.03347 µg water at 0.8 s. Both removed zero permanently bound carbon.

The table gives median elapsed milliseconds for seven complete warm replays on the desktop adapter and the largest checkpoint RGB RMS error against CPU v1 in 8-bit levels. These are small benchmark scenes. Their total replay times do not measure interactive frame latency. [Recorded runs](measurements/brushes.json)

| Case | Sweeps ms | Unsplit ms | Sweeps RGB | Unsplit RGB |
|---|---:|---:|---:|---:|
| Contact alone | 16.9 | 14.7 | 0 | 0 |
| Carbon fold | 17.1 | 30.4 | 0 | 0.652 |
| Wet crossing | 15.6 | 31.9 | 0 | 0.936 |
| Simultaneous | 16.8 | 27.0 | 0 | 0.951 |
| Permanent | 13.2 | 17.6 | 0 | 3.677 |
| Mobile | 14.5 | 17.4 | 0 | 3.699 |
| No blot | 13.8 | 17.4 | 0 | 3.699 |

The directional solver reproduced every desktop RGB checkpoint on this grid. Float32 inventories still differed under the strict CPU tolerances. The secondary optical check compared the image against the submitted fields themselves and found at most one channel level of error.

### Sensitivity of the blot

The mobile blot captured 24.398 µg water and 0.27930 µg carbon with sweeps, versus 23.126 µg water and 0.24984 µg carbon with unsplit. For each solver, the independent local removal calculation agreed to better than 10⁻⁷ µg in integrated water error. The solvers carried different amounts of suspension into the same blot.

On the original 0.4 mm grid, changing only the CPU step from 1.25 s to 1.25/64 s reduced the lifted carbon from 0.27930 to 0.25337 µg. Unsplit came closer to this single refined observation than the nominal sweeps replay. Spatial refinement changed it again. At the same 1.25/64 s step, the 0.2 mm and 0.1 mm grids gave 0.22684 and 0.21565 µg. This includes rerasterisation of both the drops and the blot disk. The spatial change from 0.2 to 0.1 mm exceeds the last time refinement at 0.1 mm by more than an order of magnitude. This observation alone cannot select a solver. Keep the full-field errors and the separate blot check when investigating convergence.

Reproduce the CPU sensitivity rows in the [measurements](measurements/brushes.json) with the following loop.

```python
from benchmarks.webgpu.oracle import prepare
from reference.painting import Painting

for scale in (1, 2, 4):
    scene, _ = prepare("rewet-mobile", scale=scale, until=145)
    for divisor in ((1, 2, 4, 8, 16, 32, 64) if scale == 1 else (16, 32, 64)):
        p = Painting({**scene, "step_s": scene["step_s"]/divisor})
        row = p.advance_to(145).observe()
        print(scale, divisor, row["lifted_water_ug"], row["lifted_pigment_ug"][0])
```

The brush load law and pen mapping remain illustrative. This milestone checks flat-sheet delivery and the interaction with the two existing transport schemes. The [paper studies](pace/README.md#change-the-paper) add surface relief and prewet rectangles. Fibre-scale brush contact remains open. The asymmetric scene stays reserved.
