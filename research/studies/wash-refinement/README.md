# Fabriano wash spreading, rim capture and pigment retention

The published photographs locate the largest wash error on **internally wet paper**. The simulated stain is 37.6 mm wide. The two illustrated colloidal stains are about 16.2 and 5.0 mm wide. Rearranging the initial surface water at fixed volume and wetted area barely changes the freely advancing model. A separate finite-width trapping experiment tests whether a broader dry rim survives grid refinement. The pigment experiments ask how strongly the same paper can discriminate between two tracers through capture and pore passage alone. [Primary Fabriano study, Figs. 3, 6 and Table I](https://arxiv.org/pdf/1909.09098v1) · [Original wash benchmark](../../../reference/cases/painting/paint-washes.md)

![Measured and modelled stain diameters, reserved radii for the drying rim, and dry pigment in valleys under four kinetic controls](wash-comparison.png)

The follow-up [surface storage and rim geometry controls](surface-storage-and-rim-geometry.md) test a movable film on initially dry faces and measure how much the noncircular boundaries of seven photographed drops broaden a radial intensity profile.

## Wet spreading in physical units

The six photographs in the colloidal row of Fig. 6a have individual scale bars. Each early/late pair refers to when during **prewet-paper drying** the artist's drop was deposited. Each photograph shows the resulting mark. The published Fig. 6b diameter measurements use their own denominator and include error bars. We keep the plot and the six illustrated specimens as two observations of the experiment. [Photograph measurements and image fingerprint](stains.json) · [Published plot measurements](../appearance/observations.json)

| Water at deposition | Early photograph (mm) | Late photograph (mm) | Freely advancing simulation (mm) | Simulated / observed ratio to III in Fig. 6b |
|---|---:|---:|---:|---:|
| I, surface puddle | ≥57.2 (56.3–58.3 in crop) | ≥55.3 (54.8–56.0 in crop) | 54.7 | 1.454 / 6.531 |
| II, water in cavities | 44.8 (44.5–45.1) | 27.6 (27.3–28.1) | 53.5 | 1.423 / 3.459 |
| III, water predominantly internal | 16.2 (15.8–16.8) | 5.0 (5.0–5.2) | 37.6 | 1.000 / 1.000 |

We take the largest four-connected pink region in each image and convert its area to the diameter of a circle. Pink contrast is the red channel minus green in the published JPEG. Smoothing uses a one-pixel Gaussian. We subtract the panel's 10th percentile, then threshold at 8 digital levels, repeated at 4 and 12 for sensitivity. The black scale bars span 75–200 pixels. A one-pixel length error changes a diameter by 0.5–1.3%. The displayed ranges cover threshold choice only. Stage I touches the crop at all three thresholds. The photos have varying exposure, and each is a single example. The corresponding simulation thresholds dry pigment at 0.025 µg/mm², with 0.0125 and 0.05 as sensitivities. No paired optical calibration converts the two thresholds. [Native figure measurement script](measure_stains.py) · [All colour and mass thresholds](wet.json)

Each simulation starts with 306 µg/mm² of prewetting water over a 75 × 75 mm sheet and a 50 µL drop. For I, we put all the prewetting water on a connected rectangular grid. For II we put half on isolated square islands and half uniformly in the pores. For III it all starts in the pores. These choices were fixed without fitting any Fig. 6 data. The spatial period is an assumed 18.75 mm. Both surface layouts cover exactly 36% of the paper including the entire source disk. At matched surface share they have identical local depth histograms. The wetted area accessible from the drop by an unbroken wet path is 36% on the grid and 2.25% on the islands. The pattern is a connectivity control at sheet scale. Real surface cavities have a distribution of sizes, depths and spill levels. Flat-paper coefficients, drop mass, dry cutoff and pore capacity are shared with the existing wash replay. [Geometry and water budgets](../../../reference/cases/painting/wash_research.py) · [Drying-stage evidence](../appearance/paper-tooth.md)

| Fraction of prewet water on the surface | Grid, advancing (mm) | Islands, advancing (mm) | Grid, sealed footprint (mm) | Islands, sealed footprint (mm) |
|---|---:|---:|---:|---:|
| 1 | 54.68 | 54.79 | 40.61 | 12.69 |
| 0.5 | 53.43 | 53.51 | 39.16 | 12.69 |

When film can advance across dry faces, the grid and island diameters differ by at most 0.11 mm at the nominal cutoff on the 0.625 mm mesh. Conversely, sealing the initial film perimeter completely confines the filtered pigment on each isolated patch. The 12.69 mm result equals the area-equivalent diameter of the central 11.25 mm square. Sealed grid corridors reach the sheet boundary with up to 0.045 µg/mm² at that boundary. Those diameters depend on the finite sheet. In every freely advancing run the boundary stays below the lowest cutoff. The reserved II/III free-island ratio is 1.442 on the 0.9375 mm, 5 s mesh and 1.423 at 0.625 mm, 2.5 s. Its fine-grid range over the three mass cutoffs is 1.242–1.588. [Full factorial controls, both discretisations](wet.json)

Even a completely stained 75 mm square has an area-equivalent diameter of only 84.63 mm. Dividing this by the simulated 37.61 mm for III gives a maximum ratio of 2.25 under this observation operator. Increasing stage-I dispersion alone cannot attain 6.53 with this stage-III width. A moving contact line on partly saturated paper should first be tested against the absolute early/late stage-III sizes. The photographs and the normalized plot together can then test the transfer to cavity and puddle preparations. Fig. 6 leaves local film geometry, dynamic contact angles and the correspondence between optical contrast and pigment loading unresolved. [Fig. 6 and wetting methods](https://arxiv.org/pdf/1909.09098v1)

A secondary sensitivity check doubled the assumed pore capacity and increased the infiltration coefficient 100-fold in a two-by-two comparison. Each combination was applied to all three freely advancing preparations. With the original 320 µg/mm² capacity, faster uptake reduces I to 32.47 mm while III still reaches 35.35 mm. Their ordering reverses. At 640 µg/mm² and fast uptake III shrinks to 22.52 mm, but I shrinks to 25.07 mm. The resulting I/III ratio is 1.11. Doubling capacity alone yields I/III = 1.62. Capacity also enters the model's lateral mobility law, so that intervention changes more than pore headroom. These post hoc sensitivities show why fitting only the internal stain diameter could damage the puddle prediction. [Uptake sensitivities for all stages](uptake.json)

## Capture before the pinned line

The previous dry-drop run captures a substantial pigment mass in a rim whose optical width shrinks as cells get smaller. Finite-volume particle packing can generate a finite annulus on a nonporous substrate. To test whether local uptake during outward transport could do the same here, we add an irreversible surface sink in a band of width W that acts throughout drying. At distance d inside the pinned line the extra rate is k times sin²[π(1 − d/W)/2] for 0 ≤ d ≤ W and zero further in. Exactly the transferred local mass enters the deposit. The band acts only on surface suspension. This tests a prescribed capture region. Popov's moving packed front has different dynamics and material inputs. [Popov's finite-volume deposit model](https://doi.org/10.1103/PhysRevE.71.036313) · [Candidate implementation](../../../reference/cases/painting/wash_research.py)

We retain the earlier half-stock drop, complete pigment filtration, R = 2.25 mm transferred from a different Fig. 2 mark, common linear optical gain 0.01198 mm²/µg and edge evaporation. The source describes 2,490 s as the 1/e mass clock near Fig. 4 and roughly 2,500 s as the complete dry-drop evaporation time in Methods. The reference uses the latter whole-dose convention for its mean flux. Fig. 3b supplies relative radii for the pink mark. At 0.075 mm, 5 s we minimise RMS intensity error on nine alternating sampled radii over W = 0.225, 0.45, 0.675, 0.9 mm and k = 0.001, 0.003, 0.01, 0.03 /s. The selected W = 0.675 mm and k = 0.01 /s are frozen across meshes. The other nine radii test interpolation within that same specimen. The visible peak and half-height width use both sides of the largest excess above the median signal inside half radius. [Source descriptions and profile](https://arxiv.org/pdf/1909.09098v1) · [Training grid and withheld predictions](rim.json)

| Mesh (mm) | Step (s) | Capture | Peak r/R | Half-excess width / R | Reserved intensity RMSE |
|---|---:|---|---:|---:|---:|
| Fig. 3b | — | Measured | 0.920 | 0.159 | — |
| 0.050 | 2.5 | Uniform evaporation, baseline capture | 0.977 | 0.192 | 0.097 |
| 0.050 | 2.5 | Edge evaporation, baseline capture | 0.993 | 0.026 | 0.436 |
| 0.1125 | 5 | Edge evaporation, added band | 0.830 | 0.246 | 0.066 |
| 0.075 | 5 | Added band | 0.823 | 0.246 | 0.073 |
| 0.075 | 2.5 | Added band | 0.817 | 0.248 | 0.075 |
| 0.050 | 2.5 | Added band | 0.813 | 0.252 | 0.088 |
| 0.0375 | 2.5 | Added band | 0.990 | 0.249 | 0.095 |
| 0.025 | 2.5 | Added band | 0.993 | 0.243 | 0.111 |
| 0.025 | 1.25 | Added band | 0.993 | 0.036 | 0.123 |

A second peak survives at the pinned edge. About 117 µg of the 187.5 µg dose binds via the added band. At 0.050 mm the interior peak near 0.81R is taller. At both finer spacings the edge peak is taller. At 0.025 mm, halving the step from 2.5 s to 1.25 s leaves the edge peak at 0.993R and the band inventory at 116.7 µg. The taller edge spike raises the half-height above the saddle between the peaks, collapsing the reported width from 0.243R to 0.036R. The observation has one dominant peak at 0.92R. Judging only the coarser image or the integrated mass fraction would have hidden the failure. The fixed band by itself fails the mesh-refined profile test. [Per-radius predictions and grid sweep](rim.json)

The study provides concentration-dependent *image-defined* ring thickness in Fig. 3f, with a distinct normalization and threshold from our Fig. 3b half-height measure. Packing, contact-line retreat, infiltration and a saturating camera response can change the visible peak differently. Testing a consolidation front against multiple original concentrations and independent radial profiles would discriminate these alternatives. The selected band's physical size also inherits the uncertainty in R. Pham and Kumar coupled a movable contact line, evaporation, imbibition and adsorption in a reduced permeable-substrate model. Their rough-substrate calculations produce ring changes upon depinning. This provides a candidate with a distinct prediction for the time-dependent footprint and a way to challenge the fixed-radius assumption. [Fabriano figure definitions](https://arxiv.org/pdf/1909.09098v1) · [Pham and Kumar (2019)](https://doi.org/10.1103/PhysRevFluids.4.034004)

## Valley retention and particle size

Jennings observed preferential pooling of QoR Ultramarine Blue (PB29) compared with QoR Quinacridone Magenta (PR122) on Fabriano cold-pressed paper. The independent wash ratings cover seven makers. Six show stronger granulation for PB29 and one is tied. The ratings include flocculation. Neither comparison gives registered dry pigment mass by elevation, specific pore passage, or a settling speed. [Jennings, paired washes](https://goldenartistcolors.com/inspiration/justpaint/paint-and-paper-making-a-watercolor) · [Ratings and exact paint comparisons](../appearance/paper-tooth.md)

We applied a spatially uniform 20 µg/mm² wash containing four independent tracers to the same generated 8 × 6 mm patch. Each received 0.12 µg/mm². Capture is 0.005/s or 1/s. The pore interface either retains every incident particle or lets all enter with carrier water. The 6.5 µm setting is an RMS scale reported on pristine rough Arches at a different observation scale. The generated spatial pattern and the exaggerated 26 µm control are assumed. The 0.5 µm control uses the scene's amplitude on this common synthetic topography. The valley region is the lowest quarter identified on that pattern, retained as a spatial mask even at zero relief. [Uniform wash benchmark](../../../reference/paper/paper-tooth.md) · [Surface measurements](../appearance/paper-tooth.md)

| RMS relief | Slow capture, filtered | Slow capture, full passage | Fast capture, filtered | Fast capture, full passage |
|---|---:|---:|---:|---:|
| 0 µm | 25.0% | 25.0% | 25.0% | 25.0% |
| 0.5 µm | 27.2% | 25.5% | 25.5% | 25.5% |
| 6.5 µm | 45.9% | 27.6% | 31.3% | 31.2% |
| 26 µm | 70.1% | 28.5% | 46.7% | 46.3% |

With slow capture at 6.5 µm and full passage, 92.4% of the final tracer mass last bound in the pores. Combining rapid capture with the same passage lowers that share to 11.1%. Accordingly, the direction of the capture-rate effect on valley contrast **reverses** with passage. This rules out inferring a unique “granulation rate” from one qualitative wash pair. The two meshes agree on the directions. At 26 µm slow/filtered, the share changes from 67.6% at 0.125 mm to 70.1% at 0.0625 mm. [Per-layer inventories, controls and scale estimates](granulation.json)

Table I of the Fabriano paper reports dynamic-light-scattering modes of **1.669 and 3.810 µm** for Winsor & Newton Ultramarine and **0.099 and 0.272 µm** for Permanent Rose. The latter is a quinacridone formulation distinct from Jennings's QoR PR122. For a dilute sphere, Stokes settling speed is Δρgd²/(18η) and Stokes–Einstein diffusivity is kᵦT/(3πηd). Using a 20 µm film, 295.15 K, 1 mPa·s and an assumed excess density range of 500–1500 kg/m³, the ultramarine modes take **1.7–26 s** to settle through the initial film. The rose modes take **331–7,491 s**. Corresponding vertical Péclet numbers vH/D span 59–2,091 and 0.012–0.761. These are quiescent unbounded-sphere estimates. The decreasing film height, binder rheology, agglomeration, particle shape and near-wall interactions matter for transfer. The DLS modes and ordinal washes support a size-sensitive candidate alongside the pore-passage control. A quantitative named-paint preset would require matched suspension and deposition data. [Particle measurements, Table I](https://arxiv.org/pdf/1909.09098v1) · [Single-sphere sedimentation and diffusion scales](https://doi.org/10.1122/1.4722880)

## Replay

Run at the repository root with Python, NumPy, SciPy and Matplotlib. The photograph extraction additionally needs Poppler and Pillow. Each control checks complete drying, mobile pigment and the species and water ledgers. Output records keep the per-run errors. The figure uses frozen model predictions and the digitised numbers, so it can be regenerated without redistributing photographs. [Wash controls](../../../reference/cases/painting/wash_research.py) · [Regression checks](../../../reference/tests/test_wash_research.py)

```sh
curl -fL https://arxiv.org/pdf/1909.09098v1 -o /tmp/fabriano-wash.pdf
python3 research/studies/wash-refinement/measure_stains.py /tmp/fabriano-wash.pdf
OPENBLAS_NUM_THREADS=1 python3 -m reference.cases.painting.wash_research wet --jobs 3
OPENBLAS_NUM_THREADS=1 python3 -m reference.cases.painting.wash_research uptake --jobs 3
OPENBLAS_NUM_THREADS=1 python3 -m reference.cases.painting.wash_research rim --jobs 3
OPENBLAS_NUM_THREADS=1 python3 -m reference.cases.painting.wash_research granulation --jobs 3
python3 research/studies/wash-refinement/plot.py
python3 -m unittest reference.tests.test_wash_research
```
