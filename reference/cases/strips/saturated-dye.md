# Red dye on presaturated nitrocellulose

A constant carrier speed of **0.006632 mm/s** fitted to the first three measured midpoints predicts the last three with **0.60 mm RMSE**. Diffusion alone gives **20.09 mm**. The drift model still underestimates the width of both readable late profiles by more than 2 mm. This case tests transport along an already wet strip and supplies an analytical accuracy check for the dye solver.

Rath and Toley saturated an 8 × 110 mm NC FF120HP strip with water for 30 minutes in a chamber at ≥80% relative humidity, then introduced diluted red food dye at the source. Figure S1A reports normalized green-channel image measurements. The authors fitted diffusivity and drift to these profiles and reported red diffusivity **(1.667 ± 0.76) × 10⁻⁴ mm²/s**, N=3. They suggested baseline evaporation as a possible source of the observed drift. We use their mean diffusivity and fit a single constant pore-water speed from the 10, 20 and 30 minute midpoint positions. The later times are held out from our speed fit, but the published diffusivity already draws on this experiment. The optical crossings have estimated reading tolerances of 0.26–0.33 mm each. The figure supplies no replicate dispersion for the crossings. [Rath and Toley, supporting information S1](https://doi.org/10.26434/chemrxiv.12696545.v1) · [Marker extraction](../../../research/studies/paired-dye/nc-red-crossings.md) · [Measurements](../../../research/studies/paired-dye/nc-red-crossings.csv)

We solve the constant-coefficient advection–diffusion equation on a half-line with an initially clear strip and a maintained unit inlet concentration. The Ogata–Banks solution gives each crossing without discretization. The width spans the 80% to 20% descending-edge crossings. Blank entries indicate incomplete marker readings. [Analytical solution](https://doi.org/10.3133/pp411A) · [Replay](saturated_dye.py)

| Time (min) | Observed x50 (mm) | Diffusion x50 (mm) | Drift x50 (mm) | Observed width (mm) | Diffusion width (mm) | Drift width (mm) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 4.35 | 0.30 | 4.00 | | 0.46 | 0.75 |
| 20 | 7.95 | 0.43 | 7.98 | | 0.65 | 1.06 |
| 30 | 11.87 | 0.52 | 11.96 | 3.34 | 0.80 | 1.30 |
| 40 | 16.26 | 0.60 | 15.94 | 4.38 | 0.92 | 1.50 |
| 50 | 20.70 | 0.67 | 19.92 | 3.73 | 1.03 | 1.68 |
| 60 | 24.50 | 0.74 | 23.90 | | 1.13 | 1.84 |

At the upper end of the authors’ reported diffusivity spread, refitting the early speed gives widths of 1.81 and 2.03 mm at 40 and 50 minutes. This leaves a measurable discrepancy even allowing for raster reading tolerances. The crossings alone cannot identify its cause. The fitted speed describes this chamber experiment. Its magnitude supplies no evaporation-rate or dry-paper capillary-flow measurement.

## Apparent dispersion from the early flanks

A second calibration uses the three readable early 20% crossings and the 30-minute 80% crossing. For each candidate dispersion coefficient, fit speed to the same three early midpoints, then minimize mean squared error in the four signed flank-to-midpoint distances. The two offsets at 30 minutes share the same measured midpoint. This gives **0.001124 mm²/s**, 6.74 times the published mean diffusivity, and a speed of **0.006529 mm/s**. This apparent coefficient describes broadening of these optical profiles and has no independent molecular interpretation.

| Later time (min) | Observed x50 (mm) | Fitted dispersion x50 (mm) | Observed width (mm) | Fitted dispersion width (mm) |
| ---: | ---: | ---: | ---: | ---: |
| 40 | 16.26 | 15.84 | 4.38 | 3.88 |
| 50 | 20.70 | 19.76 | 3.73 | 4.34 |
| 60 | 24.50 | 23.68 | | 4.76 |

Held-out width RMSE falls from 2.50 to **0.56 mm** with this additional parameter. Midpoint RMSE rises from 0.60 to **0.76 mm**. The observed transition narrows between 40 and 50 minutes while the model predicts widening. Only two held-out widths can be read from the figure. Their 0.65 mm difference is comparable to the combined reading uncertainty of the four crossings.

![Measured and predicted dye midpoint and transition width at six times on presaturated nitrocellulose](saturated-dye.png)

## Numerical check

The saturated-flow fixture imposes equal water transfers at every face. The dye solver uses its regular implicit upwind and diffusive update, with an advective outlet and zero diffusive outlet flux. Unit pore cross section sets the inventory scale for this normalized comparison. The numerical strip covers the 40 mm camera window. Its terminal concentration stays below 3 × 10⁻²⁴ at 60 minutes on all four grids. [Water boundaries](../../transport/water.py) · [Dye transport](../../transport/solute.py)

| Cell length (mm) | Step (s) | Maximum x50 error vs analytical (mm) | Maximum width error vs analytical (mm) |
| ---: | ---: | ---: | ---: |
| 0.040 | 1 | 0.0051 | 0.715 |
| 0.020 | 0.5 | 0.0046 | 0.386 |
| 0.010 | 0.25 | 0.0031 | 0.202 |
| 0.005 | 0.125 | 0.0018 | 0.104 |

The coarsest run locates the midpoint within 0.006 mm while visibly broadening the transition. On the finest grid the numerical width error drops below the reading tolerance for a single crossing. Water budget residuals are zero, and absolute dye budget residuals relative to inlet supply are below 2.4 × 10⁻¹². Reproduce the scores and convergence table with `python3 -m reference.cases.strips.saturated_dye --refine --plot reference/cases/strips/saturated-dye.png`. The default command skips the four numerical solves. [Regression tests](../../tests/test_saturated_dye.py)
