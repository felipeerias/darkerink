# CFSP hydraulic properties and water uptake

Rath and Toley report a capillary-pressure curve, a permeability curve and van Genuchten parameters for their Millipore CFSP cellulose pad. This comparison uses their material data to predict the 30, 60 and 90 s section measurements. All three times serve as evaluations of the hydraulic candidate. The empirical power laws use the first two times for fitting. Run `python3 -m reference.cases.strips.rath` for the predictions and `python3 -m reference.cases.strips.rath --plot reference/cases/strips/rath-comparison.png` to regenerate the figure. [Author preprint, Fig. 1A and SI S2](https://doi.org/10.26434/chemrxiv.12696545.v1) · [Section measurements and digitisation](../../../research/studies/moisture-profile/README.md)

## Constitutive law and units

With effective saturation `S`, shape parameter `m = 1 − 1/n`, positive suction magnitude `pc`, relative permeability `kr` and connectivity `l`, the reconstruction uses

```text
pc(S) = p* (S^(−1/m) − 1)^(1/n)
kr(S) = S^l [1 − (1 − S^(1/m))^m]^2
water diffusivity(S) = κsat kr(S) |dpc/dS| / (μ φ)
```

The paper's Richards equation uses volumetric liquid content `θ = φ S`. Dividing the horizontal water balance by porosity `φ` gives the diffusivity for `S`. SI Table S1 gives CFSP intrinsic saturated permeability `κsat = 4.3 × 10⁻¹² m²`, `φ = 0.90`, `n = 1.6`, `l = 0.5` and `α = 1.4`. The study assumes zero residual moisture. The earlier method estimates saturated permeability using the time for 1 cm of advance and a suction derived from the retention measurements, assuming full saturation of the wetted section. The partial permeabilities in Fig. S2D were calculated from the suction curve using a parallel-capillary construction anchored to that estimate. [CFSP SI Table S1 and Fig. S2](https://doi.org/10.26434/chemrxiv.12696545.v1) · [Earlier method, Eq. 4](https://doi.org/10.1021/acs.langmuir.8b01345) · [Partial-permeability construction, SI S1–S2](https://doi.org/10.1021/acs.langmuir.8b01345.s001)

Table S1 omits the unit of `α`. The earlier methods paper describes the pressure-head convention `p = ρgH`. Taking `α = 1.4 m⁻¹`, water density `ρ = 1000 kg/m³` and gravity `g = 9.80665 m/s²` gives `p* = ρg/α = 7.005 kPa`. This interpretation predicts approximately 51, 24 and 9 kPa at saturations 0.30, 0.45 and 0.70, close to the plotted midrange. At about 0.19 saturation the curve predicts 111 kPa where the plot extends above 250 kPa. With an assumed water viscosity of 1 mPa·s, the dimensional prefactor `10⁶ κsat p* / (μ φ)` is **33.47 mm²/s**. The lookup table integrates relative permeability over dimensionless suction. Neither the dimensional scale nor the curve shape is adjusted to the Fig. 1A uptake profiles. [CFSP Fig. S2A](https://doi.org/10.26434/chemrxiv.12696545.v1) · [Earlier COMSOL protocol, SI p. S6](https://doi.org/10.1021/acs.langmuir.8b01345.s001) · [Potential implementation](../../transport/hydraulics.py)

## Prediction

The replay starts with a dry 100 × 8 × 0.83 mm pad under a saturated inlet, sealed far end and zero surface loss. It scores averages over the nominal 10 mm cut sections. These conditions approximate the experiment. The figure does not resolve initial moisture, reservoir head or evaporative loss. [Specimen and observation details](../../../research/studies/moisture-profile/README.md)

| Time | Sections | Saturation RMSE | Mean predicted minus measured |
|---:|---:|---:|---:|
| 30 s | 7 | 0.4403 | −0.3003 |
| 60 s | 9 | 0.3303 | −0.2122 |
| 90 s | 10 | 0.4400 | −0.2789 |

Water advances too slowly in this reconstruction. At 90 s the 40–50 mm section contains a predicted 0.210 against a measured 0.995, and the 50–60 mm section is dry in the numerical output against a measured 0.840. The best power law selected on 30 and 60 s has 90 s RMSE 0.0888. The authors plot their own COMSOL profiles close to the measured points. The difference from our reconstruction remains unresolved. [Comparison plot](rath-comparison.png) · [Authors' Fig. 1A](https://doi.org/10.26434/chemrxiv.12696545.v1)

At 200 cells, 128 time subdivisions and 4097 potential nodes, separate doublings of cell count, time subdivisions and potential nodes change any of the 26 predictions by at most 0.000218, 0.000672 and 0.000002 saturation, respectively. Doubling both space and time resolution gives 90 s RMSE 0.4401. The discrepancy is substantially larger than these numerical changes.

## Initial moisture and transport rate

The earlier group's protocol starts the numerical model at finite suction. Equations 8–9 weight each pressure reading by its measured saturation, `pᵢ = Σ Sⱼ pⱼ / Σ Sⱼ`, then report water uptake as `(S − Sᵢ) / (1 − Sᵢ)`. We applied that procedure to all 21 recoverable CFSP pressure points. It gives initial suction 55.02 kPa, or initial saturation 0.2864 by the table's retention law. Keeping the original material scale, this reduces the 90 s RMSE by 0.1003 to **0.3397**. Doubling the grid and temporal resolution gives 0.3398. Counting the merged wet-end cluster twice yields 49.28 kPa, initial saturation 0.3052 and 90 s RMSE 0.3301. The raw counts beneath the graphical cluster and the precise initial state used for Fig. 1A remain unknown. [Earlier primary protocol, Eqs. 6–9](https://doi.org/10.1021/acs.langmuir.8b01345) · [Digitised Fig. S2A](../../../research/studies/moisture-profile/cfsp-pressure.csv)

A separate rate diagnostic holds the analytical curve shape and dry initial state fixed and fits one dimensional prefactor on the 30 and 60 s profiles. Run `python3 -m reference.cases.strips.rath --fit-hydraulic-scale`. It gives **105.25 mm²/s**, 3.145 times the scale derived from the reported hydraulic inputs, with fit RMSE 0.1036 and reserved 90 s RMSE **0.0717**. Doubling both grid and temporal resolution gives 105.32 mm²/s and 90 s RMSE 0.0720. The mean signed error at 90 s on the default grid is +0.0259, and the 70–80 mm section is still too wet at 0.438 against 0.244 measured. Calibrating the rate therefore accounts for much of the dry-start discrepancy. A single fitted rate cannot identify which physical input or interpretation caused it. The separate graphical-curve comparison also checks the effect of interpolating the published suction and permeability directly. [Benchmark](rath.py) · [Graphical-curve comparison](rath_curves.py)
