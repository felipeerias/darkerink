# Transient heat and moisture on a moving NF print

A sheet with finite heat capacity cools progressively as water evaporates. On Murali et al.’s Mondi DNS HSI NF paper, the transient calculation reduces the error over eleven infrared stations to **0.98 K** with the model-text hydraulic scale and **1.33 K** with the table scale. Reading the same moisture fields with a local steady heat balance gives 3.40 and 2.86 K. The transient calculation still cools too slowly during the first 100 s, and both scales spread the 1000 Hz water line too widely. [Infrared and moisture experiment](https://doi.org/10.1016/j.ijheatmasstransfer.2021.121466) · [Eleven paired stations](../../../research/studies/transport/venditti-dynamics.md#temperature-at-the-same-position) · [Hydraulic scales and earlier water comparison](hydraulic-prints.md)

![Added moisture and sheet temperature for a 150 s print, measured and predicted centreline profiles, held-out 500 Hz cooling history and 300 Hz coldest positions](../../../examples/moving_print/moving-print.png)

The maps show the model-text scale at 1000 Hz and 0.2 mm/s after 150 s. The cross marks the nozzle. Positive downstream distance points toward the beginning of the print. The lower-left and lower-middle panels sample the same print on its centreline. The right-hand panels show separate runs at 0.05 mm/s. Open circles are measurements. At 300 s the infrared trace has two equally cold sampled downstream positions. [Measured profiles](../../../research/studies/transport/venditti-dynamics-profile.csv) · [Cooling amplitudes](../../../research/studies/print-geometry/ir-cooling-history.csv) · [Coldest positions](../../../research/studies/print-geometry/ir-centerline-minima.csv)

## Heat and water in the sheet

The finite-volume sheet receives 26 µg/s at 1000 Hz, scaled by frequency, over the same fixed disk of radius 0.11284 mm used in the hydraulic comparison. Available internal capacity is 94 µg/mm². The solid mass reference is 77 µg/mm², as in the paper’s weighed ambient sheet. The two in-sheet conductivities follow the published van Genuchten–Mualem shape with the model-text and Table 3.2 magnitudes. A separate surface pool stores water above internal capacity and uses the previous surface mobility. The source and material parameters are frozen for every temperature, speed, frequency and water comparison. [Prior finite-dose and source checks](hydraulic-prints.md) · [Water equations and fixed disk](../../transport/hydraulic_line.py)

The heat calculation follows Eqs. 3.10–3.19 in material coordinates fixed on the sheet. Water moved between neighbouring cells carries sensible heat at its upstream temperature. The incoming droplets are at 24.5 °C and the initial sheet and surrounding air are at 25 °C. In-plane conduction and heat storage use the paper’s moisture-weighted conductivity and volumetric heat capacity over a 0.1 mm thickness. The solid and water conductivities are 0.4 and 0.6 W/(m K), densities 1500 and 1000 kg/m³, and specific heat capacities 1400 and 4180 J/(kg K). For the surface-pool extension we include its liquid sensible storage and keep conductive transport in the sheet. The symmetry plane is insulating, and the distant thermal boundaries are held at ambient. [Thesis Eqs. 3.10–3.22](https://research.tue.nl/files/188464395/20211123_Murali_hf.pdf#page=56) · [Table 3.2](https://research.tue.nl/files/188464395/20211123_Murali_hf.pdf#page=68)

Water activity comes from the GAB isotherm at the absolute local moisture, starting from equilibrium at 30% relative humidity and reaching unit activity at the top of the isotherm. The signed vapour flux uses the local sheet temperature and the published mass-transfer coefficient of 0.0028 m/s. Vaporization removes 2.4417 MJ/kg. Cool, initially ambient regions can take up water from air. Sensible heat exchange uses 9 W/(m² K). When the internal water changes, the sorption term integrates the published differential wetting heat of 1.5 MJ/kg times exp(−40θ), with θ in kg water/kg paper. This term weakens rapidly as the sheet wets. [Published heat and mass exchange](https://research.tue.nl/files/188464395/20211123_Murali_hf.pdf#page=57) · [Coupled solver](../../transport/thermal_line.py)

## Does it cool at the measured time and place?

The 500 Hz series was reserved intact for comparison. The six 300 Hz map profiles also expose the location and temperature at the nozzle. The 300 Hz peak-temperature panel and cooling-amplitude panel report the same six minima relative to an implied experimental baseline of 24.45 °C. Comparing anomalies removes this baseline difference while retaining the measured nozzle coordinates. The 1000 Hz station measurements use their published temperature anomalies. The original paper drew on these experiments while developing its model and fitted hydraulic coefficients. Our replay introduces no new fit. [Thesis Figs. 3.10–3.11](https://research.tue.nl/files/188464395/20211123_Murali_hf.pdf#page=53) · [Measured temperature coordinates](../../../research/studies/print-geometry/ir-centerline-minima.csv)

| Time (s) | Measured 500 Hz cooling (K) | Model-text scale (K) | Table scale (K) | Measured 300 Hz coldest position (mm) | Model-text position (mm) | Table position (mm) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0.66 | 0.14 | 0.12 | 6.46 | 0.00 | 0.00 |
| 10 | 2.09 | 0.73 | 1.02 | 6.46 | 0.37 | 0.45 |
| 50 | 5.33 | 2.77 | 3.62 | 6.46 | 1.80 | 1.80 |
| 100 | 6.05 | 4.07 | 4.93 | 8.69 | 3.30 | 3.10 |
| 300 | 6.03 | 5.63 | 6.04 | 10.03, 14.50 | 9.90 | 6.70 |
| 600 | 6.17 | 5.97 | 6.12 | 10.03 | 14.90 | 7.50 |

The measured 500 Hz line reaches half its terminal cooling after about **22 s** by linear interpolation between sampled times. The same calculation gives **58 s** for the text scale and **41 s** for the table scale. The late amplitudes agree much better than the buildup. The observed 300 Hz minimum already lies 6.46 mm downstream at 1 s. Both simulations locate it within one cell of the nozzle. At 600 s the measured minimum is 19.02 °C, while the measured nozzle remains at 24.18 °C. The models put the nozzle at 23.38 and 22.58 °C on their 25 °C baseline. The plotted traces do not determine the cause of the early location discrepancy. The authors explicitly neglect vertical imbibition transients lasting up to roughly the first second. [Thesis Figs. 3.10–3.11 and §3.4.1](https://research.tue.nl/files/188464395/20211123_Murali_hf.pdf#page=53)

| Root mean square error | Model-text hydraulic scale | Table hydraulic scale |
| --- | ---: | ---: |
| 300 Hz cooling amplitude, 6 times (K) | 1.06 | 0.66 |
| 500 Hz cooling amplitude, 6 times (K) | 1.46 | 0.97 |
| 300 Hz coldest position, 6 times (mm) | 5.06 | 4.97 |
| 300 Hz nozzle-temperature anomaly, 6 times (K) | 1.20 | 1.78 |
| 1000 Hz cooling, 11 speed–position pairs (K) | 0.98 | 1.33 |
| 1000 Hz reserved water width, 3 speeds (mm) | 2.42 | 6.46 |
| 1000 Hz reserved centre moisture, 3 speeds (kg/kg) | 0.150 | 0.383 |
| Wet end at 600 s, 5 frequencies (mm) | 11.13 | 4.38 |
| 500 Hz wet end, 6 times (mm) | 2.53 | 0.90 |

The location error uses the nearer of the two measured minima when they tie. For the 500 Hz cooling amplitude, applying the previous local steady thermometer to the same water profiles gives 3.14 K RMS error for both scales. Its water activity reaches one early, so it misses the time spent cooling the sheet. At 1000 Hz and 0.2 mm/s, however, the centre cooling from 5 to 25 mm downstream grows from 3.15 to 4.84 K with the text scale. The measured values at the five stations span 3.01–3.56 K. Coupling improves the temperature comparison while leaving a spatial discrepancy. [Local heat balance](../../paper/evaporation.py) · [Temperature stations](../../../research/studies/transport/venditti-dynamics-cooling.csv)

## What the moisture measurements rule out

At 1000 Hz and 0.05 mm/s the measured line is 5.80 mm wide, with 0.777 kg/kg excess at its centre 20 mm behind the nozzle. The text scale gives **9.83 mm and 0.581 kg/kg**. The table scale gives **16.01 mm and 0.270 kg/kg**. At 0.2 mm/s, the respective widths are **3.68 and 6.91 mm**, against **2.59 mm** measured. The five measured 600 s wet ends are **0.60, 4.31, 15.81, 26.95 and 38.94 mm** at 30, 100, 300, 500 and 1000 Hz. The text scale gives **8.10, 21.60, 30.26, 31.45 and 32.97 mm**. The table scale gives **1.86, 8.45, 21.67, 27.42 and 32.41 mm**. Both underpredict the high-dose overrun even as they predict excess transverse spreading. [Measured water widths](../../../research/studies/transport/venditti-dynamics-water.csv) · [Measured wet ends](../../../research/studies/print-geometry/wet-ends.csv)

Retain transient heat transport as a reference capability. It predicts changes in the cooling field that the local equilibrium approximation misses, including the downstream migration of its minimum. The table hydraulic scale describes the 500 Hz cooling and water-end histories more closely, whereas the text scale is closer on the reserved water widths, centre moisture and the 1000 Hz infrared stations. Neither scale qualifies as a quantitative NF material preset. The near-nozzle temperature and early location remain useful independent observables for assessing deposition and through-thickness physics.

## Conservation and numerical checks

In the 0.2 mm/s, 1000 Hz print the input at 150 s is 3.900 mg. The text-scale run has 3.639 mg inside the sheet, 0.010 mg on the surface and 0.251 mg of net vapour loss. The table run has 3.480, 0.003 and 0.417 mg, respectively. Both gross evaporation and condensation occur. The full-sheet ledger counts about 0.016 mg of condensation in each case. Surface pool amounts are sensitive to source-time resolution. Across all primary checkpoints the largest water residual is below 3 × 10⁻¹² µg.

The heat reference is the sheet at ambient temperature. At that same checkpoint the text-scale run loses 0.6123 J of latent heat and gains 0.4092 J from air and 0.0216 J from sorption. With droplet sensible heat (−0.0082 J), outgoing vapour sensible heat (+0.0035 J), the ambient walls (+0.0003 J) and the moisture-dependent storage term (−0.0029 J), the sheet and pool contain **−0.1887 J** of sensible heat. Eq. 3.12 specifies a weighted volumetric capacity C(M). Tracking the state C(M)(T−Tamb) while incoming and outgoing water carry their own sensible heat requires recording (dC−cp,w dM)(T−Tamb) at each update. This correction follows from the published storage law. It is reported separately from heat exchange with the surroundings. Across the full suite the largest absolute heat residual is below 1.3 × 10⁻¹⁴ J.

The algorithm alternates finite-volume transport in the two sheet directions. The heat solve combines implicit conduction with upstream sensible heat carried by the actual water transfers between cells. It integrates the moisture-dependent wetting heat over each water increment. The vapour flux uses the temperature and moisture at the start of the local exchange step, with implicit Newtonian heat exchange and an evaporation cap at the available water. The split update is first-order in time. Tests check exact attenuation of a two-dimensional heat mode at uniform moisture, signed condensation, droplet enthalpy, donor temperature for a known transfer in both directions, and whole-print mass and energy. [Thermal equations and discrete budgets](../../transport/thermal_line.py) · [Analytic and conservation tests](../../tests/test_thermal_line.py)

The full prints use cells up to 0.20 × 0.10 mm and time steps up to 0.5 s, further limited to 0.1 mm of nozzle travel. The code refines the 1 and 10 s observations independently from the same initial condition to 0.04 × 0.02 mm with a 1/64 s step; these finer checkpoints supply the first two points of each plotted or scored thermal history. The 0.06 × 0.03 mm, 1/32 s comparison changes those cooling amplitudes by less than 0.007 K. At 500 Hz, a uniform full-print mesh alone would give 0.31 and 0.29 K at 1 s for the two scales. The refined 0.14 and 0.12 K values place the early discrepancy on the same side of the measured 0.66 K. On 300 and 1000 Hz slow passes, extending the transverse half-sheet from 14 to 20 mm and the longitudinal margins from 16 to 22 mm changes the maximum cooling by less than 0.00014 K and the wet end by less than 0.00007 mm.

A second complete-pass grid used 0.15 × 0.075 mm cells and at most 0.25 s per step. At the three reserved 1000 Hz speeds, refining both resolutions changes the width by at most 0.020 mm across the two scales. On the 500 Hz history from 50 to 600 s the corresponding maximum change is 0.029 K in cooling, 0.039 mm in the wet end, and 0.15 mm in the coldest position. At 0.2 mm/s and 150 s the table-scale wet end changes by 0.068 mm. These checks are smaller than the discrepancies with the optical and infrared measurements.

## Reproduction

The runner writes one JSON entry per hydraulic scale, speed and frequency. Each checkpoint contains the water and heat ledgers, full longitudinal moisture and temperature profiles, coldest position, and wet end at 0.1 kg/kg excess. The 0.2 mm/s, 1000 Hz checkpoint also contains the two-dimensional fields. Use NumPy and SciPy for the solver, and Matplotlib to write the gallery figure. Increasing the worker count trades memory for elapsed time. [Runner](thermal_print.py) · [Observation operators and figure](thermal_compare.py)

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m reference.cases.printing.thermal_print --jobs 4 --output /tmp/nf-heat.json
python3 -m reference.cases.printing.thermal_print --speed .05 --frequency 300 500 --time 1 10 \
    --dx .04 --dy .02 --step .015625 --side 5 --margin 7 --jobs 4 --output /tmp/nf-heat-early.json
python3 -m reference.cases.printing.thermal_compare /tmp/nf-heat.json --refinement /tmp/nf-heat-early.json \
    --figure examples/moving_print/moving-print.png
python3 -m reference.cases.printing.thermal_print --speed .05 --frequency 300 500 --time 1 10 \
    --dx .06 --dy .03 --step .03125 --side 6 --margin 8 --jobs 4 --output /tmp/nf-heat-early-check.json
python3 -m reference.cases.printing.thermal_print --speed .05 .2 1 --frequency 500 1000 \
    --dx .15 --dy .075 --step .25 --jobs 3 --output /tmp/nf-heat-refined.json
python3 -m reference.cases.printing.thermal_print --speed .05 --frequency 300 1000 \
    --side 20 --margin 22 --jobs 3 --output /tmp/nf-heat-wider.json
python3 -m unittest reference.tests.test_thermal_line
```
