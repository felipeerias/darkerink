# Where does the water go in a printed line?

Murali et al. measured both the wet width and the water remaining at the centre of a line on Mondi DNS HSI NF. In one 30 mm print, the centre falls from 1.198 to 0.441 kg of excess water per kg of paper between 5 and 25 mm behind the nozzle. The previous cross-section model left 0.884 kg/kg at the latter point. This comparison tests two possible explanations, delayed entry into cellulose fibres and the dependence of drying on water activity. Longitudinal measurements from the same experiment test how far water moves along the print. [Published experiment](https://doi.org/10.1016/j.ijheatmasstransfer.2021.121466) · [Water observations and extraction](../../../research/studies/transport/venditti-dynamics.md) · [Longitudinal measurements](../../../research/studies/print-geometry/README.md)

## What the experiment measures

The optical calibration estimates total added water **in the sheet**. It counts water held in the fibres as well as water in the inter-fibre pores. The weighing experiment gives a holding capacity of 94 µg/mm² above ambient and a sheet mass of 77 µg/mm² at about 30% RH. Splitting that capacity into two stores therefore changes the comparison only when it changes transport, surface storage, or drying. Moving water between the two at the observation point leaves the optical mass there unchanged. [Capacity and kinetic evidence](../../../research/studies/fibre-exchange/README.md)

Each slice receives the dose $26/v$ µg/mm, with a 0.2 mm transverse footprint, mobile surface liquid and a power-eight hydraulic potential. The clock and mobility from the earlier width fit are $k=0.000198361$ s⁻¹ and $D=D_s=0.00477666$ mm²/s. First we freeze those values to isolate each change in physics. Then we allow one common multiplier on $D$ and $D_s$ for each main case, using only the widths at 0.1 and 0.5 mm/s. This second comparison gives each case the same numerical target. It allows the earlier dye-line ratio $D/k$ to change. All centre measurements stay outside both fits. [Original calibration](printed-line.md) · [Comparison code](print_mechanisms.py)

The reserved through-thickness subset has three speeds, 0.05, 0.2 and 1 mm/s. The faster prints at 2 and 5 mm/s deliver less than the water needed to fill the nominal footprint through its depth. The replay reports these two separately. The within-line score uses four additional positions at 0.2 mm/s, omitting the 20 mm measurement already scored in the speed comparison. The five positions share a single optical map. Their nominal ages of 25, 50, 75, 100 and 125 s give time since nozzle passage under the independent-slice assumption.

## Reversible uptake by fibres

Let $p=1-f$ and $f$ be the fractions of sheet capacity available to mobile pores and fibres. The model tracks mobile pore water $P$, fibre water $F$ and surface water $H$, all per unit of total capacity. Water enters the mobile compartment. Liquid exceeding its available pore space ponds on the surface. The cross-sheet flux derives from the potential $D(P/p)^8+D_sH$. The transfer to fibres is $h[f(P/p)-F]$. The drying law removes $kP$ and $kF$. Under sustained full pore saturation, $1/h$ sets the characteristic filling time in the absence of drying. In a sealed unsaturated cell, redistribution at constant total water has the shorter time $p/h$.

This linear exchange is a testable simplification of a two-compartment sheet. The model in Murali's surfactant study uses pressure differences, and its mobility has different units. Instantaneous exchange recovers the single-store law exactly because $P/p=P+F$ when the sheet is unsaturated. The finite-rate solver eliminates the new fibre content from the implicit water step and then reconstructs it. This preserves the dose across exchange, flow and evaporation. Tests include reversible release, a closed cell, stiff exchange and a spatial diffusion–exchange mode with an exact matrix-exponential solution. [Solver](../../transport/fibre_line.py) · [Verification](../../tests/test_fibre_line.py)

## Water activity and evaporative cooling

A second set of runs keeps a single in-sheet store and replaces $kS$ with water loss to the air. We use the paper's GAB sorption parameters $M_0=0.061$, $C=18.647$, $b=0.85$. With local vapour activity $a$, the water content is

$$
g(a)=\frac{M_0 C b a}{(1-ba)[1+(C-1)ba]},\qquad
S=\frac{77}{94}\left[g(a)-g(0.30)\right].
$$

The equilibrated sheet mass approximates dry mass, following the source. We cap activity at one when free liquid is present. This is an additional closure above the isotherm's endpoint, reached at 0.332 kg/kg excess water ($S=0.272$). The water flux is $j=k_m[a\rho_{sat}(T)-0.30\rho_{sat}(25\,°\mathrm C)]$ with $k_m=0.0028$ m/s. Saturated vapour density comes from the authors' vapour-pressure relation and the ideal gas law. A single net transfer coefficient represents exposure to air. We normalize $j$ by 0.094 kg/m² to obtain the sink in saturation per second. Rates and their implicit tangents use a piecewise-linear table over 1,024 activity intervals, including both endpoints. [Thesis, Chapter 3, equations 3.6 and 3.16–3.19](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=57) · [Evaporation implementation](../../paper/evaporation.py)

One thermal assumption holds the paper at 25 °C. The other balances local heat supply $9(25-T)$ W/m² against the latent heat loss $2.4417\times10^6 j$ W/m². This latter balance is the authors' limit for a uniform steadily wet region. Extending it across the whole transient line omits heat storage, in-plane conduction, droplet temperature and sorption heat. The saturated evaporation rates are 0.0448 and 0.0245 µg/mm²/s, respectively, compared with 0.0186 µg/mm²/s for the existing clock. Each activity law also has a linear $kS$ control matched to its saturated rate. This separates the effect of increasing the wet rate from the effect of retaining near-constant evaporation over a range of moisture contents. [Source discussion of the steady limit, §3.5.1](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=61) · [Flux and energy checks](../../tests/test_paper_evaporation.py)

## Does the assumed cooling match the infrared camera?

Figure 3.8b measures the centre temperature at the same positions as the optical moisture traces. At 0.2 mm/s the measured cooling at 5, 10, 15, 20 and 25 mm is 3.01, 3.35, 3.11, 3.36 and 3.56 K. All five measured moisture values exceed the free-water activity threshold. The local steady heat balance therefore predicts 6.64 K throughout, even if we give it the measured moisture directly. Across eleven distinct speed–position pairs the cooling error is 3.30 K RMS when evaluated at observed moisture and 3.51 K with the simulated water field and refitted mobility. Holding the sheet at 25 °C gives zero cooling and 3.59 K RMS. The paired experiment detects missing heat dynamics independently of the high centre-water prediction. These temperatures alone cannot identify the evaporated mass. [Infrared readings and reproduction](../../../research/studies/transport/venditti-dynamics.md#temperature-at-the-same-position) · [Thermal comparison code](print_mechanisms.py)

## Which changes survive a width-only recalibration?

| Model | Fitted $D=D_s$ (mm²/s) | Reserved width RMSE (mm) | Reserved centre RMSE (kg/kg) | Four additional centres RMSE (kg/kg) | Centre at 125 s (kg/kg) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Single store | 0.00397 | 0.418 | 0.394 | 0.254 | 0.890 |
| 0.6 s fibre response | 0.00397 | 0.417 | 0.392 | 0.254 | 0.890 |
| 6 s fibre response | 0.00395 | 0.405 | 0.354 | 0.256 | 0.893 |
| 60 s fibre response | 0.00289 | 0.375 | 0.301 | 0.279 | 0.831 |
| 600 s fibre response | 0.00131 | 0.621 | 0.131 | 0.343 | 0.724 |
| Fibre uptake disabled, half the capacity inaccessible | 0.00113 | 0.522 | 0.142 | 0.350 | 0.610 |
| Activity-based drying, isothermal | 0.00472 | 0.410 | 0.328 | 0.222 | 0.843 |
| Linear drying at the same isothermal wet rate | 0.00449 | 0.410 | 0.341 | 0.232 | 0.859 |
| Activity-based drying, cooled | 0.00417 | 0.416 | 0.371 | 0.244 | 0.875 |
| Linear drying at the same cooled wet rate | 0.00407 | 0.416 | 0.379 | 0.249 | 0.883 |

The early centre puts a useful upper bound on the proposed fibre filling time. At 25 s the measured 1.1982 kg/kg is **98.15% of available sheet capacity**. If fibres begin at ambient and hold fraction $f$, even a pore compartment kept completely full from time zero can attain at most $S=1-f\exp(-t/\tau)$ with evaporation switched off. The reading requires $\tau\leq 7.58$ s at $f=0.5$, or 7.17 s at $f=0.604$. This is a conditional bound for the exposure clock and optical calibration used here. Water arriving before nozzle passage, a different capacity split, or a different interpretation of near-saturated transmission changes it. The published 0.60 ± 0.15 s measurement is a thickness response on an anonymized printing paper. Its use as a trial filling time is an assumption. [Kinetic and capacity evidence](../../../research/studies/fibre-exchange/README.md)

The bound is informative because of the early high reading. Its numerical value is sensitive to measurement error near full capacity. The 60 s case reaches only 0.817 kg/kg at 25 s, and the 600 s case reaches 0.635. Making the fibres very slow improves the speed-sweep centre score partly by lowering the early peak. It worsens the fixed-dose profile, which starts near saturation and then drops sharply. A subsecond response and the single store give almost identical late moisture. With the original mobility frozen, the single-store endpoint is 0.8687 kg/kg, the 0.45–0.75 s cases span 0.8690–0.8691, and increasing the fibre share to 0.604 in the 0.6 s case gives 0.8692. Neither calibration provides evidence to assign this paper a mass-exchange constant.

The faster isothermal evaporation case reduces the frozen 125 s prediction to 0.841 kg/kg, still 0.400 kg/kg above the observation. At the same saturated flux the linear control gives 0.852. Most of the deficit persists under both thermal approximations. The spatially resolved 2D runs also test these evaporation laws on low-dose prints 600 s after printing began. [Moving-nozzle results](planar-line.md)

![Centre moisture along the 130 µg/mm print and water width versus paper speed. Filled black width markers are the two observations used to fit mobility.](print-mechanisms.png)

## Replay and numerical sensitivity

The default uses 160 cells over an 8 mm half-width. Time steps begin at 0.025 s, increase after 0.5, 4 and 30 s, and reach 2 s only after 150 s. This resolves the subsecond hypothesis and improves early integration compared with the original loss-time clock. The frozen single-store endpoint changes from the earlier 0.884 to 0.869 kg/kg with the finer physical-time integration. The table uses each model’s own width-only mobility fit with the original loss coefficient or prescribed activity flux. Across the main cases, doubling the cells and halving time steps at fixed fitted mobility changed any sampled centre by at most 0.010 kg/kg, FWHM by 0.045 mm and the 125 s centre by 0.001 kg/kg. The maximum water balance error was below $9\times10^{-12}$ µg/mm. Each distinct snapshot includes remaining water, surface water and the balance residual, and fibre cases report their fibre inventory.

```sh
python3 -m reference.cases.printing.print_mechanisms --refine --plot reference/cases/printing/print-mechanisms.png
python3 -m reference.cases.printing.print_mechanisms --case equilibrium --case activity_cooled
python3 -m unittest reference.tests.test_fibre_line reference.tests.test_paper_evaporation
```
