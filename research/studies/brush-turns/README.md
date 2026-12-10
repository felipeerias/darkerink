# A round brush pulled through a right angle

A robot-painted corner gives us two distinct observations. At a 10 mm tool setting, tracking the **centroid** of the contact predicts the traced bend markedly better than tracking the **flat root** of the tuft. With the published brush lag, the errors are 0.22 and 4.66 mm RMS respectively. At a 3 mm setting, both native footprints straighten too early when compared with a second physical stroke. The latter comparison measures the edges of the deposited mark itself. [Karimov et al. (2024), Figs. 10, 12 and 13](https://doi.org/10.3390/robotics13060094) · [Executable benchmark](../../../reference/cases/painting/brush_turn_benchmark.py)

![Left, measured centreline stations and two simulated contact paths. Right, photographed and predicted edge intervals at five sections of a thinner stroke.](brush-turns.png)

## Thick stroke, centreline in millimetres

Karimov et al. used a synthetic Malevich 6 round brush on a robot. Figure 12a has the authors’ manually marked centreline on the scan of a stroke painted on canvas. We extract the nine vertices of the **solid yellow measured trace** from the publisher's PDF. The 10 mm bar spans 24.051 figure-coordinate units. The embedded scan has a pitch of 0.125 mm on both axes. Figure 10 independently supplies two plotted measurements of the lag from handle axis to centre of force at the same 10 mm setting, 13.000 and 13.060 mm. We take their mean. Equation 25 as printed gives −5.2 mm at that setting using its rounded coefficients. Figure 10 and the 13.0 mm value quoted in §3.4 agree with each other. [Trace and split](centreline.csv) · [Measured radii](radii.csv) · [Publisher PDF, pp. 14–16](https://mdpi-res.com/d_attachment/robotics/robotics-13-00094/article_deploy/robotics-13-00094-v2.pdf#page=14)

The horizontal origin is the incoming arm through station 1. The height of the outgoing arm is the mean ordinate of the two farthest markers, stations 8 and 9. We reserve these three for registration and score stations 2–7, six correlated positions on one physical turn. No scored position sets the brush radius, translation or angle. The source describes separate canvas calibration observations and a verification example on a calibration canvas. The individual stroke identifiers and raw robot logs are unavailable, so independence across specimens is unknown. We assume the two straight handle legs align with the axes of the scan.

The handle travels up, then turns 90° to the right at constant depth. The preparatory leg is 45 mm, long enough to stretch both models. We use the paper's 80 mm outgoing travel and a constant 25 mm/s, its example of a quasi-static speed. The comparison uses position along the path. Actual Figure 12 timestamps and pressure histories are unavailable. Both modes call the same contact integrator as the reference brush. For a taut parabola the area centroid is two-fifths of the longitudinal extent behind its root. The study's force centre and manually estimated mark midline can depart from this proxy. [Reference footprint and input conventions](../../../reference/brush/paint-brush.md)

| Brush geometry | Mode | RMS at 1 mm mesh | RMS at 0.25 mm | RMS at 0.0625 mm | Finest signed bias | Finest max absolute error |
|---|---|---:|---:|---:|---:|---:|
| Native composite | Flat root | 4.915 | 4.952 | 4.961 | −4.141 | 8.764 |
| Native composite | Centroid | 2.230 | 2.275 | 2.286 | −2.032 | 3.664 |
| Matched 13.030 mm lag | Flat root | 4.605 | 4.653 | 4.664 | −3.920 | 8.177 |
| Matched 13.030 mm lag | Centroid | 0.276 | 0.228 | 0.216 | +0.183 | 0.336 |

All errors are mm, measured vertically at the observed horizontal stations. Positive error places the centre farther below the outgoing handle path. The native Wang/Chen composite has a straight-run centroid lag of 8.781 mm at 10 mm penetration. Matching the Malevich lag uniformly scales both native footprints by 1.484 in the plane, without changing the common handle path, depth setting or physical substep resolution. Mesh here controls contact-motion sampling, with a maximum substep of 0.4 mesh spacings. The flat-root mode's rotating contact initially carries its centroid 4.93 mm to the *left* of the incoming axis in the matched run. By the first scored station it has swung back and straightened too far. The centroid mode follows the observed gradual bend.

For constant lag and this right angle, the paper's taut towing solution has angle α = 2 atan(exp(−s/r)) following a handle displacement s. With the calibrated radius it gives 0.212 mm RMS at the six measured stations. Refining the centroid replay from 1 to 0.0625 mm puts its predictions within 0.006 mm of that solution at those stations. The analytic solution checks the integrator. The six manual scan positions supply the physical score. The authors' §3.4 reports an RMSE of 0.05 using their own coordinates and error evaluation. Our registration, exclusions and fixed-x interpolation define a separate score. [Equation 7 and §3.4](https://www.mdpi.com/2218-6581/13/6/94)

**Sensitivity.** Re-registering on the two straight arms of the underlying greyscale scan at thresholds 160, 190 and 220/255 gives 0.18–0.33 mm RMS for the calibrated centroid and 4.85–5.01 mm for the flat root. Shortening or lengthening the measured radius by the 0.58 mm RMS scatter of the Figure 10 canvas fit gives 0.20 and 0.56 mm for the centroid. Perturbing the 10 mm scale-bar span by one scan pixel gives 0.14–0.31 mm. These variations probe measurement and setup sensitivity. Each stroke has a single manual trace. There are no repeat scans or blinded annotations from which to estimate a confidence interval. [Scan-derived levels and widths](scan-registration.csv)

**Width is a separate failure.** Across the threshold sweep the scan gives incoming widths of 7.13–7.38 mm and outgoing widths of 6.19–6.88 mm on selected straight sections. The native footprint width is already 11.48 mm. Uniform scaling to match the lag gives 17.03 mm. The different tufts need independent width and lag calibration. Visible paint width can also differ from contact width through loading and contact with the surface.

## Thin stroke, deposited edges in incoming stroke widths

Figure 13a supplies an experimental silhouette at a 3 mm setting. We use only its left, physical panel. The adjacent panel is the authors' simulation. There is no scale bar, so converting these pixels to millimetres using our own brush width would manufacture a validation. Instead, each geometry uses its own incoming stroke width as unit length. We measure both edges where the paper mark crosses five vertical sections, at 1, 2, 3, 4 and 6 widths to the right of the incoming arm. The straight incoming and far outgoing arms set the axes. All five sections of the bend are excluded from registration. At the central threshold the incoming width spans 29 source pixels. [Measured sections](thin-sections.csv) · [Figure 13a, p. 16](https://mdpi-res.com/d_attachment/robotics/robotics-13-00094/article_deploy/robotics-13-00094-v2.pdf#page=16)

We sweep a native 3 mm-deep brush over a flat sheet through the production `BrushStroke.advance_to` entry point. The finite reservoir supplies a positive dose throughout. The two edges enclose the cells receiving water before paper transport, and the section midline averages their heights. The benchmark uses the paper's nominal depth without fitting the footprint to this second bend. It assumes a constant depth through the corner and compares the model's fresh support with the published solid-black stroke mask. Pigment contrast, paper spread and lifting at each end could move an observed edge. We sample ahead of the lift. [Reference brush](../../../reference/brush/contact.py)

| Mode | Both-edge RMS, 8 cells/width | 16 cells/width | 32 cells/width | Midline RMS, 32 cells/width |
|---|---:|---:|---:|---:|
| Flat root | 0.830 | 0.842 | 0.841 | 0.835 |
| Centroid | 0.765 | 0.750 | 0.763 | 0.757 |

Errors use incoming stroke widths. At one width to the right, the scanned midline lies **1.47 widths** below the outgoing arm. The fine flat-root model gives 0.04 and the centroid model 0.20. Thresholds of 64 and 192/255 move the centroid's overall edge RMS to 0.77 and 0.71 widths. Both modes substantially underpredict the bend on this independent silhouette. The right-hand plot offsets model bars horizontally by ±0.08 widths for legibility. They are scored at the same five stations as the physical stroke.

## What the two tests justify

For a slow, fully extended brush changing direction by 90°, the centroid rule with a measured lag reproduces one round brush's centreline. For material presets, the evidence favours calibrating **lag and width independently at several depths**, then checking deposited edges on other strokes. Sampling the whole mark is important even when the centreline passes. A perpendicular turn leaves an already taut tuft stretched. Neither example exercises slack take-up after reversal, the circle-to-parabola interpolation, a pause with changing pressure, tuft rotation or changes in water and ink transfer. Section 3.5 reports up to 5 mm displacement between reference and painted points across repeated liner-brush lettering. That different brush and task give context for variability, without setting an error tolerance for these two turns. [Karimov et al., §§2.2, 3.4–3.5](https://www.mdpi.com/2218-6581/13/6/94)

Two literature leads narrow the search for human turns. Xie et al. filmed ink on calligraphy paper from below and tracked footprint orientation and shape frame by frame for six artists. That view could test how the contact outline recovers through a reversal if the underlying frames become accessible. CalliSense records brush orientation, writing video and finger pressure. Its Figure 18 shows grip changes around a teacher’s turns. It can constrain when to change a gesture, while conversion from finger grip to normal force on the sheet would require separate evidence. [Xie et al., §3.1 and Fig. 4](https://www.ms.k.u-tokyo.ac.jp/sugi/2015/IJCAI2015.pdf#page=4) · [CalliSense, §§4–5](https://doi.org/10.1145/3706598.3714176)

## Reproduction and attribution

From the repository root, use Python and NumPy for the replay. MuPDF's `mutool` is needed only to repeat the PDF extraction. The script checks the SHA-256 of the publisher's v2 PDF, then reads the blue experimental disks from Figure 10, the gold measured line and scale bar from Figure 12, and the two embedded scans. It never uses the red simulated trace to generate the measurements. The original PDF stays external.

```sh
python3 -m reference.cases.painting.brush_turn_benchmark --details
python3 -m unittest reference.tests.test_brush_turn_benchmark
curl -sS -L --fail https://mdpi-res.com/d_attachment/robotics/robotics-13-00094/article_deploy/robotics-13-00094-v2.pdf -o /tmp/karimov-brush-v2.pdf
python3 research/studies/brush-turns/extract.py /tmp/karimov-brush-v2.pdf
MPLBACKEND=Agg python3 research/studies/brush-turns/plot.py
```

Figure source and derivative data attribution: Artur Karimov, Maksim Strelnikov, Sergei Mazin, Dmitriy Goryunov, Sergey Leonov and Denis Butusov, *Physically Motivated Model of a Painting Brush for Robotic Painting and Calligraphy*, Robotics 13(6), 94 (2024). The CSVs contain our extraction, unit conversion, registration and threshold summaries of the authors' figures. The comparison plot adds DarkerInk predictions. The source observations are available under CC BY 4.0. The benchmark and extraction code are MPL 2.0. [Article and licence notice](https://doi.org/10.3390/robotics13060094) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
