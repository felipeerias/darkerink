# Drops, brush marks and complete drawings

Run `python3 studies/reference/marks/replay.py` from the repository root with NumPy installed. It prints fit and reserved-condition comparisons from the included numerical observations. Signed errors are prediction minus observation. All splits are retrospective within published figures. None of these fits has yet been checked on a second laboratory's matching material.

## 6. Finite ink drops on Xuan paper

Wu, Wu and Chu dropped 50 µL of ink from 1 mm. The final areas on Qianlong, Bamboo and Jingpi were 24.5, 22.7 and 19.6 cm². Their separate wetting test measured a 4 µL **water** drop 0.02 s after impact at 200 locations per paper. The mean apparent contact angles were 36.8°, 50.1° and 60.6°. The paper associates Qianlong's smooth boundary with fibre-network structure. [Paper, §§2.2 and 3.1–3.2, Figs. 1–2](https://pl.nju.edu.cn/DFS/plweb/pdf/16.2.pdf)

Calibrate all three area estimates on Qianlong. The uniform-capacity baseline gives the same area for a fixed dose. The immediate-wicking approximation gives area proportional to cos θ, an endpoint approximation assuming equal effective wick time and mobility. The third candidate adds the initial footprint of a spherical cap of volume 0.050 cm³ at the measured contact angle, and fits the remaining area to cos θ. This tests the size of the *initial* free-surface footprint. Actual spreading, penetration, evaporation and drying were unobserved over time. All three predictions assume a circular boundary.

| Paper | Uniform area error, cm² | Wicking error, cm² | Cap + wicking error, cm² | Measured radial irregularity |
| --- | ---: | ---: | ---: | ---: |
| Qianlong, fitted | 0.00 | 0.00 | 0.00 | 1.91% |
| Bamboo, reserved | +1.80 | −3.07 | −3.09 | 2.30% |
| Jingpi, reserved | +4.90 | −4.58 | −4.55 | 2.49% |

Irregularity is an independent image measurement on the whole-drop insets in Fig. 1d–f. At gray level 155, take the outer radii along 360 angles and remove harmonics 0–2 to account for size, centre error and overall elongation. Report the RMS residual divided by mean radius. Each smooth candidate predicts zero irregularity. Four threshold choices spanning 140–185 preserve the ordering. Their ranges are 1.82–2.00%, 2.16–2.42% and 2.49–2.63%. Optical blur, inset widths of roughly 130 pixels and one pictured stain per paper limit this result to the published image scale. The larger, smoother Qianlong stain is a useful joint target. A separate roughness candidate takes irregularity inversely proportional to bulk density, using the authors' 463, 356 and 429 kg/m³ as a proxy for sheet connectivity (§3.5). Fitting Qianlong gives errors of +0.19 percentage points on Bamboo and −0.43 on Jingpi. It reverses their observed relative order. Bulk density alone misses structure visible at this scale. The endpoints cannot resolve the relative contributions of a transient pool and internal transport. [Computed edge measurements](edge.csv) · [Source crops and measurement code](measure.py)

## 7. Brush height and footprint

Positive depth presses the brush farther into the paper. Wang et al. plotted width, drag (longitudinal extent) and offset (displacement from the handle to the footprint root). Figure 4 omits the drag and offset ordinate labels. Sen Wang's thesis independently displays the same offset markers and labels the maximum 0.60 cm. The conference plot's drag tick interval remains unknown. Jiaqi Chen's earlier report contains a separate, physically scaled drag trajectory. Those two drag datasets are scored independently. [Conference paper, §§IV-A to IV-B3](https://arxiv.org/pdf/1911.08002v2) · [Wang thesis, Figs. 4.1–4.2](https://repository.gatech.edu/server/api/core/bitstreams/bab3d15b-3a8a-4e53-bc3e-2d729a267678/content) · [Chen report, Fig. 6](https://repository.gatech.edu/server/api/core/bitstreams/e359b083-c055-41f4-a9fd-9cd4bd9330eb/content)

The transcription records blue point centres on the conference PDF page 4 embedded raster (1417 × 425, object 130), in top-left pixel coordinates. At 0 and 1.5 cm the three x-axes span pixels 192–485, 579–873 and 967–1261. The zero ordinates are 358, 363 and 353. Width uses 166.5 px/cm, drag 54 px per unlabelled tick and offset 478.3 px/cm. Marker-centre reading uncertainty of roughly 2 px gives about 0.012 cm width and 0.004 cm offset. Points obscured by the curve or by coincident measurements limit recoverable counts. We kept one position per resolvable marker cluster, averaged within depth and weighted depths equally. The authors already excluded two outliers. Chen's blue trajectory is sampled at 0.1 cm depth intervals in Fig. 6 (page 12, object 44, 640 × 480). The 0–1.6 cm depths span x = 102–553. A 1 cm change in drag spans 140 pixels, with zero at y = 410. Adjacent samples can lie on the same plotted line segment. [Transcribed pixel coordinates](brush-points.csv)

The centred footprint has zero displacement and a size proportional to depth. For drag we give the proportional baseline its own slope to avoid assigning the conference ordinate an invented scale. The flexible footprint has independent affine width and drag and quadratic offset, each clipped to zero if needed. Reserve whole depths 0.3, 0.6, 0.9 and 1.2 cm. For the supplementary Chen curve reserve 0.4, 0.8 and 1.2 cm. Fit all remaining depths by least squares.

| Held-out observable | Proportional or centred RMSE | Flexible RMSE | Flexible mean signed error |
| --- | ---: | ---: | ---: |
| Width | 0.072 cm | 0.071 cm | −0.019 cm |
| Offset | 0.371 cm | 0.113 cm | −0.076 cm |
| Drag on conference plot | 0.401 ticks | 0.352 ticks | −0.145 ticks |
| Drag on Chen curve | 0.171 cm | 0.165 cm | +0.094 cm |

A centred brush misses a systematic displacement even when it predicts width reasonably. Width affords little evidence to choose among these two laws. Offset still varies appreciably at the same depth. Lifting, pressing, lag when changing direction, split hairs and delivered ink mass need different observations.

## 8. Rewetting a previously written mark

Liu and Liu wrote on semi-processed PiMade Xuan paper. The commercial Guhuan ink (CM) already showed a dark extension around the top of the stroke in Fig. 6C. The gelatin–chitosan ink (CG) showed a water halo with retained dark pigment. After adding water at the top in panel D, the CM pigment spread and CG again showed a water mark. A permanently fixed deposit predicts zero positive pigment extensions out of two, missing CM. Using the **before-drop** classification to allow pigment release in CM predicts both post-drop categories. The two classifications come from the same samples. The result supports a formulation-dependent distinction between water motion and visible pigment release. The figure supplies no measured liquid dose, waiting interval, released mass or release time series. Its magnifications and annotations preclude a calibrated area or speed comparison. [Liu and Liu, methods and Fig. 6](https://www.nature.com/articles/s40494-022-00739-w)

## 12. Held-out drawings and a brush-size comparison

Madono and Simo-Serra's public Fig. 5 contains aligned traced stroke-order diagrams and physical reference paintings for six complete drawings. Each input and target panel is 292 × 292. The diagram is a tracing of the target geometry. It provides stroke order and approximate paths. Brush pressure, dip times, absorbed water and time-resolved crossing images are unavailable in these panels. The scoring uses the physical reference column only. Figure 6 shows renderer outputs. [Paper, Figs. 5–6 and §5.1](https://esslab.jp/publications/MadonoPG2023.pdf)

Three candidates use the published path pixels. A hard-edge footprint fits radius and darkness. A second uses uniform deposition on the path, spreads it using a normalized Gaussian, then converts optical depth to darkness through exponential attenuation. A third decreases delivery exponentially with stroke number without replenishment. Colour-bar order supplies the stroke index. Only geometry and order are inherited from the diagram, including its loss of underlying line segments at occlusions. The spread conserves the sum of deposited units to numerical precision. Physical dose, time and distance scales are unknown. The soft candidate's spread is a lumped isotropic surrogate, with units of figure pixels.

Calibration used row 1 alone. The hard baseline fitted a radius of 2.25 additional pixels and darkness of 0.274. The uniform soft model fitted σ = 3.5 pixels and optical depth 0.594. Keeping that spread, a separate fit gave the no-refill candidate an initial optical depth of 1.452 and decay of 0.273 per stroke. Row 2 onwards remained reserved for scoring.

| Mean over five held-out drawings | Hard edge | Conserved spread | With no-refill decay |
| --- | ---: | ---: | ---: |
| Relative image darkness RMSE | 0.0904 | 0.0797 | 0.1057 |
| Equivalent dark width error, px | +1.53 | +1.35 | −0.94 |
| Gap fraction error, percentage points | −3.07 | −3.07 | +25.12 |
| Junction darkness error, relative units | −0.047 | −0.050 | −0.122 |

Threshold relative darkness at 0.15 after estimating the blank paper tone outside the path. Equivalent width is dark area divided by estimated path length. Half the four-direction Crofton perimeter of each coloured band gives a common length estimator. Gaps are the fraction of the input's inner band farther than 2.5 px from a dark pixel. A junction is a location within 3 px of at least two distinct coloured segments. Its darkness mixes crossings and adjacent endpoints. These definitions measure remaining white space and final appearance, including any registration error between the trace and the reference. On the fish drawing the uniform model predicts zero gaps, compared with 12.71% observed, spanning 6.69–16.93% at thresholds 0.10–0.20. Applying a constant decay per stroke with no refills improves that drawing's gap error, but substantially overpredicts gaps in other drawings. [All per-drawing measurements and threshold sensitivity](drawings.csv)

The public movie adds a controlled comparison at 53 seconds. It shows the same cat path drawn on practice paper using three brushes. At 15% darkness the ratio of medium to small visible area is 1.362 and large to small is 2.099. Both rankings persist at 10–20%. A brush-invariant footprint fitted on small predicts a ratio of 1 and misses medium by −0.362. Calibrating the two extremes and treating medium as their arithmetic midpoint misses by +0.188. Supplement Table 1 gives brush hair length classes of 2, 3 and 3.5 cm. Wet footprint diameter and delivered ink mass for these three drawings are unspecified. At approximately 243–259 s the movie animates competing crossing renderings while showing the final physical reference throughout. The physical increment at the crossing cannot be recovered from this shot. [Movie and supplementary paper](https://diglib.eg.org/items/194d937f-f7c2-4980-bea7-0cd771e103ec) · [Measured brush-size areas](brush-sizes.csv)

The public supplement provides seven physical canvas states for a conditional crossing test and a paper comparison. Those comparisons extend the final-image results here. [Supplementary sequence and paper results](../sequence/README.md)

A full-resolution validation across the complete drawing families and their paper and brush variants remains open. The official 1,818-stroke release includes per-stroke canvas images, manual path annotations and segmentation masks. It requires a manually approved account. A future replay can consume the annotation as path input, reserve complete vector-image families and use the masks solely for scoring. [Dataset card and access terms](https://huggingface.co/datasets/madorin0130/pg23-ink-painting-dataset)

## Reproducing the measurements

From this directory, obtain the two linked PDFs and (optionally) the supplemental movie outside the repository. Poppler's `pdfimages`, NumPy, SciPy and Pillow regenerate the figure measurements. The movie measurement additionally uses FFmpeg. The PDF and movie digests are checked by the extractor. The replay itself only needs NumPy and the CSVs. The supplement ZIP contains `pg_supp_video_CRC.mp4` and `PG23_supp.pdf`. [Wu PDF](https://pl.nju.edu.cn/DFS/plweb/pdf/16.2.pdf) · [Madono PDF](https://esslab.jp/publications/MadonoPG2023.pdf) · [Publisher's supplementary archive](https://diglib.eg.org/server/api/core/bitstreams/1be39adc-0811-4fce-89ce-0f4a28f0c6c3/content)

```sh
python3 replay.py
python3 measure.py --wu /path/to/16.2.pdf --madono /path/to/MadonoPG2023.pdf \
    --video /path/to/pg_supp_video_CRC.mp4 --out /tmp/ink-mark-measurements
diff edge.csv /tmp/ink-mark-measurements/edge.csv
diff drawings.csv /tmp/ink-mark-measurements/drawings.csv
diff brush-sizes.csv /tmp/ink-mark-measurements/brush-sizes.csv
```

To audit the brush centres, extract page 4 of the [conference PDF](https://arxiv.org/pdf/1911.08002v2) with `pdfimages -f 4 -l 4 -png` and supply an output prefix. SHA-256 of the checked PDF is `9b64b6e0bb3d4ff5735ebfeeff64238e8992974d2703d324ea6683e52d4c4f13`. The offset cross-check in the Wang thesis is on PDF page 34, the Chen drag plot on PDF page 12. The included files contain original analysis code (MPL 2.0), transcribed numerical observations, and figure-derived summary statistics. Source images and publications retain their respective terms. The Madono and Liu articles carry Creative Commons Attribution terms, the Wu publisher PDF reserves rights, and the Georgia Tech works and arXiv paper retain their authors' publication terms.
