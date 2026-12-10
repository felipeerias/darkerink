# Water and pigment in paper valleys

In the paired wash, the lowest quarter of the deep sheet carries **66.7% of the surface water at 5 s** and ends with **47.9% of the slow-capture pigment**. The flat control gives 25.0% for both. All three washes start with the same finite, uniformly distributed water and pigments. Their coefficients for absorption, spreading, capture and evaporation are identical. Only the vertical amplitude of the paper varies. [Benchmark](../cases/painting/paint_tooth.py) · [Surface transport](../transport/sheet.py)

![Comparison of elevation, surface water and dry retained pigment, and rendered wash swatches on flat, shallow and deep paper](../../examples/paper_tooth/paper-tooth.png)

A companion animation follows two brushstrokes on flat and toothed paper from application through drying. [Brushstroke animation](../../examples/paper_tooth/paper-tooth.mp4) · [Replayable brush scene](../../examples/paper_tooth/paper-tooth.json)

## Brush marks

The upper mark starts with a full brush. The lower mark starts with 270 µg of water in a brush whose full load is 600 µg. On the toothed sheet, more of that depleted brush touches the crests. Water subsequently carries suspended pigment toward the valleys. Each brush keeps the part of its load it does not deliver. Both painted panels use the same optical response and illumination. [Brush contact model](../brush/paint-brush.md) · [Scene parameters and height-map input](../painting-v1.md#setting-paper-tooth)

At 400 s the deep sheet is dry. Its 0.1 mm replay deposits 6.836 µg of pigment. Halving the time step changes the final image by 2.30 RMS levels per 8-bit colour channel. At that finer time step, halving the cell size changes the image by 7.92 levels after averaging the fine image over the coarse cells. The integrated absolute changes in the final pigment map are 0.229 and 1.198 µg, respectively. The location and strength of individual dry-brush gaps are still sensitive to resolution. The largest pigment-balance residual across all three replays is below 2 × 10⁻¹⁴ µg. [Two-stroke inputs](../../examples/paper_tooth/paper-tooth.json) · [Refinement driver](../../benchmarks/tools/refinement.py)

## Paper geometry and wash

The patch measures 8 × 6 mm with sealed lateral boundaries. Its upper surface is initially covered by a 20 µm film of water, corresponding to 20 µg/mm² and **960 µg of applied water**. The pores start dry. Each of two independent tracers contributes **5.76 µg**, or 0.12 µg/mm². The full-area dose and uniform paper mobility let a flat control expose any spurious pattern from the input, sheet edges or solver. Cells in the lowest quarter by area are selected from the common underlying height pattern, including when the surface used for flow is flat. The same geometric region is used for water, surface deposit and pore deposit. The region is resampled at each stated spatial resolution. [Model and experiment code](../cases/painting/paint_tooth.py)

A continuous seeded height function supplies three areal RMS amplitudes, 0, 6.5 and 26 µm. The model integrates each cell's mean height. The common nominal lateral wavelength of 1.5 mm sets six waves spanning 0.975–2.4 mm. All cases and refinements use seed 31. The shallow amplitude borrows one measured scale from Duncan, Vicenzi and Brogdon-Grantham. On local pristine regions of a particular rough Arches paper they found areal RMS height **6.5 ± 0.8 µm**. The deep value is a fourfold sensitivity test, and the wavelengths are assumed. The synthetic surface lacks a measured height spectrum or matching pigment map. [Surface generator](relief.py) · [Duncan et al., pristine-paper microscopy](https://doi.org/10.1017/S1551929521001516) · [Paper-tooth evidence review](../../research/studies/appearance/paper-tooth.md)

The pore capacity is 80 µg/mm². Surface and pore diffusivities are 0.46 and 0.07 mm²/s, respectively. Film-to-pore exchange is 0.12/s and evaporative demand is 0.13 µg/mm²/s. Each suspension has a 50% interfacial passage fraction, zero release and zero surface dispersion. Wet capture alone distinguishes the two tracers, at 0.005/s and 1/s. These are illustrative kinetics. Water and both species move over the same computed face fluxes. Optics only enter after the final masses have been scored. The bottom-row swatches show what the slow tracer's dry load would look like using the same fitted ultramarine spectrum on each sheet. [Transport coefficients](../transport/paint-transport.md) · [Dry optics](../optics/paint-optics.md)

## Paired comparisons

Entries under “lowest quarter” refer to that region's share of the respective **whole-sheet inventory** at the observation time. For a uniform distribution the share is 25%. The wet sample occurs at a fixed physical time in all cases. Drying continues until all surface water, pore water and both mobile pigment inventories are zero.

| Target RMS height (µm) | Realised RMS / peak to valley at 0.125 mm (µm) | Surface water at 5 s (µg) | Surface water in lowest quarter at 5 s | Pore water in lowest quarter at 5 s | Dry pigment in lowest quarter, slow / fast capture | First dry step (s) |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0 / 0 | 522 | 25.0% | 25.0% | 25.0% / 25.0% | 586 |
| 6.5 | 6.41 / 39.1 | 523 | 40.0% | 30.8% | 36.1% / 31.2% | 592 |
| 26 | 25.66 / 156.2 | 531 | 66.7% | 40.3% | 47.9% / 44.9% | 602 |

The deep case puts 66.7% of its slow tracer's **surface-retained** pigment in the lowest quarter. Only 26.1% of its **pore-retained** pigment lies there. Of its 5.76 µg total, 2.67 µg last bound inside the paper. Absorption and lateral pore transport therefore weaken the valley pattern in the final combined inventory. Fast capture reduces the final contrast under the chosen dose and kinetics. The pattern can arise through carrier flow, filtration and drying even with zero imposed mobility variation and zero pigment dispersion.

Jennings photographed Ultramarine Blue (PB29) concentrated in depressions on Fabriano cold-pressed paper while Quinacridone Magenta (PR122) showed much less preferential accumulation on the same paper type. This supports testing species-specific collection as well as topography. Both simulated tracers still substantially favour valleys on the deep sheet. The source supplies no matching areal pigment loads, rate constants or registered elevation measurements from which to infer capture, settling or aggregation. The benchmark's percentages quantify the chosen model. [Jennings, blue and magenta wash comparison](https://goldenartistcolors.com/inspiration/justpaint/paint-and-paper-making-a-watercolor) · [Evidence review](../../research/studies/appearance/paper-tooth.md)

González-Gutiérrez et al. distinguished a surface puddle, water in surface cavities and internally wet Fabriano paper. Their equal-water experiment includes no cellwise cavity heights or water distribution. The new elevation field offers a way to prescribe uneven surface storage in future replays. It supplies no calibration of relief amplitude or local contact angles for their specimens. Meniscus curvature, contact-line pinning and wet paper deformation can affect real water retention in microscopic hollows. [Fabriano experiment, Figs. 4 and 6](https://arxiv.org/pdf/1909.09098v1) · [Original equal-water comparison](../cases/painting/paint-washes.md)

## Numerical checks

With evaporation and infiltration disabled, a second problem gives an independent target. A 1.2 mm wide parabolic trough has a cell-centred bed elevation of 30(x/0.6)² µm at 0.05 mm spacing, with x in mm measured from its centre. A uniform initial film supplies 9 µg/mm². At equilibrium the depth is max(0, L − elevation), where a scalar volume constraint gives **L = 17.60764 µm**. Twenty-four of the 96 cells are predicted to dry. After 120 s of closed relaxation the largest depth error is **0.00365 µm**. A passive tracer stays at 0.01 times water loading to within 2 × 10⁻¹⁵ µg/mm². This tests a target solution independent of the numerical flux formula. [Trough calculation](../cases/painting/paint_tooth.py) · [Wet–dry and overtopping tests](../tests/test_paint_relief.py)

In the wash the base step is 0.25 s through 20 s, 1 s to 60 s, then 2 s through drying. Each successive pair in the table changes one numerical setting. Entries are percentages of the corresponding inventory within the lowest quarter of the deep sheet.

| Cell spacing (mm) | Multiplier on time steps | Surface water at 5 s | Final slow-capture pigment | Final fast-capture pigment |
|---:|---:|---:|---:|---:|
| 0.125 | 1 | 66.71% | 47.95% | 44.92% |
| 0.125 | 0.5 | 66.96% | 47.92% | 44.14% |
| 0.0625 | 0.5 | 68.74% | 49.28% | 46.48% |
| 0.0625 | 0.25 | 68.87% | 49.26% | 46.04% |
| 0.03125 | 0.25 | 69.46% | 49.86% | 47.00% |

The final grid change moves the film share by 0.59 percentage points and the dry species shares by 0.59 and 0.96 points, using unrounded inventories. An absolute share still depends on the wavelength, discretisation of the wet–dry interfaces and which cell averages fall in the lowest quarter. Across all eleven wash runs the largest absolute water and single-species residuals are below 2.6 × 10⁻¹² µg and 7.1 × 10⁻¹³ µg, respectively.

Run from the repository root to regenerate both the figure and the numerical results. The JSON includes actual heights, complete drying times, per-layer totals and valley fractions for both tracers, each wet checkpoint and the independent trough check.

```sh
OPENBLAS_NUM_THREADS=1 python3 -m reference.cases.painting.paint_tooth --jobs 4 \
    --figure examples/paper_tooth/paper-tooth.png > /tmp/darkerink-paper-tooth.json
OPENBLAS_NUM_THREADS=1 python3 -m benchmarks.tools.refinement examples/paper_tooth/paper-tooth.json \
    --jobs 3 > /tmp/darkerink-tooth-stroke-refinement.json
```
