# Water moving along and across a printed line

At 0.05 mm/s a nozzle prints 30 mm of paper in 600 s. On Mondi DNS HSI NF the wet region at the end of that pass varied from **0.60 mm at 30 Hz to 38.94 mm at 1000 Hz**. At the low dose, almost the entire printed path lies beyond the detectable wet region. At the high dose, water reaches past the starting point. These measurements put a stronger constraint on the water law than the maximum width of a finished mark. [Published experiment](https://doi.org/10.1016/j.ijheatmasstransfer.2021.121466) · [Wet ends, thresholds, repeated settings and extraction](../../../research/studies/print-geometry/README.md)

## A paired comparison with the same moving nozzle

The planar CPU reference deposits pure water at 26 µg/s at 1000 Hz and scales that rate with frequency, as expected for constant mass per drop. A 0.2 mm square moves over a sealed sheet. Its transverse width comes from the related dye print, and its shape and longitudinal length are assumptions. The source integrates the overlap of the moving square with each cell throughout the time step. Every run starts with paper equilibrated to the ambient humidity. Water above ambient first fills internal capacity, 94 µg/mm², and any surplus remains on the surface. Neither compartment loses mass when water crosses a cell boundary. [Solver](../../transport/planar_line.py) · [Finite-dose reference](printed-line.md)

The same transport potential $D S^8 + D_s H$ acts across the line in every run. Here $S$ is the fraction of internal capacity filled and $H$ is excess surface liquid in the same units. In one run the longitudinal flux is zero. In its pair the same potential acts in both horizontal directions. This isolates the effect of switching on motion along the print with the nozzle, grid, drying and dose held fixed. Both use $D=D_s=0.00477666$ mm²/s and $k=0.000198361$ s⁻¹ from the earlier transverse width fit. The two additional isotropic cases substitute the isothermal or locally cooled activity-based water loss, with the same mobilities. No coefficient in these four cases was fitted to a longitudinal wet end. [Reproduction code](print_planar.py) · [Drying equations and measurements](print-mechanisms.md)

A downstream distance is measured from the nozzle towards the start of the print. The longitudinal wet end is the outermost centreline crossing at 0.1 kg added water/kg ambient-equilibrated paper. We score the twelve wet ends held out in the companion Gaussian-source study for direct comparison. That study fitted three early measurements at 300 Hz. Two repeated 600 s conditions drawn from different panels have their own scores. For flow at 20 mm, the three reserved speeds are 0.05, 0.2 and 1 mm/s. The centre measurement at 125 s comes from a separate position, 25 mm behind the nozzle at 0.2 mm/s. [Source observations](../../../research/studies/transport/venditti-dynamics.md)

| Water model | 12 reserved ends RMSE (mm) | 3 reserved widths RMSE (mm) | 3 reserved centres RMSE (kg/kg) | Centre at 125 s (kg/kg) |
| --- | ---: | ---: | ---: | ---: |
| Moving source with longitudinal flux disabled | 12.72 | 0.432 | 0.355 | 0.8692 |
| Isotropic transport, existing drying law | 12.76 | 0.431 | 0.354 | 0.8697 |
| Isotropic transport, isothermal activity-based drying | 12.70 | 0.453 | 0.326 | 0.8421 |
| Isotropic transport, locally cooled activity-based drying | 12.72 | 0.429 | 0.346 | 0.8603 |
| Linear Gaussian source, one dispersion coefficient fitted to three early wet ends | 5.63 | 1.593 | 0.161 | — |

The measured centre at 125 s is **0.4412 kg/kg**. Allowing longitudinal flow with the transverse water law changes this prediction by 0.0005 kg/kg on the finer grid. Doubling temporal resolution again changes the isotropic calculation by 0.0008 kg/kg. The small difference between the two geometries at this position is below that refinement change. At the ends the geometry matters appreciably. At 1000 Hz, enabling longitudinal flux moves the simulated 600 s wet end from 30.14 to 31.74 mm. The observed end is another 7.20 mm farther. The Gaussian model has more longitudinal range, but its peak density exceeds the measured sheet capacity in nine of twelve reserved conditions, and its transverse width is too large at all seven speeds. [Gaussian comparison and limitations](../../../research/studies/print-geometry/README.md)

| Droplet frequency, 600 s | Measured wet end in Fig. 3.6b (mm) | Isotropic linear-sink end (mm) | Same water transport, isothermal drying (mm) |
| ---: | ---: | ---: | ---: |
| 30 Hz | 0.60 | 30.13 | 30.03 |
| 100 Hz | 4.31 | 30.36 | 30.21 |
| 300 Hz | 15.81 | 30.76 | 30.58 |
| 500 Hz | 26.95 | 31.09 | 30.88 |
| 1000 Hz | 38.94 | 31.74 | 31.49 |

At 30 Hz the nominal dose is 15.6 µg/mm, below the 18.8 µg/mm through-thickness estimate. At 100 Hz the dose is 52 µg/mm and the model still leaves almost the full 30 mm wet. At 300 Hz, Fig. 3.11a places the wet end at 13.02 mm at 300 s and 13.38 mm at 600 s. Fig. 3.6b gives 15.81 mm at that same final setting. Either reading requires substantial shortening. At 1000 Hz, water extends past the print start even at the higher 0.2 kg/kg detection level. The original authors’ simulations predict 3.89, 14.88, 28.75, 30.75 and 37.50 mm at these five frequencies. Their absolute errors reach 12.94 mm at 300 Hz. Their model uses fitted hydraulic parameters and adjusts the saturated deposition radius to the supplied flux. That source treatment and moisture-dependent hydraulics are candidates for the next controlled comparison. [Published simulation versus experimental markers](../../../research/studies/print-geometry/README.md)

A faster uniform drying rate that shortens low-dose prints must also preserve that high-dose extension. These measurements provide a check on future changes to the dose-dependent transport and deposition laws.

![Simulated internal excess water after 600 seconds at 300 and 1000 Hz. The thin blue contour is 0.1 kg/kg, the dashed line is the print start, and the orange diamond is the measured downstream end.](planar-line.png)

The [deposition follow-up](deposition-contact.md) changes the source with these water coefficients held fixed, then measures the amount of water needed to maintain a prescribed wet contact. It also tests the measured peak moisture near impingement independently of wet length.

## Numerical verification and replay

The finite-volume grid covers $-14$ to $44$ mm along nozzle travel and half the symmetric width from 0 to 8 mm. Each step integrates the swept footprint in two half-doses around transport and drying. With $B=\max(8D,D_s)$, both $V=(D S^8+D_s H)/B$ and $U-V$ are nonnegative increasing functions of total water $U$. Applying conservative one-dimensional implicit diffusion in each direction to $V$, then returning the remainder, is first-order consistent with the nonlinear flux. Numerical spreading depends on the spatial and temporal resolution. The linear exposed-water sink has an exact local time update. The nonlinear sink uses a local implicit update with the same tabulated evaporation curve as the transverse calculation. [Tests including the moving heat kernel, nonlinear transverse limit, evaporation and dose accounting](../../tests/test_planar_line.py)

The table uses 0.10 × 0.05 mm cells and at most 0.25 s per step, reduced for the faster nozzles. Against 0.20 × 0.10 mm cells and twice the time steps, the largest isotropic linear-sink change across the published readings was 0.062 mm in transverse FWHM, 0.035 kg/kg in centre moisture and 0.133 mm in a downstream crossing. At 1000 Hz and 0.05 mm/s another temporal refinement moved the 31.740 mm end to 31.723 mm. Across the four finer-grid runs the mass residual stayed below $3\times10^{-9}$ µg. The closed edges remained dry to the detection accuracy. Finite cells can yield a crossing fractionally outside the square footprint even with longitudinal flux disabled. The two-dimensional results with finer steps still leave errors several millimetres larger than the discretization shifts.

```sh
python3 -m reference.cases.printing.print_planar --jobs 4
python3 -m reference.cases.printing.print_planar --jobs 4 --dx .1 --dy .05 --time-scale .5 --plot reference/cases/printing/planar-line.png
python3 -m reference.cases.printing.print_planar --jobs 4 --factor 1 --dx .1 --dy .05 --time-scale .5 --drying isothermal
python3 -m reference.cases.printing.print_planar --jobs 4 --factor 1 --dx .1 --dy .05 --time-scale .5 --drying cooled
python3 -m reference.cases.printing.print_planar --jobs 2 --factor 1 --speed .05 --speed .2 --frequency 1000 --dx .1 --dy .05 --time-scale .25
```
