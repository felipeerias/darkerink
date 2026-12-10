# Physical case comparisons on paper

[CPU painting model](../README.md) · [Strip cases](strips/) · [Moving-print cases](printing/) · [Painting cases](painting/)

The [paper-tooth benchmark](../paper/paper-tooth.md) compares surface-water pooling and the resulting dry pigment on three relief amplitudes. A [painting scene](../../examples/paper_tooth/paper-tooth.json) also uses the resolved height in dry-brush contact.

The [v1 painting reference](../painting-v1.md) runs ink and watercolour together from a finite brush or prescribed dose through drying, overpainting and lifting. Its scope report connects the shared model with the held-out measurements, numerical checks and open physical questions. [Gallery](../../examples/README.md) · [Example input](../../examples/flowering_branch/flowering-branch.json)

The specialist [thermal benchmark](printing/thermal-prints.md) tests how a moving print builds up a cold region. The earlier conservative ink model supports [strip immersion through drying](strips/japanese-ink.md), [finite drops and rewetting](painting/finite-ink-drops.md). Each comparison records its calibration, reserved observations, mass or heat balance and limits.

The CPU solver advances a one-dimensional saturation field and measures wet-front height, stored water, reservoir supply and evaporation at physical times. Its first case is Liu et al.’s grade 102 filter paper. That experiment measures both height and mass. The Japanese calligraphy strip study measures a dried stain and cannot independently constrain either water observable. [Liu measurements and extraction](../../research/studies/transport/README.md#1-height-and-mass-on-a-supplied-strip) · [Japanese strip evidence](../../research/studies/strip/README.md)

**Status.** Two sets of measurements favour water moving much more readily through wet paper than through nearly dry paper. That change improves retained mass on Liu’s filter-paper strips and sectional saturation on Rath and Toley’s cellulose pad. On the pad, a hydraulic model with one fitted transport rate predicts the reserved moisture profile to 7.2 percentage points RMSE. Predicting the rate from published material properties alone remains sensitive to pressure readings near full saturation. [Sectional moisture measurements](../../research/studies/moisture-profile/README.md) · [Hydraulic reconstruction](strips/rath-hydraulics.md)

On a third material, Whatman Grade 1, the same early-profile fitting rule selects a quadratic law. It predicts the 9- and 11-minute section measurements to 8.1 percentage points RMSE. A five-parameter diffusivity inferred from early measurements gives 7.9 points. The Grade 1 power and rate differ from the CFSP pad’s. [Grade 1 results, source comparison and replay](strips/whatman-grade1.md)

A dissolved tracer now moves with the water flux in each cell. At the reserved times on nitrocellulose and glass fibre, the concentration of extracted dye agrees with a passive tracer to 4.1 and 3.0 percentage points RMSE, respectively. The model still misplaces some water near the wet edge. A prewetted-strip experiment tests how far the dye travels and how broadly it spreads. [Water and dye from the same sections](strips/paired-dye.md) · [Concentration gradient on prewetted nitrocellulose](strips/saturated-dye.md)

Finite-source cases now cover an overloaded printed line and a draining well. A steep moisture-dependent mobility can reproduce the maximum extent of printed water and dye, while the timed pure-water check finds excess moisture lingering at the centre. A 60 µL well tests post-depletion flow with measured front positions. [Printed line and timed moisture results](printing/printed-line.md) · [Reservoir depletion](strips/finite-reservoir.md)

On the same printing paper, a pure-water comparison tests delayed uptake in fibres and two evaporation laws against published width, centre moisture and temperature. A planar benchmark carries the earlier water coefficients into a moving print and measures longitudinal wet ends. [Fibre exchange and drying](printing/print-mechanisms.md) · [Moving-nozzle benchmark](printing/planar-line.md)

New in-sheet moisture peaks constrain where a moving nozzle deposits water. With the water coefficients fixed, expanding the contact removes surface pooling while leaving large errors in the wet length. [Deposition comparison](printing/deposition-contact.md) · [Peak moisture observations](../../research/studies/print-geometry/source-footprint.md)

The moving-print reference also accepts the published van Genuchten–Mualem hydraulics. With the same nozzle, increasing the hydraulic scale shortens the low-dose wake and widens the line. A separate continuous-source calculation checks peak moisture at the nozzle. [Complete prints and numerical checks](printing/hydraulic-prints.md)

A through-thickness NMR experiment on a hydrophilic cellulose sheet measures the liquid front and the later change in sheet thickness separately. Its reference case compares instantaneous and delayed swelling under sustained wetting. [Swelling comparison](strips/swelling.md) · [Source measurements](../../research/studies/depth/README.md)

## Run

From the repository root with Python 3.11+, NumPy and SciPy:

```sh
python3 -m reference.cases.strips.liu
python3 -m reference.cases.strips.liu --catalogue-capacity --power 8
python3 -m reference.cases.strips.rath
python3 -m reference.cases.strips.rath --fit-hydraulic-scale
python3 -m reference.cases.strips.rath_curves
python3 -m reference.cases.strips.whatman
python3 -m reference.cases.strips.paired_dye --check-resolution
python3 -m reference.cases.strips.saturated_dye --refine
python3 -m reference.cases.printing.printed_line --check-resolution
python3 -m reference.cases.printing.print_water --diagnostics
python3 -m reference.cases.printing.print_mechanisms --refine
python3 -m reference.cases.printing.print_planar --jobs 4
python3 -m reference.cases.printing.print_planar --hydraulics text --source fixed_disk --factor 1 --dx .12 --dy .06 --time-scale .5 --terminal-step .0078125 --longitudinal-profiles --jobs 4
python3 -m reference.cases.strips.reservoir
python3 -m reference.cases.strips.swelling
python3 -m reference.cases.strips.liu --profiles > /tmp/liu-profiles.json
python3 -m pytest
```

The first two commands run the original Liu baseline and the mass-calibrated candidate. The Rath commands compare the power laws, the authors’ tabulated hydraulic parameters and the digitised hydraulic curves against measured sectional saturations. The Liu JSON includes predictions, observations, signed errors and water balances at all 24 digitised width/time pairs. With `--profiles`, saturation values are dimensionless cell averages in order away from the reservoir. Cell centre i is at (i + ½) × length / cells, starting with i = 0. Add `--refit` to repeat a 5 mm calibration, or use `--cells` and `--step-s` to refine space and time independently. The optional `--plot path.png` uses Matplotlib.

## Equations and assumptions

Let S be the fraction of accessible pore volume occupied by water. We test the capillary-diffusion law ∂S/∂t = D ∂²(Sᵐ)/∂x² − k S at m = 2, 4 and 8. The effective diffusivity m D Sᵐ⁻¹ vanishes in dry paper. Increasing m suppresses transport at low saturation and gives a steeper transition near the wet edge. The loss term scales with stored water. These are constitutive hypotheses. Measurements on other cellulose papers show that pore structure and the low-saturation regime can change the form of the diffusivity substantially. This case assumes uniform properties across strip width and thickness and omits gravity and tracer separation. [Liu et al., methods and Eqs. 1, 10–15](https://lmms.xjtu.edu.cn/__local/F/C2/F5/0BBE31E6B44633C2471BB3E0DE4_A4BBF141_12C3C7.pdf) · [Measured saturation dependence on other papers](https://doi.org/10.1103/PhysRevE.78.066317)

For the cellulose pad we can replace Sᵐ with a potential derived from the paper’s hydraulic properties. Water flux follows the gradient of capillary pressure, scaled by the permeability at the local saturation and divided by viscosity. Integrating permeability over suction gives the transport potential. The resulting equation uses the same conservative update as the powers above. The van Genuchten–Mualem calculation integrates in suction to avoid a singular derivative at full saturation. [Transport potential](../transport/hydraulics.py) · [Constitutive equations](https://doi.org/10.2136/sssaj1980.03615995004400050002x)

The supplied strip starts dry, with S = 1 at the reservoir and zero flux at the far end. The near boundary can also switch to zero flux on withdrawal. Call `advance_to(t, max_step_s=dt, supplied=True)` up to withdrawal, then advance to later times with `supplied=False`. The spatial field persists during the switch. Withdrawal here is a tested boundary condition. Its use with these material parameters has no matched withdrawal experiment.

The finite-volume update uses backward Euler, solving nonlinear face fluxes by Picard iteration. For hydraulic potentials a damped Newton solve supplies the initial iterate, including when parts of a measured pressure curve are flat. Each interior face transfers the same amount out of one cell and into the next. The reservoir lies half a cell from the first centre. Iteration stops when the largest saturation update is ≤10⁻¹¹, retrying with a halved step on nonconvergence. Storage is the integral of ρ × width × thickness × pore fraction × S, using ρ = 1 mg/mm³. Supply comes from the inlet flux and evaporated water from the sink integrated over the sheet. [Solver](../transport/water.py)

## Grade 102 baseline

Fit height on the eight 5 mm observations using a declared visibility threshold S = 0.10. The camera’s actual saturation threshold is unknown. Then fit the pore fraction to the independent balance readings at that width. The inferred D is 0.56436 mm²/s and k is 0.0017100 s⁻¹. The unconstrained storage fit requires pore fraction **1.3103**. We score the model at the absolute upper bound of 1.0 to give its mass prediction every advantage. This bound is physically unattainable for a sheet containing fibres. Liu et al.’s reported 0.69 is an effective filled fraction inferred using visible wet length. Substituting it as the saturated pore capacity here would further lower predicted mass. [Calibration and evaluation code](strips/liu.py) · [Digitised measurements](../../research/studies/transport/liu.csv)

| Width | Use | Front mean error / RMSE (mm) | Water mass mean error / RMSE (mg) |
| ---: | --- | ---: | ---: |
| 5 mm | Fit | −0.28 / 0.90 | −2.81 / 3.28 |
| 2 mm | Reserved | −0.04 / 1.09 | −2.18 / 2.26 |
| 10 mm | Reserved | −2.21 / 2.33 | −9.10 / 9.68 |

The sharp-front evaporation model gives mass RMSE of 1.09 mg and 3.62 mg on the two reserved widths. The quadratic baseline spreads too little water behind the assumed visible front. Changing the threshold alone changes what the camera would see. At 1010 s, thresholds of 5%, 10% and 20% give 41.91, 38.55 and 32.50 mm with identical stored water. [Baseline plot](strips/liu-comparison.png) · [Sharp-front comparison](../../research/studies/transport/README.md#1-height-and-mass-on-a-supplied-strip)

## How much water can fit in grade 102?

GE’s March 2013 Whatman Double Ring catalogue gives a basis weight of 80 ± 4 g/m² for the qualitative filter paper family including medium-speed grade 102. Liu measured thickness at 0.150 ± 0.007 mm. With solid cellulose density 1.5 mg/mm³, the implied dry void fraction is 1 − 0.080/(0.150 × 1.5) = **0.644**. The extreme combinations give 0.608–0.677. This is a dry-sheet estimate for the product family. Wet swelling, water absorbed into fibres and differences between lots can change the accessible storage. [Manufacturer’s catalogue, pp. 2 and 4](https://yiqi-oss.oss-cn-hangzhou.aliyuncs.com/aliyun/900100324/technical_file/file_278637.pdf) · [Liu’s strip dimensions and uncertainty](https://lmms.xjtu.edu.cn/__local/F/C2/F5/0BBE31E6B44633C2471BB3E0DE4_A4BBF141_12C3C7.pdf) · [Cellulose density, Cummins et al., Table S-1](https://doi.org/10.1021/acs.analchem.6b04717.s001)

First we varied the assumed camera threshold (0.10 or 0.40) and transport power (2, 4 or 8), fitting height first on the 5 mm strip as in the baseline. The six implied pore fractions were 1.310, 0.995 and 0.826 at threshold 0.10, and 0.857, 0.883 and 0.821 at threshold 0.40, respectively. Both choices affect the inferred capacity. Even the lowest exceeds the dry-sheet range. Reproduce a case with `python3 -m reference.cases.strips.liu --refit --power 4 --threshold .40`.

We then fixed the nominal dry capacity, fitted D and k to the eight **5 mm balance readings**, and estimated one camera contour from that strip’s eight heights. Changing the contour leaves the water field and its mass untouched. All choices use the same 2 mm and 10 mm evaluation strips. Those widths were excluded from fitting, although their baseline errors helped motivate the follow-up. The table gives RMSE over each width’s eight observations.

| Transport power | Fitted camera contour | Fit 5 mm, height / mass (mm / mg) | Reserved 2 mm, height / mass | Reserved 10 mm, height / mass |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 0.665 | 5.72 / 0.22 | 6.74 / 1.09 | 6.07 / 3.67 |
| 4 | 0.709 | 2.87 / 0.11 | 2.82 / 1.07 | 4.23 / 3.55 |
| 8 | 0.751 | 1.34 / 0.10 | 0.76 / 1.07 | 2.39 / 3.51 |

Power 8 gives the smallest errors on both 5 mm fitting observables among the three candidates, with D = 1.6311 mm²/s and k = 0.0012511 s⁻¹. At 1010 s the 10 mm strip contains 39.85 mg in the simulation and registers 43.99 mg on the balance. Over 10–1010 s it gains 34.52 mg in the simulation and 34.70 mg on the balance. A nearly constant difference accounts for much of the remaining absolute mass error on that strip. The original baseline missed the gain alone by 9.96 mg. Possible contributors include the nominal widths (±0.5 mm) and a meniscus force on the suspended strip. The experiment gives no independent force correction. At the same final time the camera sees 41.79 mm and the candidate predicts 37.06 mm. The data still expose a width-dependent discrepancy that this uniform, one-dimensional model cannot reproduce. [Measurements](../../research/studies/transport/liu.csv) · [Independent optical wetting observations on other papers](../../research/studies/transport/optical-front.md)

The choice between powers 4 and 8 depends on the assumed sheet capacity. Pairing the thickest sheet with the lowest basis weight gives 0.1063 mg/mm² of dry pore storage, against 0.0967 nominal. At this upper extreme, refitting gives 5 mm height RMSE of **0.95 mm for power 4 and 1.08 mm for power 8**, with mass RMSE near 0.10 mg for both. At the lower extreme (0.0870 mg/mm²), the corresponding height errors are 5.88 and 3.97 mm. The 5 mm observations favour a steeper law than the quadratic baseline across all three capacities, but they cannot determine the exponent precisely. Reproduce these fits with `--catalogue-capacity high` or `--catalogue-capacity low` and the desired `--power`.

![Height and mass on the calibration and reserved strips for the power-8 law at catalogue capacity](strips/liu-capacity.png)

## Where is the water inside the strip?

Rath and Toley measured how much water occupied successive 10 mm sections of a CFSP cellulose pad. This observable can distinguish profiles that give similar total masses and visible heights. We fit one diffusivity per power to the 30 s and 60 s profiles, then predict all ten sections at 90 s. The run uses a saturated inlet and neglects loss over 90 s. Each calibration time has equal weight. All coefficients belong to the CFSP pad. [Primary study](https://doi.org/10.1021/acssensors.0c01840) · [Figure extraction and experimental conditions](../../research/studies/moisture-profile/README.md) · [Benchmark](strips/rath.py)

| Transport power | CFSP D (mm²/s) | Fit RMSE (saturation fraction) | Reserved 90 s RMSE |
| ---: | ---: | ---: | ---: |
| 2 | 28.15 | 0.167 | 0.241 |
| 4 | 24.94 | 0.110 | 0.127 |
| 8 | 27.38 | 0.099 | 0.089 |

Power 8 also fits these training profiles best. At 90 s it predicts 0.473 saturation in the 70–80 mm section, where the measurement is 0.244. In the 40–50 mm section it predicts 0.887 against 0.995. The local errors show where a smooth power law still misplaces water. [Rath and Toley, Fig. 1A, Fig. S2 and Table S1](https://doi.org/10.26434/chemrxiv.12696545.v1)

![Measured and simulated water saturation in individual pad sections at 30, 60 and 90 seconds](strips/rath-comparison.png)

Repeating the three fits at 400 cells and 256 time subdivisions changed each predicted section average by less than 0.0015. Run `python3 -m reference.cases.strips.rath --cells 400 --steps 256` to reproduce the finer comparison. The plotted observations include readings slightly outside [0, 1] and exclude four obscured symbols at the fitting times. This preserves the limits of the published figure.

## Can measured material properties predict the uptake rate?

The CFSP experiment also gives a measured drainage-pressure curve and estimates of permeability. We tested two ways to reconstruct the properties of the same pad. One uses the authors’ tabulated parameters with the van Genuchten–Mualem equations. The second integrates 21 suction readings and 18 permeability readings directly from their plots. The authors derived the partial permeabilities from retention data and an estimate of saturated permeability. Using drainage measurements for advancing water assumes the same relation in wetting. [Parameter reconstruction and units](strips/rath-hydraulics.md) · [Digitisation and measurement method](../../research/studies/moisture-profile/cfsp-curves.md)

| CFSP case | Data used to set the transport rate | 90 s sectional saturation RMSE |
| --- | --- | ---: |
| Tabulated hydraulic parameters, initially dry | Published material properties | 0.440 |
| Same parameters, finite numerical starting saturation | Published material properties and earlier initialization protocol | 0.340 |
| Digitised hydraulic curves, initially dry | Published material properties | 0.299 |
| Same curves, finite numerical starting saturation | Published material properties and earlier initialization protocol | 0.141 |
| Same analytical shape as the first row, initially dry | One rate fitted on 30 and 60 s uptake | **0.072** |

The rate inferred from the tabulated parameters is 33.47 mm²/s under the pressure-head interpretation of their unspecified α unit. Holding the hydraulic shape fixed and fitting only this prefactor gives 105.25 mm²/s. This 3.14-fold difference accounts for much of the error. The fitted rate belongs to this experiment. The finite-start cases follow the earlier paper’s practice of initializing the model at finite suction and rescaling its output for comparison. Recoverable pressure markers give initial model saturations of 0.286 and 0.295 for the two reconstructions. These are choices about the initial state of the calculation. The physical moisture content of the pad before the run was unmeasured. [Hydraulic fits and initial conditions](strips/rath-hydraulics.md)

Pressure near full saturation has a disproportionate effect because permeability is highest there. The wettest cluster of markers in Fig. S2A reads about 2.34 kPa with roughly ±4.7 kPa of plotting uncertainty. Varying that reading within the interval allowed by a monotone curve and zero suction at full saturation moves 90 s error from **0.105 to 0.482** for the initially dry case. Those values describe sensitivity to reading this particular figure. They do not give a confidence interval or establish the true pressure. Doubling the number of cells or time subdivisions changed each nominal section prediction by less than 0.0007 saturation. The published measurements constrain the profile shape more tightly than they constrain the absolute transport rate. [Direct curve replay](strips/rath_curves.py) · [Source figure and endpoint assumptions](../../research/studies/moisture-profile/cfsp-curves.md)

For comparison across equations with different normalizations, integrate the diffusivity from S = 0 to 1. This gives 8.91 mm²/s for the tabulated hydraulic law, 14.93 for the nominal digitised curves (7.61–27.16 across the wet-cluster readings), 27.38 for the calibrated power-8 law and 28.03 for the rate-calibrated hydraulic law. The two analytical laws infer similar integrated diffusivities from the early uptake measurements. Reproduce the figure below with `python3 -m reference.cases.strips.rath_curves --plot reference/cases/strips/rath-pressure-sensitivity.png`.

![Near-saturation capillary pressure and resulting water profiles at 90 seconds](strips/rath-pressure-sensitivity.png)

## Numerical verification

The tests evolve a spreading compact pulse with an analytical, evaporating solution and compare cell averages. They also check a stationary supplied profile whose inlet flux balances evaporation, the sealed mass budget, post-withdrawal motion, a fully saturated far end, and zero uptake in immobile paper. A regression check exercises a front travelling across several initially dry cells per requested step. For the hydraulic law, independent numerical quadrature checks the transport potential and each cell’s flux balance. A small sinusoidal perturbation in a sealed strip tests decay at the analytically predicted rate. [Power-law tests](../tests/test_water.py) · [Hydraulic-law tests](../tests/test_hydraulics.py)

The calibration uses 200 cells and a maximum 0.25 s step. Reported scores use 400 cells and 0.125 s. At the eight calibration times, explicit comparisons with the frozen coefficients gave these largest absolute changes:

| Change | Front (mm) | Retained water (mg) |
| --- | ---: | ---: |
| 200 → 400 cells, fixed 0.03125 s | 0.00391 | 0.00086 |
| 400 → 800 cells, fixed 0.03125 s | 0.00092 | 0.00021 |
| 0.125 → 0.0625 s, fixed 800 cells | 0.00380 | 0.00093 |
| 0.0625 → 0.03125 s, fixed 800 cells | 0.00186 | 0.00046 |

Across the default evaluation, the largest magnitude of initial + supplied − evaporated − stored water was below 10⁻⁹ mg. The numerical changes are small compared with the physical discrepancies. The measured balance constrains stored water only. Supply and evaporation are model predictions.

The steady-profile and inlet-flux tests also cover powers 4 and 8. For the catalogue-capacity power-8 case, refining from 400 to 800 cells at fixed 0.0625 s changed the eight calibration heights by at most 0.0082 mm and masses by at most 0.00031 mg. Halving the timestep from 0.125 to 0.0625 s at 400 cells changed them by at most 0.0036 mm and 0.00024 mg.
