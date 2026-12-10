# A finite dose of ink on printing paper

At a line load of 270 µg/mm, Venditti et al.'s 0.025 wt% fluorescein solution contains 269.93 µg/mm of water. The 0.2 mm deposition footprint on their Mondi DNS HSI NF paper can hold about 18.8 µg/mm above ambient. A model that puts the entire instantaneous dose into a saturated stripe of that width would lose 93% of the applied water. The new reference accounts explicitly for both the liquid in the paper and the excess as they spread. A separate experiment on the same grade tests the predicted water distribution at known times. [Dye experiment](https://doi.org/10.1021/acs.langmuir.1c01624) · [Pure-water experiment](https://doi.org/10.1016/j.ijheatmasstransfer.2021.121466)

## Water and dye during application

The calculation follows a symmetric section across the line. Each cell holds total added water $U$ in units of the measured available capacity, 94 µg/mm². Internal water is $S=\min(U,1)$ and excess surface liquid is $H=U-S$. The capacity measurement includes both pore water and fibre uptake. Assuming instantaneous local filling gives a simple upper limit on how fast water can enter the sheet. The model places the remaining water in a pool. The source experiments do not directly measure that pool on the fluorescein prints. [Capacity, imaging and experimental conditions](../../../research/studies/transport/venditti-dynamics.md)

Water moves down the gradient of $D S^m+D_s H$, with local evaporation $kS$. In the **pinned pool** case, excess liquid stays where it was deposited and supplies the sheet as space becomes available. The **mobile pool** case sets $D_s=D$ so excess liquid can also spread along the surface. This effective diffusivity is a sensitivity to surface mobility. The experiment supplies no film-flow coefficient. The 1D section has no longitudinal exchange with its neighbours.

Each accepted water flux carries dye from its donor cell. With dissolved concentration $C$ and equilibrium retention capacity $K$, inventories in paper water, surface water and the solid are proportional to $SC$, $HC$ and $KC$. Evaporation leaves dye behind. The source can deposit its finite stock at once or at a specified rate over an exposure time. Both modes keep separate accounts for stock awaiting application, delivered dye, delivered water and evaporated water. The calculation assumes that pore liquid and surface liquid in a cell share one concentration. [Implementation](../../transport/finite_line.py) · [Analytical and budget tests](../../tests/test_finite_line.py)

## Maximum widths in the fluorescein prints

Each rate $q$ and paper speed $v$ gives a printed load $q/v$. We keep the original split, fitting widths at 6.75, 27 and 108 µg/s at 0.2 mm/s. The other two rates and the second speed sweep are available for evaluation. Its repeated operating point and two extrapolations are reported separately. The optical observation follows the authors' modelling convention. We track the maximum full wet width above 3.5% of the initial internal centre water, and independently track the maximum dye width above 30% of the instantaneous peak total dye per area. The two maxima can occur at different times. The original dye observable uses total dye inside the paper. Our top-view prediction also counts dye in the pool. Camera contrast and the optical weight of a surface film remain uncertain. [Observations and Fig. 3 fit split](../../../research/studies/transport/README.md#4-retardation-of-a-dissolved-colourant) · [Fig. 4 speed sweep](../../../research/studies/transport/venditti-speed.md)

Endpoint widths determine the ratio $D/k$ in mm². Scaling $D$, $D_s$ and $k$ by the same factor changes the clock but preserves the maximum widths for instantaneous deposition. For each candidate power we fit this ratio to the three wet widths, then fit $K$ to their dye widths. Early runs with a quadratic law spread water too far at low loads. Extending the comparison to the three powers already used for strip uptake gave the following calibration errors.

| Pool | Wet-width fit RMSE for powers 2 / 4 / 8 (mm) | Power-8 $D/k$ (mm²) | Power-8 $K$ |
| --- | --- | ---: | ---: |
| Pinned | 1.394 / 0.698 / 0.141 | 32.23 | 5.46 |
| Mobile | 1.181 / 0.585 / 0.108 | 24.08 | 6.10 |

| Model | Reserved rates, wet / dye RMSE (mm) | New in-range speeds, wet / dye RMSE (mm) |
| --- | ---: | ---: |
| Pinned pool, power 8 | 0.430 / 0.027 | 0.108 / 0.083 |
| Mobile pool, power 8 | 0.334 / 0.025 | 0.044 / 0.099 |
| Earlier empirical width model | 0.192 / 0.036 | 0.123 / 0.066 |

Each evaluation column contains two print settings. In the mobile case the wet width at the reserved 67.5 µg/mm load is 1.55 mm against 1.32 mm measured. At 270 µg/mm it is 4.51 mm against 4.10 mm in the rate sweep and 4.49 mm in the speed sweep. Identical loads give identical predictions for instantaneous deposition. Using separate surface mobility improves the water prediction in these conditions. The data leave both the surface flow and the microscopic origin of dye capture unresolved. [Benchmark, per-condition predictions and errors](printed_line.py)

Setting $K=0$ while keeping the mobile-pool water law and optical cutoffs fixed gives dye-width RMSE of 2.762 mm on the reserved rates and 2.624 mm on the new speeds. Retention therefore materially changes the predicted photographic extent. Its fitted strength depends on how that extent is measured. With $K$ frozen, moving the dye cutoff from 30% of peak to 20% or 40% changes the new-speed dye RMSE from 0.099 to 0.017 or 0.172 mm. The 30% cutoff comes from the authors' model. We keep it fixed for the main comparison.

![Maximum wet and dye widths for two surface mobility assumptions against both measured print sweeps](printed-line.png)

## Does the water reach the right place at the right time?

Murali et al. printed pure water onto the same grade, then measured transverse width at half the current peak and centre water content 20 mm behind the jet. For an independently aging section the time is $20/v$ seconds. The paper clearance, liquid and measurement method differ from the fluorescein experiment. We freeze the power and $D/k$ from the dye-line widths. Only $k$ is calibrated, using **two pure-water widths**, at 0.1 and 0.5 mm/s. The three other speeds above the through-thickness loading estimate and all centre water measurements stay out of that fit. The two faster prints below that loading estimate have separate scores. [Measured widths, moisture profiles and extraction](../../../research/studies/transport/venditti-dynamics.md) · [Timed replay](print_water.py)

| Pool | Fitted $k$ (s⁻¹) | Three reserved width RMSE (mm) | Same three centre measurements RMSE (kg/kg) |
| --- | ---: | ---: | ---: |
| Pinned | 0.000202 | 0.608 | 0.408 |
| Mobile | 0.000198 | 0.445 | 0.392 |

The centre measurements are kg of excess water per kg of ambient-equilibrated paper. At the fixed load of 130 µg/mm, the measured centre falls from **1.198 to 0.441 kg/kg** between 25 and 125 s. The mobile-pool prediction falls from **1.221 to 0.884 kg/kg**. Four positions on this profile add information beyond the 20 mm reading already scored. Their centre RMSE is 0.252 kg/kg. They come from the same optical map.

A diagnostic fit to centre moisture at the same two calibration speeds gives $k=0.00220$ s⁻¹ for the mobile case, eleven times the width-derived rate. On the three reserved speeds, centre RMSE drops to 0.249 kg/kg while width RMSE rises to 0.819 mm. This trade-off persists when we double both spatial and time resolution. The loss rate acts as an effective time scale for the entire model. These data do not independently determine evaporative flux. Longitudinal flow, the transverse transport law and the timing of internal water storage can all affect the measured centre.

![Measured and simulated width, centre moisture across speeds and centre moisture at fixed dose](print-water.png)

The follow-up comparisons use the same two calibration widths to test fibre exchange and evaporation, and the longitudinal wet ends to evaluate a moving source. [Storage and drying results](print-mechanisms.md) · [Two-dimensional transport](planar-line.md)

The component also accepts physical units directly. Here the mobile-pool coefficients use the width-derived time scale. After 125 s the object exposes the internal saturation profile, the surface inventory, the dye inventory and the two mass balance residuals.

```python
from reference.transport.finite_line import FiniteLine

line = FiniteLine(270., capacity_ug_mm2=94., footprint_mm=.2, power=8,
                  diffusivity_mm2_s=.004777, surface_diffusivity_mm2_s=.004777,
                  loss_per_s=.00019836, retention_capacity=6.103,
                  dye_mass_fraction=.00025, application_duration_s=2.)
line.advance_to(125., max_step_s=.5)
water_in_sheet_ug_per_mm = line.pore_water_ug_mm
total_dye_ug_per_mm = line.total_dye_ug_mm
```

A separate NMR study on a hydrophilic cellulose sheet measures wetting through the thickness and the slower structural swelling independently. It tests the assumption of instantaneous internal equilibration. Converting thickness growth into stored water, or applying those rates to Mondi paper, would require additional material evidence. [NMR measurements](../../../research/studies/depth/README.md) · [Thickness-response comparison](../strips/swelling.md)

## Can time under the nozzle explain the equal-load difference?

For the two 270 µg/mm prints, decreasing the speed from 0.2 to 0.1 mm/s while halving the delivery rate increases the measured maximum wet width by **0.395 mm** and the dye width by **0.138 mm**. We replayed both rates as finite deliveries with the water-width time scale and an assumed 0.2 mm nozzle footprint along the print. This gives 1 and 2 s exposures. The reported footprint was measured across the print, so we also tried along-track lengths of 0.1 and 0.4 mm. Across both pool assumptions and all three lengths, the slower pass changes the predicted wet width by less than 0.001 mm and the dye width by at most 0.020 mm. The modelled exposure effect is too small to account for the observed difference. The study gives no replicate uncertainty for that matched pair. [Equal-load observations](../../../research/studies/transport/venditti-speed.md)

## Reproduce and check resolution

```sh
python3 -m reference.cases.printing.printed_line --check-resolution --detectors --plot reference/cases/printing/printed-line.png
python3 -m reference.cases.printing.printed_line --power 2 --refit
python3 -m reference.cases.printing.printed_line --power 4 --refit
python3 -m reference.cases.printing.printed_line --power 8 --refit --cells 320 --subdivisions 2
python3 -m reference.cases.printing.print_water --diagnostics --plot reference/cases/printing/print-water.png
python3 -m reference.cases.printing.print_water --diagnostics --cells 320 --subdivisions 2
```

Default scores use 160 cells across an 8 mm half-domain with a grid face at the deposition edge. With coefficients frozen, doubling cells changes any selected-model maximum by up to 0.048 mm wet and 0.049 mm dye. Halving time steps changes them by up to 0.057 and 0.011 mm respectively. Doubling the domain at fixed cell length leaves both maxima unchanged to the printed precision. Recalibrating at the higher spatial and time resolution changes the mobile case's reserved-speed wet RMSE from 0.044 to 0.032 mm, and dye RMSE from 0.099 to 0.101 mm. Small differences between width scores should be read at that numerical and graphical resolution.

Keeping the 160-cell coefficients fixed makes the dye front's numerical sensitivity visible. On the mobile-pool case, the following refinements use the same physical model and observations. The narrower numerical transition changes the inferred 30%-of-peak dye width.

| Cells per half-line | Time subdivisions | New-speed wet RMSE (mm) | New-speed dye RMSE (mm) |
| ---: | ---: | ---: | ---: |
| 160 | 1 | 0.044 | 0.099 |
| 320 | 2 | 0.030 | 0.112 |
| 640 | 4 | 0.024 | 0.129 |
| 1280 | 8 | 0.019 | 0.144 |
| 2560 | 16 | 0.019 | 0.160 |

The 2560-cell check covers the two new speed settings and the largest fitted load. Run `python3 -m reference.cases.printing.printed_line --surface mobile --cells 2560 --subdivisions 16` to evaluate all loads at that resolution. Part of the coarse-grid dye agreement comes from numerical spreading. The dye width at 270 µg/mm still shifts by 0.022 mm between the last two grids. Repeating the original three-dose calibration at 640 cells and four time subdivisions gives $D/k=23.98$ mm² and $K=5.48$, with new-speed wet and dye RMSE of 0.023 and 0.095 mm. Re-estimating retention can absorb some discretization error, so comparing frozen coefficients matters.

By the end of each default instantaneous replay the water remaining is below $1.2\times10^{-18}$ of the input and neither width maximum changes between 24 and 48 loss times. Water balance residuals are below $4\times10^{-13}$ µg/mm and dye residuals below $2\times10^{-16}$ µg/mm at the reported endpoints. Analytical and regression tests also check partial delivery, drying and diffusion against independently known solutions.
