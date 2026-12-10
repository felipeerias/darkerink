# Six complete paintings from published stroke-order diagrams

On five reserved drawings in Madono and Simo-Serra’s Fig. 5, the layered painting reference overpredicts equivalent stroke width by **3.91 figure pixels** on average. It deposits visible ink along the entire marked path in every drawing. In the fish picture, **12.71%** of the measured inner stroke band is a gap. The simulations also give lighter junctions on all five reserved drawings. A simple uniform Gaussian spreading model fitted on the same first drawing predicts the final images more closely. [Authors’ paper, Fig. 5 and §5.1](https://esslab.jp/publications/MadonoPG2023.pdf) · [Painting replay](paint_drawings.py) · [Original extraction and simpler models](../../../research/studies/marks/README.md)

## What was supplied

The public figure pairs six 292 × 292 artist-reference pictures with colour-coded diagrams traced from those pictures. The colour bar gives stroke order. The existing extractor identifies 8, 11, 12, 9, 13 and 9 distinct visible stroke labels on the six rows. Only the coloured diagrams supply the painting input. Each stroke's visible mask is treated as a prescribed surface dose of 12 µg/mm² water and 0.24 µg/mm² carbon. The actual artist's dose, physical size, pen motion, force, lift and refill times are unavailable. The assumed scale is 0.25 mm per figure pixel, or a 73 × 73 mm sheet. The dark photographs supply the target after subtracting the blank-paper cast. This is a retrospective test conditioned on the traced geometry. Segments hidden under later marks in the order diagrams are unknown. [Authors’ paper and supplementary materials](https://diglib.eg.org/items/194d937f-f7c2-4980-bea7-0cd771e103ec) · [Figure extraction and inclusion rules](../../../research/studies/marks/measure.py)

Each complete stroke enters instantaneously every two model seconds through `Painting.apply`. Surface and pore water, suspended carbon and bound carbon evolve between strokes until full drying. The assigned dose ranges from 4.10 to 7.96 mg water per picture. All six pictures use the default homogeneous paper and a colourant with a 60 s wet capture half-life, complete interfacial passage and zero release. These assumptions reuse the earlier Xuan paper scales and the Japanese strip capture time. They lack an independent identification on the artist's paper. The benchmark isolates the downstream response conditional on prescribed masks. Brush footprint, depletion and contact damage require a different input with positions, pressure, timing and delivered mass. [Transport assumptions](../../transport/paint-transport.md) · [Brush model](../../brush/contact.py)

The colourant uses the v1 finite-layer carbon spectrum, its nominal paper backing, a D65 illuminant and sRGB response. At each cell the ordered dry optical layers yield the RGB value. We convert to 8-bit grayscale, divide by the rendered blank-paper grayscale, then take one minus that ratio. This width and intensity comparison uses camera-relative darkness, with the source camera response and actual paper spectrum unknown. Only row 1 fits the optical mass scale by minimising pixel-wise mean squared relative-darkness error. The fit gives **0.6553 µg/mm²** per optical unit. A constant change to delivered carbon and the reciprocal change to optical strength are confounded under these common water loads and concentration-independent kinetics. All transport settings and this optical scale are frozen for rows 2–6. [Optical model and calibration sources](../../optics/paint-optics.md)

## Whole-drawing scores

All widths are in original figure pixels. Equivalent width is the total count of dark pixels at 15% relative darkness divided by the original stroke-length estimate. The gap percentage counts pixels in the inner region of the traced path that are more than 2.5 native pixels from any dark pixel. A junction is within 3 native pixels of two distinct stroke labels. This includes neighbouring endpoints. Mean junction darkness and full-image root mean squared error both use paper-relative units. The estimator and thresholds are shared with the earlier hard-edge, Gaussian and fading models. [Numerical observations and comparator rows](../../../research/studies/marks/drawings.csv)

| Figure row | Width, measured / simulated | Gaps (%), measured / simulated | Junction darkness, measured / simulated | Whole-image RMSE |
|---|---:|---:|---:|---:|
| 1, optical fit | 6.93 / 10.84 | 0.08 / 0.00 | 0.170 / 0.230 | 0.0733 |
| 2 | 5.29 / 9.40 | 0.00 / 0.00 | 0.368 / 0.224 | 0.1056 |
| 3 | 5.68 / 9.53 | 0.00 / 0.00 | 0.347 / 0.235 | 0.1088 |
| 4 | 4.99 / 8.67 | 0.58 / 0.00 | 0.256 / 0.209 | 0.0612 |
| 5 | 6.27 / 8.79 | 2.08 / 0.00 | 0.327 / 0.229 | 0.1088 |
| 6 | 5.25 / 10.64 | 12.71 / 0.00 | 0.276 / 0.235 | 0.1043 |

| Five reserved drawings, mean prediction minus observation | Width (px) | Gaps (percentage points) | Junction darkness | Mean image RMSE |
|---|---:|---:|---:|---:|
| Layered painting | +3.91 | −3.07 | −0.088 | 0.0977 |
| Earlier hard footprint and constant tone | +1.53 | −3.07 | −0.047 | 0.0904 |
| Earlier Gaussian spread and attenuation | +1.35 | −3.07 | −0.050 | 0.0797 |
| Earlier Gaussian with fitted fading per successive stroke | −0.94 | +25.12 | −0.122 | 0.1058 |

The old hard model fitted width and tone, the Gaussian fitted smoothing and attenuation, and the fading comparator used stroke index as a delivery covariate. Zero predicted gaps on coarse uniform masks reflect a substantive input assumption. On this set even a simple decay with stroke number produces too many gaps overall. Measured blotting and brush reload times would help distinguish a changing brush source from excessive spreading through paper. A stronger width check would use known scale and out-of-sample measured delivery. [Independent brush endpoint checks](../../../research/studies/marks/README.md) · [Actual successive junctions and paper variant](../../../research/studies/sequence/README.md)

## Numerical and observation sensitivity

The default 1 mm mesh represents a 4 × 4 block of published pixels per cell. Within each block the dose is proportional to the count of native stroke pixels divided by 16. The total supplied water and carbon therefore equal each dose per unit area times the original traced area. Only the resulting grayscale field is bilinearly sampled back at the native pixel centres for scoring. With 2 s steps the full-dry model times range from 722 to 808 s after first contact. The publication supplies no corresponding drying times.

Halving the step at the same mesh changes the reserved mean width error from +3.91 to +3.88 px, image RMSE from 0.0977 to 0.0975 and junction error from −0.0883 to −0.0878. With the 1 s step fixed, halving cell spacing to 0.5 mm gives +3.96 px, 0.0969 and −0.0845. Gap error remains −3.07 percentage points at all three settings. Every one of the 18 combinations reaches zero water, with water discrepancies below 1.6 × 10⁻¹¹ µg and carbon discrepancies below 3.7 × 10⁻¹³ µg. Repeated calibrations at finer grids would conceal transfer error, so these runs keep the same optical fit.

Threshold choice has a larger effect. At 10%, 15% and 20% relative darkness the signed mean width errors are +5.82, +3.91 and +1.22 px. The corresponding gap errors are −1.34, −3.07 and −5.19 percentage points. These sensitivities use the same physical solution. They motivate independent comparisons of camera response, delivered pigment and liquid spread.

## Reproduce

The published PDF stays external to the repository. The extractor checks SHA-256 `93a390643085f2fad0b442687415214d088bd3129f4bdfbc1551d1a23f43df61`. Poppler's `pdfimages` writes source panels to a temporary directory for the duration of the run. From the root, use Python 3.11+, NumPy, SciPy and Pillow. The JSON includes each drawing at all three observation thresholds, each numerical refinement, mass ledgers, the optical fit and baseline scores. The implementation and analysis are original MPL 2.0 code. Figure rights remain with the original authors. [Paper download](https://esslab.jp/publications/MadonoPG2023.pdf)

```sh
curl -fL https://esslab.jp/publications/MadonoPG2023.pdf -o /tmp/madono-pg2023.pdf
OPENBLAS_NUM_THREADS=1 python3 -m reference.cases.painting.paint_drawings /tmp/madono-pg2023.pdf \
    --refine --jobs 4 > /tmp/madono-v1-drawings.json
```
