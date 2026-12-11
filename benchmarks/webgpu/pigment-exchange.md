# Pigment capture and release in the directional solver

The original directional shader failed to conserve pigment at five combinations of grid size and time step. The revised shader passes all five on the RTX A1000 with the original 0.000001906 µg limit. Signed residuals are prescribed pigment minus the sum of surface suspension, pore suspension and deposit. A negative value indicates excess pigment in the replay.

| Grid | Nominal step divisor | Before (10⁻⁶ µg) | After (10⁻⁶ µg) |
|---|---:|---:|---:|
| 40 × 30 | 32 | +4.345 | −0.176 |
| 160 × 120 | 32 | +4.642 | −0.199 |
| 160 × 120 | 128 | −9.177 | −0.086 |
| 320 × 240 | 32 | +4.633 | −0.080 |
| 320 × 240 | 128 | −9.413 | +0.246 |

Each row covers the original 3.8 µg drop, observed after 1.5 s of wet spreading. The displaced drop from the earlier pilot also passed the selected wet and dry controls. After 150 s at divisor 128 the 160 × 120 original and 320 × 240 displaced drops had pigment residuals of +1.427 and +1.236 × 10⁻⁶ µg respectively. At the nominal step, every pixel of the original and displaced 40 × 30 replays matched the corresponding CPU image at all six observations. Fields and material budgets have separate scores. [Replay results, exact input and shader hashes](measurements/exchange-replays.csv) · [Earlier measurements](drop-study.md)

## Which transfers changed

With capture alone enabled, the old shader multiplied suspended pigment by a rounded survival probability while separately crediting the deposit. On the original 40 × 30 case the missing pigment reached 4.880 × 10⁻⁶ µg. The revised update debits and credits the same net transfer when a reservoir retains most of its original pigment. Pigment that releases and moves between the surface and pore water also has an equal and opposite transfer. Each reservoir independently switches to its direct survival probability when it loses more than half of its original contents. This preserves faint pigment tails while allowing capture and release rates to differ substantially. The capture-only residual fell to +0.196 × 10⁻⁶ µg.

On the fine grids, fixing capture exposed a second discrepancy in a flow-only replay. Each donor cell used a rounded retained fraction while its neighbour received a separately rounded face transfer. The solver now reuses the outgoing pigment mass when most of the donor's pigment remains. It stores that transfer in the face scratch slot immediately after consuming the water flux. At 320 × 240, divisor 128, correcting this operation brought the flow-only residual from −3.836 × 10⁻⁶ to +0.157 × 10⁻⁶ µg. An independent check also compares the dye distribution with the water distribution times the prescribed uniform concentration. Its integrated absolute error was below 1.32 × 10⁻⁶ µg on all three grids. Both changes use ordinary float32 WGSL and the existing buffers. [Directional shader](../../webgpu/candidates/sweeps/sweeps.wgsl) · [Mechanism isolation results](measurements/exchange-isolation.csv)

## Checks independent of CPU replay

Independent review identified a problem with choosing one arithmetic form for the entire cell. With capture at 0.05/s and release at 6/s, the intermediate shader lost 5.952 × 10⁻⁶ µg on the RTX A1000 and 2.835 × 10⁻⁶ µg on SwiftShader. Selecting the form separately for each reservoir brought the residuals to −0.753 and −0.740 × 10⁻⁶ µg. With capture at 13.01/s and release disabled, the intermediate build already passed on the hardware adapter but failed on SwiftShader (+3.103 × 10⁻⁶ µg). Both passed the revision. These comparisons use the same initial states and the 2.5 s checkpoint. [Per-adapter review cases](measurements/exchange-review-cases.csv)

- **Capture only.** With release, infiltration, flow and evaporation disabled, each wet cell obeys `mobile(t) = initial × exp(−0.045 × elapsed)`. The remainder binds to the paper. At 2.5 s the prescribed totals are 3.551965338 µg mobile and 0.248034662 µg bound. Cell density comparisons start from the actual float32 rasterisation of the prescribed input. The conservation check uses the original dose. The report also gives the signed residual against the cast input and the rate inferred independently from each reservoir.
- **Negative controls.** A 0.1% rate error preserves total pigment and fails the field check. Moving pigment to the pore reservoir also preserves total mass and fails the compartment check. A zero capture rate checks an unchanged suspension. Fast capture with a permanent deposit, fast release with slow capture, and a film at one-quarter pore capacity exercise strongly unequal rates. Positive tails between 10⁻²⁰ µg and 10⁻⁵ of the supplied pigment must agree within 0.1% relative L1 error. An injected loss of the entire tail fails this check even when it passes the absolute mass limit.
- **Drying and rewetting.** A known water dose dries by 1 s. Clear water at 2 s establishes a fully wet film and a known effective release rate. The suite checks a permanent deposit, pure release and simultaneous capture and release. The sealed fraction of the original deposit must decay as `exp(−release × elapsed)` even when pigment binds again. A software-adapter run exposed excess rounding in that fraction. The shader now computes small release losses directly.
- **Two water reservoirs.** A prescribed infiltration step fills the pores and leaves equal film and pore water densities. The filtration fraction gives distinct initial surface, pore and bound pigment. A float64 matrix exponential independently advances the four mass equations, including pigment most recently bound from pore water. The suite exercises equal rates and rates one float32 increment apart. A second assay rewets a completely dry pigment deposit containing a measured pore-origin fraction. It compares the first wet exchange with the matrix solution and checks the surviving sealed coat independently. That assay conditions its prediction on the observed dry partition.

The unchanged conservation limit applies at every observation. For the canonical capture assay the bound-field L1 limit is 1.5 × 10⁻⁶ µg. At the nominal solver step both mobile and bound fields must also agree within 0.7 × 10⁻⁶ µg. Pigment in a forbidden compartment or outside the original footprint must be exactly zero. On the hardware adapter the measured mobile rate ranged from 0.044999985 to 0.045000090 per second across 2, 10, 15, 39 and 154 wet steps. Chromium's SwiftShader software adapter passed the same analytical criteria at divisors 1, 8, 12, 32 and 128. Hardware measurements here come from one GPU. [Analytical results](measurements/exchange-analytical.csv) · [Equations and scoring](exchange_oracle.py) · [Negative-control tests](../tests/test_exchange_oracle.py)

## Reproduce

Run from the checkout, choosing a new output path for each run. The browser pilot uses the installed Chromium executable. The software path can run headless.

```sh
python -m benchmarks.webgpu.pigment_controls /tmp/exchange.csv \
  --browser chromium --windowed --solver-step-divisor 32 --analytic
python -m benchmarks.webgpu.pigment_controls /tmp/exchange-software.csv \
  --browser chromium --software --solver-step-divisor 128 --analytic
python -m benchmarks.webgpu.pigment_controls /tmp/unequal-rates.csv \
  --browser chromium --windowed --solver-step-divisor 12 --analytic-case "fast release slow capture"
python -m benchmarks.webgpu.pigment_controls /tmp/flow-controls.csv \
  --browser chromium --windowed --scale 8 --solver-step-divisor 128
python -m benchmarks.webgpu /tmp/drop-drying-regression --browser chromium --windowed \
  --candidate sweeps --case finite-drop --shifted --solver-step-divisor 32
```
