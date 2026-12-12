# Ink, wet mixtures and ordered coats

Run the two browser solvers on eight prescribed flat-paper cases. An existing Chromium installation and [Python dependencies](../../README.md#run-one-case) are required. Choose fresh output paths. For headless software checks replace `--windowed` with `--software`.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m benchmarks.webgpu /tmp/materials --windowed --materials --repeat 7
python3 -m benchmarks.webgpu.viewer /tmp/materials /tmp/materials.html
```

Open the HTML file directly. It contains the candidate observations and the corresponding CPU fields. Play advances one checkpoint at a time, with the physical time displayed beside the slider. Field views share a square-root density scale across all candidates and times within that experiment. RGB errors are RMS per channel and density errors are integrated absolute differences in µg. Scrubbing never advances a solver. The viewer also accepts ordinary single-case replay directories containing `candidate/case/pilot-run.json`.

## What the cases test

Both solvers advance one common carrier. A face transfer moves the local donor concentration of each suspended species. Each paint has independent filtration, capture and release rates. A new wet episode seals the previous dry deposit locally. The portion that releases joins the active mixture. The diffuse renderer first sums the absorption and scattering of the paints in each layer, then applies the 31-band finite-layer model from the backing upwards. [Common local exchange](../../webgpu/pigment.wgsl) · [Optical model](../../reference/optics/paint-optics.md)

| Inputs | Independent controls |
|---|---|
| `ink-stock`, `ink-dilute` | Identical carrier trajectories, proportional dry carbon inventories at the same water dose and a darker stock mark. The solid fractions are 14.5% and 0.7%. |
| `overlap` | Wet blue at 0 s and offset yellow at 1 s with different transport parameters. Check the first footprint of each species, overlapping suspension and complete drying. |
| `wet-mix`, `glaze-blue-over-yellow`, `glaze-yellow-over-blue` | Equal pigment maps. Compare simultaneous mixing with 10 s between coats in either order. On this impermeable sheet, evaluate local evaporation and exponential mobile pigment loss directly. Check the actual mass in each optical layer and compare the three dry images. |
| `glaze-stack` | Add 0.18 µg of carmin at 20 s over yellow then blue. Check the two independently sealed coats and the active third layer. The light top coat keeps the earlier order visible. |
| `flooded-sheet` | Start with 18 µg/mm² of water, then add separate blue and carmin doses and a two-pigment charge. Check column kinetics through 1 s, pigment identities and budgets, common wet cells and dry-down. |

Six cases come directly from the [frozen scenes](../scenes/README.md). The offset overlap uses the blue and yellow crossing's material parameters. The third-coat test extends the blue-over-yellow fixture with the same still-film kinetics for carmin. Python replays these two constructed inputs and any scaled inputs at the requested grid and observation times. The original CPU archive remains the compatibility target for the six standard inputs.

`materials.json` contains the paired results, individual control verdicts, source hashes, device, samples and memory. The independent optical check recomputes each checkpoint image from the candidate's exported layers. A change to a pigment identity, layer order or first dose can fail even if the total mass is correct. The **still-film-v1** verdict covers the four isolated optical cases. The moving material cases retain transport errors against the CPU and an unresolved numerical quality status pending their own refinement targets. The [single-drop qualification](qualification.md) applies to a separate workload. [Per-frame checks](oracle.py) · [Paired checks](materials.py)

## Measurements

Both candidates passed all eight material cases and their paired controls on Chromium's desktop NVIDIA adapter and SwiftShader. Each run covered 48 physical checkpoints. The maximum discrepancy against the independent rendering of the exported fields was one 8-bit level. Reversing the two dry coats changed a channel by up to 26 levels. The wet mixture differed from the two dry orders by up to 17 and 16 levels. The same material controls passed with twice the grid resolution per axis on the desktop GPU.

The following warm medians cover seven whole replays on the desktop adapter at the nominal step. Each includes delivery to the solver, evolution, scheduled renders and completion. RGB errors are the largest checkpoint RMS against CPU v1. These measurements describe the individual builds. Quantitative transport equivalence is still open for moving cases.

| Case | Sweeps ms | Unsplit ms | Sweeps RGB error | Unsplit RGB error |
|---|---:|---:|---:|---:|
| Stock ink | 6.1 | 7.1 | 0 | 3.99 |
| Dilute ink | 6.9 | 7.5 | 0 | 0.41 |
| Wet overlap | 7.9 | 6.6 | 0 | 1.59 |
| Wet mixture | 5.0 | 3.6 | 0 | 0 |
| Blue over yellow | 4.5 | 2.6 | 0 | 0 |
| Yellow over blue | 4.5 | 4.9 | 0 | 0 |
| Three passes | 4.6 | 4.3 | 0 | 0 |
| Flooded sheet | 16.3 | 18.9 | 0.018 | 1.43 |

At step divisor 8 the updated solvers each passed all 50 analytical exchange observations on both adapters. Directional sweeps passed the three-drop profile on both. Unsplit had unresolved results on the original and displaced drops and failed on the reserved input. [Raw campaign and material comparisons](measurements/materials.json)

The shaders specialise to the supplied palette size. The bench exercises one, two and three pigments, with unit visibility of pore deposits. The exchange code is shared, so the analytical controls remain important for detecting common errors. These constructed ink loads check software behaviour. The [Japanese immersion study](../../research/studies/ink-dilution/README.md) documents the remaining physical error for diluted ink.

The 320 × 240 single-pigment wet window through 2.5 s also passed conservation with the new builds. The seven-replay medians increased from 16.6 to 19.5 ms for sweeps /8, 230.7 to 241.6 ms for sweeps /128, and 55.4 to 61.3 ms for unsplit /1. The respective surface-water errors stayed at 23.856, 0.211 and 0.223 µg to three decimal places. These separate sessions identify a possible performance cost to investigate with alternating build order. [Earlier measurements](qualification.md#first-hardware-campaign)
