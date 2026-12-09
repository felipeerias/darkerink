# A 60 µL source on a nitrocellulose strip

Rath and Toley connected a well holding 60 µL to a straight, initially dry FF120HP nitrocellulose strip in a humidity chamber. They report that the well drained over 390 s. A webcam supplied four illustrated frames and a front trajectory. The paper describes this one source volume for the straight-strip test. The other volumes in the study concern networks with multiple inlets. The authors give 100 µm membrane thickness for the inlet-area calculation. They report 8 mm widths for separate strip experiments. The finite-well method leaves the width, strip capacity, webcam threshold, volume left in the well and replicate scatter unspecified. [Preprint v1, methods and Fig. 2](https://doi.org/10.26434/chemrxiv.12696545.v1) · [Published article](https://doi.org/10.1021/acssensors.0c01840)

[front.csv](front.csv) contains 18 red experimental markers from Fig. 2C. Panel A shows the actual images at 135, 390, 435 and 530 s. Panel B shows the authors' simulated saturation fields and the black symbols in C show COMSOL predictions. Only the red marker centres enter this data file. The four final marker centres have the same ordinate to the precision of the raster. The plotted measurements come from a single trajectory. They provide no spatial moisture profiles, time-resolved well weights or distribution of depletion times.

## Extraction

The v1 file including its cover and supplement has SHA-256 `9d6cd1e5a662ca5dedf2a189c5191762fd9a665c6cbcc04981bdb52bd1f7ae6e`. PDF page 14 contains a 1217 × 342 raster, object 168. These commands reproduce the recorded values with Poppler, Pillow and NumPy. [Archived PDF](https://s3-eu-west-1.amazonaws.com/itempdf74155353254prod/12696545/Modelling-Guided_Design_of_Paper_Microfluidic_Networks___A_Case_Study_of_Sequential_Fluid_Delivery_v1.pdf) · [Extractor](extract.py)

```sh
pdfimages -f 14 -l 14 -png rath-v1.pdf /tmp/rath-figure2
python3 studies/reference/finite-reservoir/extract.py /tmp/rath-figure2-000.png > /tmp/rath-front.csv
diff studies/reference/finite-reservoir/front.csv /tmp/rath-front.csv
```

Coordinates use the upper left as origin. At each manually located marker centre column, the extractor takes the middle ordinate of its red pixels. The 0 and 600 s ticks lie at x = 888.5 and 1169.5 px. Times in seconds are rounded to the nearest integer. Vertical spacings vary slightly in the source raster. The extractor interpolates locally between y = 289.5, 223.5, 160.5 and 102 px for 0, 2, 4 and 6 cm, extending the uppermost interval for the four plateau symbols and the points just below the plateau. Reading uncertainty of roughly ±1–2 px corresponds to ±2–4 s horizontally and ±0.3–0.7 mm vertically. Actual camera and experiment uncertainty may be larger. No points were inferred from the connecting lines. [Fig. 2C](https://doi.org/10.26434/chemrxiv.12696545.v1)

Linear interpolation between the measured 60.68 mm at 383 s and 62.91 mm at 413 s puts the front at approximately 61.2 mm when the authors report depletion. It reaches a plotted 63.93 mm by 443 s. This small continuing advance and the plateau at later times are both relevant to a model that seals a depleted source while allowing water inside the strip to redistribute.

## How wide does the strip look in the photographs?

Panel A contains both transverse strip edges, but neither a dimensioned scale bar nor a supplied strip width. We estimated a *conditional* image scale from the photographed displacement of the coloured edge between 135 and 530 s. Fig. 2C gives about 33.20 and 63.93 mm at those times by interpolation, or a displacement of 30.73 mm. Using displacements cancels the unknown position of the inlet in the crop. Inferring millimetres across the strip from millimetres along it assumes the same scale along both axes. This cross-check reuses the Fig. 2C observations. It supplies no independent front validation or calibration target. [Fig. 2A and C](https://doi.org/10.26434/chemrxiv.12696545.v1)

The dark boundary stripes have a median separation of 19.5 px between their inner edges, 22.75 px between their centres, and 26.0 px between their outer limits. Differences in the panel cropping matter. Correlation of the ruled background against the first frame gives horizontal shifts of 0, 1, 3 and 1 px. The exposed graduations have no labelled physical interval. In the first crop their interior spacing varies from about 24 to 29 px, and the strip appears slightly wider toward the right. Camera perspective or rescaling within the montage can affect both estimates. The PDF embeds the composite raster at equal horizontal and vertical pixel densities. This does not calibrate the original camera or the aspect ratio of the individual panels.

To locate the diffuse edge, measure the yellow colour signal $(R-B)/R$ along the central nine rows and normalize it with the upstream coloured and downstream pale regions in each frame. Locate the downstream crossing at several fractions of the normalized signal. Register the frames using the background shift before computing horizontal travel. Each row uses the 135 and 530 s endpoints to set the scale. The last two columns compare intermediate photographic positions to the same experiment's Fig. 2C curve as a check on the chosen colour contour.

| Colour fraction | Registered 135–530 s travel (px) | Width under equal scales, inner / centre / outer (mm) | Position error at 390 s (mm) | At 435 s (mm) |
| ---: | ---: | --- | ---: | ---: |
| 0.10 | 74.04 | 8.09 / 9.44 / 10.79 | +1.10 | −0.43 |
| 0.25 | 70.95 | 8.44 / 9.85 / 11.26 | +1.48 | +0.09 |
| 0.50 | 66.87 | 8.96 / 10.45 / 11.95 | +3.01 | −0.09 |
| 0.60 | 40.22 | 14.90 / 17.38 / 19.86 | +12.10 | +5.82 |
| 0.75 | 40.03 | 14.97 / 17.46 / 19.96 | +5.25 | +2.04 |

The 10–25% cuts track the faint leading edge and place both intervening fronts within 1.5 mm of the graph. The high cutoffs follow the darker interior of the strip. They can give apparent widths around 15 mm but put the intermediate coloured edge well ahead of the reported front. The image is consistent with an approximately 8 mm strip near the inner-edge estimate. At low colour cutoffs, a 14.88 mm strip would need at least a 32% difference between longitudinal and transverse conversion factors even using the outside limits. These spans describe sensitivity to how the image is read. The source provides no calibrated cross-axis scale or uncertainty distribution for width. [Reproducible image calculation](photo_width.py)

```sh
python3 studies/reference/finite-reservoir/photo_width.py /tmp/rath-figure2-000.png
```
