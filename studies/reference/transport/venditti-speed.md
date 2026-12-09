# Dye separation when print speed changes

Venditti et al. printed 0.025 wt% fluorescein sodium salt (FSS) on 104 µm Mondi DNS HSI NF paper containing calcium chloride. Figure 3f varies the solution delivery rate at a paper speed of 0.2 mm/s. Figure 4f holds delivery at 27 µg/s and varies the speed. Both report the full transverse widths of the wetted region and the dye line. Their experimental retardation measure uses the maximum width reached by each front, after subtracting the initial deposition width. The two maxima may occur at different times. [Published study, methods, Eq. 2 and Figs. 3–4](https://doi.org/10.1021/acs.langmuir.1c01624) · [Institutional PDF](https://pure.tue.nl/ws/portalfiles/portal/190181256/acs.langmuir.1c01624.pdf)

For a line printed at speed $v$ and rate $q$, the deposited solution mass per unit line length is $L=q/v$ in µg/mm. The original three-point Fig. 3f calibration uses loads of 33.75, 135 and 540 µg/mm. At the Fig. 3 reference speed the equivalent rate for a new load is $q_* = 0.2L$. The predicted wet width is $W=0.1616q_*^{0.8261}$ mm. An equal-width baseline predicts a dye width $C=W$. The competing model gives $C=W_0+f(W-W_0)$, with initial width $W_0=0.2$ mm and fitted advance ratio $f=0.1376$. Every coefficient is fixed before scoring Fig. 4. [Original rate-sweep comparison](README.md#4-retardation-of-a-dissolved-colourant)

| Fig. 4 speed (mm/s) | Load (µg/mm) | Observed wet / dye (mm) | Predicted wet / dye (mm) | Use in transfer test |
| ---: | ---: | ---: | ---: | --- |
| 0.1 | 270 | 4.493 / 0.860 | 4.361 / 0.773 | Exact load match, different rate and speed |
| 0.2 | 135 | 2.558 / 0.602 | 2.460 / 0.511 | Same operating point as Fig. 3 training. Excluded |
| 0.5 | 54 | 1.268 / 0.365 | 1.154 / 0.331 | New load inside training range |
| 1 | 27 | 0.731 / 0.236 | 0.651 / 0.262 | Extrapolation |
| 2 | 13.5 | 0.408 / 0.258 | 0.367 / 0.223 | Extrapolation below estimated through-thickness penetration limit |

At **270 µg/mm** the same nominal line dose was delivered at 54 µg/s and 0.2 mm/s in Fig. 3 and at 27 µg/s and 0.1 mm/s in Fig. 4. The wet and dye widths increase by **0.395 and 0.138 mm**, respectively, in the second sweep. The Fig. 3 partner was itself held out of calibration. The common operating point at 135 µg/mm agrees within 0.003 mm across the two figures and contributes no independent condition. The paper does not identify independent replicates for that shared point.

For the two new operating points inside the calibration range, wet-width RMSE is **0.123 mm**. Dye-width RMSE is **2.538 mm** for equal widths and **0.066 mm** with the fitted advance ratio. Using the *observed* wet width at each test point gives dye-width RMSEs of **2.647 and 0.051 mm**, respectively. Thus agreement on dye width persists after removing the wet-width prediction error. These two observations come from one study with the same paper, dye and instrument. The report also gives the extrapolations separately.

The front-width ratio constrains the spatial separation visible to the camera. A long, dilute dye tail, adsorption and calcium-induced precipitation can affect that separation. The source's simulation measures wet extent above 3.5% of the initial excess moisture and dye extent above 30% of the current peak total dye mass per paper area. Its simulations and photographs do not supply a common concentration detection limit, separate free and bound dye masses, or measured adsorption rates. Width predictions should therefore be compared using reported front definitions. [Study, Eqs. 18–21 and dye precipitation discussion](https://doi.org/10.1021/acs.langmuir.1c01624)

The finite dose also constrains the water input. From the reported maximum holding capacity (94 µg/mm²) and approximate deposition width (0.2 mm), the initial footprint can store about **18.8 µg/mm** inside the paper. The 270 µg/mm case deposits over fourteen times this amount. A simulation initialized over that footprint needs to account for the excess liquid during deposition and spreading. At the lowest load here the authors' assumption of complete penetration through the thickness is uncertain. The initial width was estimated in a separate 5 mm/s run. [Study, Figs. 3–4 and Eq. 17](https://doi.org/10.1021/acs.langmuir.1c01624)

## Reproduction

Run `python3 studies/reference/transport/venditti_speed.py` from the repository root. It reads both local CSV files, calibrates on the original Fig. 3 points and reports all Fig. 4 width residuals.

[venditti-speed.csv](venditti-speed.csv) stores the five speeds captioned in Fig. 4, with page coordinates in PDF points from the top left. The [extractor](extract_venditti_speed.py) reads the vector centres of the open black and filled green diamonds, using the vertical log-axis ticks at 0.1 and 10 mm. An additional cluster near 5 mm/s lies outside that captioned series and includes overprinted green symbols. The CSV rounds coordinates and widths to three decimals. This precision describes extraction from the artwork. The observed experimental variation and error in locating a photographic front remain separate. The original Fig. 3 calibration uses the earlier clicked coordinates with a reading tolerance of about 4%.

The following commands reproduce the CSV from the institutional PDF using MuPDF 1.23.10. Its SHA-256 is `b8c6a1bd44ebd91f29f640335b95467d43d18c7d70b6af5c1b2b9e8163d93c13`.

```sh
python3 studies/reference/transport/extract_venditti_speed.py venditti.pdf > /tmp/venditti-speed.csv
diff studies/reference/transport/venditti-speed.csv /tmp/venditti-speed.csv
```
