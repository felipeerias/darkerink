# Surface storage and the geometry of a watercolour rim

On the internally wet Fabriano sheet, a local water storage threshold brings the predicted early stain to **16.20 mm** against **16.24 mm** observed. The same threshold misses the late specimen by **11.2 mm** and restricts the pooled and cavity washes too strongly. A second comparison, using the outlines of seven dry Permanent Rose stains, finds that a one-pixel line can produce a circularly averaged apparent rim **0.104–0.184 radii wide**. Together these experiments identify two useful measurements for the reference bench: the wet area accessible from a newly deposited drop, and an intensity profile registered to the local stain boundary. [Experimental photographs and definitions, Figs. 3, 4 and 6](https://arxiv.org/pdf/1909.09098v1)

## Can a partially trapped surface film account for the wash sizes?

An existing control lets the film spread freely. Another seals its initial footprint. Here a cell can still infiltrate and evaporate all its surface water, but a loading of H µg/mm² must accumulate to spill over a face. On either side the head available for lateral flow is max(h − H, 0). The solver uses the existing implicit conservative sill flux and carries pigment with transferred water. Dispersion uses the connected film thickness. A second control gives faces with prewet film on **both** sides H = 0 throughout the experiment. In both cases the drop can advance across previously unpainted faces. H is an effective storage depth, in µm for water, and has no independent measurement on the specimens. The wet corridors and isolated cavities are synthetic geometries with the same initial area. [Implementation](../../../reference/cases/painting/wash_storage.py) · [Initial preparations, capacities and observation cutoffs](README.md#wet-spreading-in-physical-units)

We use one measurement to calibrate H, the area-equivalent diameter of the early stage-III photograph at a red–green contrast of eight levels above the estimated background. On the 0.9375 mm grid at 5 s, trial depths of 0, 19.125, 76.5, 306 and 1,224 µm bracket the observed 16.24 mm. Five bisections give the tested best fit H = 234.28 µm and 16.11 mm at the nominal simulated cutoff of 0.025 µg/mm². The cutoff counts cells and the objective has plateaus. We retain the same H for all subsequent runs. I, II and late III were excluded from this fit. These are retrospective checks on a published figure already examined in the earlier study. [Complete fit, controls, budgets and refinements](storage.json)

| Preparation | Early / late photo, mm | Free film, mm | Common storage, mm | Storage with open prewet paths, mm |
|---|---:|---:|---:|---:|
| I, connected puddle | ≥57.2 / ≥55.3 | 54.68 | 29.69 | 38.99 |
| II, cavities | 44.8 / 27.6 | 53.51 | 21.90 | 22.08 |
| III, internal | 16.2 / 5.0 | 37.61 | 16.20 | 16.20 |

The table uses 0.625 mm cells and a 2.5 s step. At 0.9375 mm, halving the step changes the selected nominal diameters by at most 0.55 mm. Refining space at that shorter step changes them by at most 0.54 mm. These are changes between runs, with no extrapolation to zero spacing. Across all controls, water and pigment budgets close within 1.3 × 10⁻⁸ µg and 7.8 × 10⁻¹² µg, respectively. The largest fine-grid puddle extent with open prewet paths is 42.57 mm at the lowest pigment cutoff. Stage-I deposits at the sheet boundary remain below that cutoff. Both stage-I photographs are cropped. [Measured footprints and threshold sensitivities](stains.json) · [Unrestricted-film controls](wet.json)

Keeping the connecting corridors mobile adds 9.30 mm in I and only 0.18 mm in II on the finer mesh. This distinguishes connectivity from simply increasing the shared film mobility. Its I/III and II/III diameter ratios are 2.41 and 1.36. The separate Fig. 6b plot gives 6.53 and 3.46. A single uniform internal preparation necessarily predicts one diameter for both early and late. At the model cutoff even the lowest-error early fit strongly overshoots late III. A material preset shared across these stages needs evidence about the initial free-film geometry, local moisture or hysteresis. Measurements of the visible pigment front and liquid boundary at the same times would distinguish paint that arrests in a still-mobile film from a film that arrests. The fit provides a sensitivity scale for this hypothesis. The physical comparisons do not support promoting H to a Fabriano property. [Fabriano paper and time sequences](https://arxiv.org/pdf/1909.09098v1)

## How much can the photographed contour broaden a narrow rim?

The paper defines radial intensity as a circular angular average and normalises radius by the maximum stain radius. A locally narrow ring on a scalloped or elliptical stain crosses different angles at different radii. To test the magnitude, we extracted all seven swatches in the Permanent Rose row of Fig. 3a, keeping their printed order. The montage has seven columns and its caption lists six nominal concentrations. We retain column numbers instead of guessing a dose assignment or which photographed droplet supplied Fig. 3b. The native panels have roughly 50–80 pixels across each stain. They constrain gross shapes and image-defined widths. [Primary figure and radial observable](https://arxiv.org/pdf/1909.09098v1) · [Figure extraction and measurement](measure_rim_geometry.py)

For each panel the outer contour comes from the largest filled four-connected region above its border median red–green contrast by eight levels, with four and twelve as sensitivity settings. Channel images are smoothed with a one-pixel Gaussian. Each contour is measured from its area centroid along 360 rays. One coordinate uses the maximum radius across rays. A second stretches each ray to place its own outer edge at one. As a geometrical control, a one-pixel inner boundary of the actual mask supplies the entire signal, given the same one-pixel smoothing and bilinear sample operator. For the measured stain we use loss of green-channel brightness relative to the median panel border. The solver and the publication have different optical observables. The table applies a common image-width measure to the photograph and the control. [Results by panel, cutoff and angular sampling](rim-geometry.json)

| Printed column | Circular thin-line peak / R | Circular thin-line width / R | Edge-aligned thin-line width / R | Edge-aligned photo peak / local R |
|---|---:|---:|---:|---:|
| 1 | 0.920 | 0.104 | 0.090 | 0.904 |
| 2 | 0.896 | 0.155 | 0.088 | 0.896 |
| 3 | 0.836 | 0.184 | 0.083 | 0.000 |
| 4 | 0.836 | 0.175 | 0.074 | 0.892 |
| 5 | 0.916 | 0.179 | 0.079 | 0.876 |
| 6 | 0.860 | 0.159 | 0.091 | 0.828 |
| 7 | 0.908 | 0.124 | 0.081 | 0.012 |

Width uses the two half-height crossings above the median inner-half-radius intensity. The peak is the global maximum. A central maximum in columns 3 and 7 makes their measured width unsuitable for a rim comparison. Circular averaging puts a geometrically thin edge at 0.836–0.920R. Its visible width alone spans the 0.159R reported for the separate Fig. 3b curve. When each ray follows its own contour, all thin-control peaks move to 0.984–0.988 of local radius. The observed column-6 edge-aligned maximum stays at 0.812–0.832 over the three cutoffs. The respective images therefore retain evidence for an inboard optical peak. Doubling the number of rays changes every finite width at the nominal cutoff by less than 0.00009R. Optical transfer, native photographic resolution and segmentation remain larger uncertainties. [Native image measurements](rim-geometry.json) · [Earlier finite-width trapping experiment](README.md#capture-before-the-pinned-line)

For an accuracy test, retain both the circular profile and the distribution relative to the local boundary. The latter controls for shape. Record the footprint shape, pixel scale and blur before interpreting a change in either peak. The existing transport model still produces a mesh-sensitive edge spike on a circular domain. The geometrical control explains how some apparent broadening can arise independently of transport. A bound pigment density, camera response and contact-line trajectory must be measured independently to turn an offset in the optical signal into a physical capture depth.

## Replay

```sh
OPENBLAS_NUM_THREADS=1 python3 -m reference.cases.painting.wash_storage --jobs 3
python3 -m unittest reference.tests.test_wash_storage reference.tests.test_wash_research
curl -fL https://arxiv.org/pdf/1909.09098v1 -o /tmp/fabriano-wash.pdf
PYTHONPATH=. python3 research/studies/wash-refinement/measure_rim_geometry.py /tmp/fabriano-wash.pdf
```

The PDF fingerprint is recorded in the measurement output. Extraction requires Poppler's `pdfimages`. The repository distributes the measurements and code under the project terms and links the authors’ original material.
