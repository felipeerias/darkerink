# Water uptake in Whatman Grade 1 filter paper

A quadratic transport law with one rate fitted at 3 and 5 minutes predicts the 9- and 11-minute sectional saturations with **0.081 RMSE**. The same procedure selected power 8 for the CFSP pad. Giving Grade 1 a five-parameter diffusivity inferred from its early profiles changes this error to **0.079**. We carry the simpler quadratic fit for the Grade 1 strip conditions tested here. The authors’ own plotted simulation scores **0.084** on the same two times. [Experimental sections](../../../research/studies/whatman-grade1/sections.md) · [Material measurements](../../../research/studies/whatman-grade1/material.md) · [CFSP comparison](../README.md#where-is-the-water-inside-the-strip)

```sh
python3 -m reference.cases.strips.whatman
python3 -m reference.cases.strips.whatman --cells 400 --steps 256
python3 -m reference.cases.strips.whatman --plot reference/cases/strips/whatman-grade1.png
```

The JSON includes per-section predictions and measurements, signed errors and the material parameters in `selected_paper`. These parameters describe water supply to a 100 × 10 mm horizontal strip with a wet inlet, a sealed far end and negligible evaporation over the observation period. The authors worked at ≥80% relative humidity. The nominal 0.18 mm paper thickness cancels from the normalized section observable. [Replay](whatman.py) · [Geometry and measurement procedure](../../../research/studies/whatman-grade1/sections.md) · [Manufacturer’s Grade 1 specification](https://www.fishersci.co.uk/content/dam/fishersci/en_EU/promotions/GEHealthcareLifeSciences/Whatman_Filtration_Quality_Matters_Pharma.pdf)

![Measured 10 mm section means and predicted water saturation at 5, 9 and 11 minutes](whatman-grade1.png)

## Transfer to later times

The fit uses 19 experimental section means at 3 and 5 minutes. We reserved all 29 recoverable means at 7, 9 and 11 minutes. The 5- and 7-minute experimental means agree to within 0.005 at every position, although the two panels show different error bars and simulated curves. The publication gives no explanation. We retain the original score and also report 9 and 11 minutes alone. Each time has equal weight, and each available section within a time has equal weight. A value of 0.10 corresponds to ten percentage points of apparent saturation. [Figure S7 transcription and comparison](../../../research/studies/whatman-grade1/sections.md)

| Model | Early RMSE | Reserved 7, 9, 11 min RMSE | Reserved 9, 11 min RMSE |
| --- | ---: | ---: | ---: |
| Published table, finite initial suction | 0.353 | 0.413 | 0.448 |
| Digitised properties and pore-bundle reconstruction, finite initial suction | 0.189 | 0.246 | 0.265 |
| Published hydraulic shape, one fitted rate, finite initial suction | 0.125 | 0.181 | 0.176 |
| Sharp front moving as √t, one fitted coefficient | 0.190 | 0.272 | 0.293 |
| Quadratic transport potential, one fitted rate | **0.035** | **0.089** | **0.081** |
| Fourth-power potential, one fitted rate | 0.081 | 0.133 | 0.125 |
| Eighth-power potential, one fitted rate | 0.136 | 0.202 | 0.197 |
| Profile-derived diffusivity, five fitted spacings | 0.020 | 0.091 | 0.079 |
| Authors’ red simulation curves, digitised separately | 0.078 | 0.080 | 0.084 |

The early RMSE selects the power from the same set of three tested on CFSP. For Grade 1 the selected equation is ∂S/∂t = D ∂²(S²)/∂x² with **D = 3.912 mm²/s**, initially dry. It overfills the last 10 mm section at 11 minutes (0.313 predicted and 0.204 measured), while the preceding section is too dry (0.361 against 0.471). These local errors persist despite a small two-time mean signed error of −0.005. The red-curve row measures how closely the authors’ simulation follows their observations. The substantial error of our table reconstruction remains unresolved. [Authors’ original curves and observations](https://doi.org/10.1021/acs.langmuir.8b01345.s001)

## Testing the hydraulic inputs

The table-based calculation uses the published Grade 1 saturated permeability, porosity and van Genuchten–Mualem shape. The pressure-head interpretation of α reproduces the middle of the published pressure plot. The estimated initial suction is 102.46 kPa, giving initial numerical S = 0.489. Following the authors’ equations, simulated observations are (S − Sᵢ)/(1 − Sᵢ). We use a saturated inlet. Using the wettest recoverable pressure reading instead gives inlet S = 0.942 and increases 9/11-minute error to 0.534. The study reports adhesive delamination for this paper. The precise numerical boundary pressure, physical initial moisture and resulting flow geometry are uncertain. [Source quantities and pressure units](../../../research/studies/whatman-grade1/material.md) · [Primary study, Eqs. 6–9](https://doi.org/10.1021/acs.langmuir.8b01345)

With the analytical shape fixed, fitting the dimensional prefactor on the two early profiles raises it from 2.382 to 16.77 mm²/s. Carrying the previous CFSP **dry-start** rate multiplier of 3.145 directly into a Grade 1 dry-start run gives 0.398 RMSE at 9/11 minutes. The uncorrected Grade 1 dry-start model gives 0.515. The equivalent local dry-start fit requires a multiplier of 14.85 and gives 0.232. Both the rate and the shape of the constitutive law matter here. [CFSP calibration protocol](rath-hydraulics.md#initial-moisture-and-transport-rate)

For the graphical reconstruction, 32 pressure markers and three resolved wet-end relative permeabilities constrain the law. Fourteen other permeability squares lie at or near the plot’s zero axis. We pool adjacent reversed saturations in order of decreasing measured suction, hold suction constant below the driest pressure knot, and extend to zero suction at full saturation. Below the first resolved permeability square, we reconstruct the curve shape by summing fourth powers of pore radii from ten equal saturation bands. We anchor this branch to the first resolved square and join positive permeabilities by log-linear interpolation. Varying the wettest marker by its ±6.42 kPa reading tolerance, clipped to the monotone range, gives 9/11-minute RMSEs of 0.282 and 0.269. Doubling the pore-band count gives 0.265. This combines drainage data, a calculated partial permeability and explicit endpoint assumptions. [Raw readings, reading precision and derivation](../../../research/studies/whatman-grade1/material.md)

## What the early profiles determine

For horizontal capillary diffusion with negligible loss, the first spatial moment of apparent saturation has a direct interpretation. With a sealed end at L, differentiating ∫₀ᴸ x S dx gives the difference in transport potential between inlet and tip. While the tip remains dry, ∫ x S dx / t estimates the full potential difference for an initially dry apparent field. The complete 5-minute profile gives **4.015 mm²/s** if water is uniform within each weighed section. Moving each section’s water as far left or right as possible gives **3.788–4.242 mm²/s** for those exact means. This bound covers unknown placement within the 10 mm sections. Experimental scatter adds uncertainty. Wetting the sealed tip reduces the moment growth rate, so the full inlet potential span is an upper bound on this observed quantity under the model assumptions. In the same apparent-saturation units the table-based reconstruction gives 0.590 mm²/s and the digitised properties give 2.925. Both fall below even the lower within-section bound. The rate-fitted hydraulic shape gives 4.154, inside the range, while still misplacing water locally.

We also inferred diffusivity from the early section means by the Bruce–Klute method. We fit five positive spacings for η = x/√t at six equally spaced saturation levels. The fit integrates the profile over each measured bin. Inverting that profile gives a saturation-dependent diffusivity whose integral is **3.912 mm²/s**. The conservative solver advances this law on the finite strip. A simpler control that just stretches the 3-minute measurements by √t and integrates their overlap with later bins gives 0.077 RMSE at 9/11 minutes. Using the 5-minute measurements gives 0.087. The later observations support the spreading time scale, while leaving several constitutive shapes plausible. [Bruce and Klute’s derivation](https://doi.org/10.2136/sssaj1956.03615995002000040004x) · [Inverse model](../../transport/similarity.py) · [Numerical tests](../../tests/test_similarity.py)

At the fitted quadratic rate, doubling the cell count from 200 to 400 at fixed maximum timesteps changes any scored section by less than 0.00003 saturation. Halving the maximum timesteps at 200 cells changes any section by less than 0.0011. Refitting at both finer resolutions gives 9/11-minute RMSE of 0.0810. Extending the sealed domain from 100 to 120 mm, the precut length, at fixed cell spacing and fitted rate gives 0.0812 RMSE on the same 9/11-minute observations.

**Transfer to another setup.** At 300 s the Rath strip’s 40–50 mm section averages 0.533 saturation. Cummins et al. report a visible front at 34 mm and approximately zero measured saturation beyond it at the same time on a different Whatman no. 1 strip with different lamination and reservoir contact. That cross-laboratory discrepancy exceeds the within-experiment model differences. The fitted rate and power should travel with their experimental conditions. [Cummins et al., supplement p. S-7](https://doi.org/10.1021/acs.analchem.6b04717.s001) · [Comparison of the two specimens](../../../research/studies/moisture-profile/README.md#related-whatman-no-1-measurements)
