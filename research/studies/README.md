# Reference knowledge base

The [transient infrared measurements](print-geometry/infrared-transients.md) add two cooling histories and the positions of the centreline minima. The [soot evidence review](strip/soot-evidence.md) compares retained ink solids and depth-dependent optical response. The [CPU reference gallery](../../examples/README.md) connects these measurements and the mark studies to executable simulations.

Twelve literature-based studies connect the simulation brief to physical observations. The records include source figures, materials, units, extraction procedures, fit/evaluation splits, signed errors and limitations. Their scripts are small research comparisons. An error below belongs to the named material, observable and model. The [v1 scope report](../../reference/painting-v1.md) records which observations have been replayed on the coupled model.

The paper-tooth study adds dry-paper microscopy, paired granulating and staining washes, and four records of water remaining in surface cavities during drying. [Measurements and evidence limits](appearance/paper-tooth.md) · [Reference simulation](../../reference/paper/paper-tooth.md)

## Results by question

| # | Experiment and evidence | Result to carry into implementation |
| ---: | --- | --- |
| 1 | [Filter-paper wet-front height and absorbed mass](transport/README.md#1-height-and-mass-on-a-supplied-strip). Fit one width, evaluate two others. | Including evaporation reduced height RMSE from 2.86 to 1.07 mm on the 2 mm strip and from 3.25 to 2.32 mm on the 10 mm strip. Both mass predictions remain biased low. Expose both observables. |
| 2 | [Front after reservoir withdrawal](transport/README.md#2-continued-advance-after-reservoir-removal). Three reserved observations. | The front continued by about 5.75 mm in 30 s using the figure’s inferred units. Freezing the wet region on withdrawal fails here. The distance alone cannot fix the mobile water volume. |
| 3 | [Calligraphic ink dilution and overlaps](appearance/README.md#3-diluting-and-crossing-black-ink). Reserved 70% preparations and crossing measurements. | One ink had higher reflectance at 70% than at either fitted endpoint. A monotone law missed by about 16 percentage points. A follow-up study identified 五百 on polyester and a saturating model predicted its 70% scanner-derived lightness within 1.03 L*. |
| 4 | [Water and dissolved dye line widths](transport/README.md#4-retardation-of-a-dissolved-colourant). Reserve two of five dose rates. | Moving dye with the wet front gave 2.67 mm dye-width RMSE. A fitted retardation factor gave 0.036 mm. This constrains separation in the authors’ dye/printing-paper system. Soot retention needs its own evidence. |
| 5 | [Japanese strip revisited](strip/README.md). Three dry endpoints, two concentrations, eight synthetic sheets. | Separate changes to retention and optical response can produce identical scans. A fitted dark rise leaves the pale band and roughness unexplained. Keep the original three measurements together when comparing models. |
| 6 | [Equal-volume drops on Xuan papers](marks/README.md#6-finite-ink-drops-on-xuan-paper). One paper calibrates area, two are reserved. | The largest stain had the smoothest edge. Adding an initial spherical-cap footprint changed either held-out area prediction by less than 0.03 cm². These final areas hardly discriminate the two tested spreading mechanisms. |
| 7 | [Calligraphy brush footprint](marks/README.md#7-brush-height-and-footprint). Reserved contact depths. | Accounting for lateral offset reduced held-out offset RMSE from 0.371 to 0.113 cm. Width changed little between models. The original drag plot omits its ordinate labels, so the record includes a separate dimensioned comparison. |
| 8 | [Water added to existing ink marks](marks/README.md#8-rewetting-a-previously-written-mark). Ordinal comparison on one paper. | Added water visibly moves dark pigment beyond one formulation’s mark. The second mainly shows a water halo. Permanent deposits miss the first outcome. The photographs give no release rate. |
| 9 | [Rims on dry-paper watercolour drops](appearance/README.md#9-drying-watercolour-rims). Reserved concentrations and profile radii. | A conservative outward flow peaks at the perimeter. The measured signal peaks near 0.92 of the stain radius and then declines. Compare radial profiles as well as total pigment and rim thickness. |
| 10 | [Prewetted watercolour washes](appearance/README.md#10-washes-on-prewetted-paper). Reserve the surface-cavity preparation. | At equal water loading, the pooled and internally wet preparations have markedly different diameters and morphologies. The middle condition defeats a binary surface-wet rule. Retain information about water distribution. |
| 11 | [Dry spectra of watercolour mixtures](spectra/README.md). Calibrate on 49 single-paint swatches and reserve all 348 mixtures. | Finite-layer absorption and scattering reduced spectral RMSE from 0.1835 to 0.1093 and mean ΔE76 from 21.25 to 11.41. Systematic error remains visible in the [mixture comparison](spectra/mixture-errors.png). |
| 12 | [Complete ink drawings and brush variants](marks/README.md#12-held-out-drawings-and-a-brush-size-comparison) and [successive physical states and paired papers](sequence/README.md). Fit one public drawing and score five others. | A soft deposit lowered mean image RMSE from 0.0904 to 0.0797, but still filled every gap in a fish drawing where 12.71% of sampled path pixels showed a gap. A public sequence gives two reserved junction measurements. Transferring the practice-paper area to fine paper overshot by 4.39 percentage points. The full annotated collection remains gated. |

The [subsequent research baseline](../baseline.md) extends these twelve studies with measured turn geometry, dilution controls, fluid pickup, wash and rim refinements, named-pigment evidence, glazed colour, wet sheen and sheet deformation.

## Consequences for a reference implementation

The [water simulation](../../reference/cases/README.md) follows up case 1 with a dry pore-volume estimate and a [section-by-section moisture benchmark](moisture-profile/README.md) on a second material. It compares changes to the transport law against measured local water content as well as camera height and total mass.

The [Whatman Grade 1 replay](../../reference/cases/strips/whatman-grade1.md) tests material transfer using 48 recoverable section means, the published hydraulic inputs and the authors’ plotted prediction. [Experimental observations](whatman-grade1/sections.md) · [Material measurements](whatman-grade1/material.md)

The dissolved-dye component follows up case 4 with two other porous materials. Rath and Toley provide paired water and dye measurements on initially dry strips, plus a concentration gradient on prewetted nitrocellulose. On Venditti's treated printing paper, a separate speed sweep tests how far a width relation calibrated at one print speed transfers. [Paired section assays](paired-dye/observations.md) · [Prewetted-strip crossings](paired-dye/nc-red-crossings.md) · [Speed-sweep comparison](transport/venditti-speed.md)

The finite-dose replays compare maximum printed line widths against a timed, calibrated moisture measurement on the same paper grade. A 60 µL source on a separate nitrocellulose strip gives an independent check of depletion and subsequent movement. [Time-specific water measurements](transport/venditti-dynamics.md) · [Finite-well front data](finite-reservoir/observations.md) · [Printed-line comparison](../../reference/cases/printing/printed-line.md)

Depth-resolved NMR on an uncoated kraft sheet gives separate observations of the advancing liquid front and thickness increase. It supports a delayed structural response after wetting under the conditions of that experiment. [Depth measurements and extraction](depth/README.md) · [Swelling replay](../../reference/cases/strips/swelling.md)

* **Observe water, pigment and dry tone independently.** The wet mass and front can disagree on a single material. Visible colour can trail water. Two mechanisms can generate exactly the same dry scan. A match to one endpoint cannot establish the entire causal chain. Cases 1–5 supply distinct checks.
* **Carry material history where it affects the next mark.** Mobile water persists after a reservoir is removed, water in different parts of a sheet gives different wash geometries, and pigments respond differently to rewetting. Cases 2, 8 and 10 constrain the behaviours. Their data leave several possible exchange laws.
* **Keep brush geometry measurable before coupling it to flow.** The brush footprint has an offset, and photographs of complete marks expose gaps that simple deposits fill. Width alone misses both effects. Cases 7 and 12 link a component test to a drawing-level failure.
* **Evaluate the spatial distribution and colour of a deposit.** Cases 5, 6 and 9 expose errors in fringes, edges and rim location even when a dark height, area ordering or mass balance looks plausible. Case 11 gives a dry spectral benchmark under one substrate and viewing geometry. A simulation of wet appearance still needs independent observations.

On the Mondi printing paper, published measurements constrain the total water capacity and the region wetted along the page. Thickness responses on a related paper provide a sensitivity scale for fibre kinetics. The same Mondi study also pairs thermal and optical profiles with a moving print. The full-print hydraulic comparison tests near-nozzle moisture, width and wet end at a known dose. [Capacity and kinetic evidence](fibre-exchange/README.md) · [Measured wet ends](print-geometry/README.md) · [Transverse water comparison](../../reference/cases/printing/print-mechanisms.md) · [Planar reference](../../reference/cases/printing/planar-line.md) · [Hydraulic comparison and source audit](../../reference/cases/printing/hydraulic-prints.md)

## Running the knowledge base

Run the following from the repository root. Python 3.11 or later, NumPy, Pillow and SciPy cover the numerical replays. Reproducing observations directly from a publisher’s PDF also requires the extraction tools listed in the corresponding study. The repository contains the project’s extractions, calculations and scripts. The records link the original papers and explain material-specific assumptions and source use.

```sh
python3 research/studies/transport/replay.py --details
python3 research/studies/appearance/replay.py
python3 research/studies/strip/replay.py
python3 research/studies/marks/replay.py
python3 research/studies/sequence/replay.py
```

Case 11 reads three checksum-pinned inputs: the authors’ swatch ZIP and the CIE observer and illuminant files. Its [download and replay commands](spectra/README.md#replay) reproduce the figures in the table. The [first strip benchmark](japanese-ink-strip/README.md) includes the original scan-processing tests and measurement conventions.

These are comparisons against already published conditions. “Reserved” means excluded from the fit. Digitised figure readings carry plot-resolution uncertainty, and observations sampled at several times within one run are correlated. Numerical budget checks verify a calculation. Physical accuracy requires an independent measurement of the corresponding quantity. Study-specific errors are recorded in physical or explicitly normalised units so a future implementation can be evaluated against the same evidence.
