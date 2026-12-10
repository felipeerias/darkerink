# Japanese ink-strip study

Uchiyama and Yamauchi dipped 50 × 20 mm paper strips 5 mm into ink, removed them and scanned the dried marks. Our first case uses the Japanese paper (楮白本草紙) and both concentrations of 墨の精 ink. Table 2 gives means and standard deviations for five strips per condition, measured on the wire side after a 60-second immersion. The study records how far the dark stain reached, how irregular its leading edge was and how much farther a pale stain extended. [Paper, §§2–3](https://doi.org/10.2115/fiber.66.199) · [Study inputs and measurements](observations.toml)

## Replay

The later CPU reference simulates immersion, wet transport, particle capture and complete drying before applying this same scanner. It reports the stock fit, all diluted measurements, and timed and optical controls. [Full strip comparison](../../../reference/cases/strips/japanese-ink.md)

From this directory, use Python 3.11 or newer with NumPy, Pillow and SciPy. A fresh environment can be prepared with `python3 -m venv .venv` and `.venv/bin/python -m pip install -r requirements.txt`. Use that environment’s Python for the commands below. The first run used Python 3.12.3, NumPy 1.26.4, Pillow 10.2.0 and SciPy 1.11.4.

```sh
python3 -m unittest discover -v
python3 baseline.py --save-scan /tmp/darkerink-strip.png
python3 measure.py /tmp/darkerink-strip.png --baseline-y 1428 --condition diluted
```

`baseline.py` emits a JSON comparison, including the fitted quantity and the signed error in each observable. The optional PNG is the image passed to the measurement routine for both preparations in this baseline. A new simulator can supply its own scan to the last command. `baseline_y` is the zero-based index of the first immersed row, with the dry end at the top. A scan trimmed exactly at the immersion line uses its height for this index.

## Measuring the dry mark

Use a registered, single-frame, 8-bit grayscale or RGB PNG or TIFF. The centre 580 columns should cover the study’s analysis width. The study methods specify 800 dpi and give a pitch of 0.0315 mm per pixel. We use that reported pitch throughout. The nominal conversion of 800 dpi gives 0.03175 mm per pixel, a difference of about 0.8%. The tool expects the image already at the study scale. [Companion methods, §§2.2–2.3](https://doi.org/10.2115/fiber.66.82)

1. Convert RGB to 8-bit luminance with the published weights. Keep pixels at or below the study thresholds. The dark threshold A is 115 for stock ink and 117 for diluted ink. The pale threshold B is 232 in both cases.
2. At each threshold, follow ink from the immersion line, allowing diagonally touching pixels. Measure from the line to the upper edge of the furthest connected pixel. A stain reaching the top of the image yields a lower bound. Subtract the rise at A from the rise at B to measure the additional pale extent.
3. On the A mask, count occupied boxes on the ink edge accessible from the dry side. This includes the sides of fingers and excludes enclosed holes. Compute the dimension in a 512 × 512 window, testing the six scale ranges and tie order given in the companion paper. The JSON includes the window position, box counts, selected range and correlation.

Window placement and grid alignment affect roughness. Our convention centres the window horizontally, centres it on the vertical extent of the contour where the scan permits, and anchors the box grid at its top left. The output flags an unmeasurable dimension when the front cannot fit. The original scan-to-pixel rounding is also unspecified. We round RGB luminance to the nearest level, with half levels rounded up.

The synthetic straight strip has 128 dark rows and 16 more faint rows above the dark edge. Its expected dark rise is 4.032 mm, the additional pale extent is 0.504 mm and the dimension is 1. A second test uses a comb with analytically countable box occupancies to check the treatment of rough edges. Other tests exercise both thresholds, image-file input, connectivity, holes and censored observations. [Measurement tests](test_measure.py)

## First model comparison

The baseline represents a homogeneous paper as a level capillary front with rise `h(t) = sqrt(K t)`, where `h` is in mm and `t` in seconds. This is the capillary–viscous limit. It neglects gravity, evaporation during uptake and variation across the sheet. We assume the front stops moving on withdrawal and deposits uniformly opaque ink behind it, with bare white paper ahead. This last assumption converts a water-front solution into a dry-stain prediction and can be tested separately. [Washburn’s derivation](https://doi.org/10.1103/PhysRev.17.273) · [Paper-strip wicking experiments](https://doi.org/10.1021/acsomega.0c02407) · [Replay implementation](baseline.py)

Only the stock dark rise sets `K = (6.7 mm)² / 60 s = 0.7482 mm²/s`. The diluted condition uses the same coefficient. Both dilutions were known when designing this comparison. The diluted endpoints and both edge metrics are retrospective checks excluded from the fit. The table gives specimen standard deviations. Acceptance tolerances remain open.

| Dry-strip measurement | Stock observed | Stock simulated | Diluted observed | Diluted simulated |
|---|---:|---:|---:|---:|
| Maximum dark rise (mm) | 6.7 ± 1.3 | 6.7095 | 20.2 ± 1.7 | 6.7095 |
| Additional pale extent (mm) | 0.2 ± 0.1 | 0 | 1.8 ± 0.5 | 0 |
| Dark-edge box dimension | 1.1129 ± 0.0534 | 1 | 1.5060 ± 0.0541 | 1 |

Rasterising the continuous 6.7 mm front accounts for the 0.0095 mm stock difference. The diluted prediction falls 13.49 mm short. Fitting a second coefficient to that rise would require about a ninefold increase in `K` and would still give a straight edge with zero pale extent. The baseline also predicts continuous rises of 1.93, 4.74 and 6.70 mm for 5, 30 and 60 seconds. The authors report no detectable difference with immersion duration and publish numerical endpoints only for 60 seconds. These data constrain the final stain geometry while leaving the uptake and post-withdrawal histories unresolved. [Paper, §3.1 and Table 2](https://doi.org/10.2115/fiber.66.199)

## Checking the published figure

With Poppler’s `pdfimages` installed, this optional command reads a local copy of the publisher PDF. It verifies the file against the checksum in the study record and extracts the figure temporarily. [Publisher PDF](https://www.jstage.jst.go.jp/article/fiber/66/8/66_8_199/_pdf/-char/ja)

```sh
python3 figure2.py /path/to/publisher-paper.pdf
```

Figure 2 panels D and I show individual strips selected from the groups in Table 2. Estimating scale from the 20 mm strip width and sweeping three print-contrast levels gives rises of 6.59–6.68 mm for stock and 21.50–23.70 mm for diluted ink. Table 3 reports 6.4 and 21.2 mm for these specimens at the original scanner threshold A. The spread of the printed-image estimates shows how much the chosen threshold matters on the pale diluted edge. The compressed print and unknown tonal conversion limit this check to approximate distances. The published aggregate measurements remain the quantitative comparison for the simulation. [Paper, Figure 2 and Table 3](https://doi.org/10.2115/fiber.66.199)
