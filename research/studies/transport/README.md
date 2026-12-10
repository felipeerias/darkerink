# Water transport and colourant separation

These three research replays use different materials. The common implementation constraint is that a solver must expose the water it stores, the motion of its wet front and the distribution of its colourant as individually measurable quantities. The fitted numbers below belong to their respective specimens.

Run `python3 research/studies/transport/replay.py --details` from the repository root. The replay reads the three local CSVs and reports predictions and signed errors at each sampled condition. Omitting `--details` prints summary statistics. Positive error means prediction minus observation. Python 3.12, NumPy 1.26 and SciPy 1.11 were used. The model comparisons, click coordinates, extraction code and notes were produced for this project. Published figures and PDFs are linked at source.

## 1. Height and mass on a supplied strip

**Observation.** Liu et al. hung 50 mm strips of grade 102 filter paper above a reservoir of water containing 0.5% red additive by volume at 20 °C. Camera measurements average the wet-front height over the strip width. The balance measures the wet strip's mass increase. It does not separately measure inlet flow or evaporation. Nominal thickness was 0.15 mm. Four repeated height traces for 5 mm strips in Fig. 3 varied by less than 2 mm. Table 1 reports width uncertainty 0.5 mm, thickness uncertainty 0.007 mm, mass precision 0.1 mg, and 11.7% uncertainty in the inferred effective porosity. [Liu et al., §§2–4 and Figs. 3–8](https://doi.org/10.1016/j.applthermaleng.2014.09.057) · [Authors’ PDF](https://lmms.xjtu.edu.cn/__local/F/C2/F5/0BBE31E6B44633C2471BB3E0DE4_A4BBF141_12C3C7.pdf)

**Extraction.** [liu.csv](liu.csv) contains eight pairs of height and mass for each width. Figs. 7–8 on PDF page 7 contain experimental symbols in vector form, including symbols partially hidden by the model line. [extract_liu.py](extract_liu.py) locates the centres of the squares, triangles and diamonds, excludes the following legend entries, and applies separate axis calibrations to the two plots. It selects the nearest paired times to 10, 50, 100, 200, 400, 600, 800 and 1000 s. Samples differ by up to 10 s across widths. Values are printed to 1 s and 0.01 mm or mg. Plotting/rounding affects the last decimal and the reported measurement uncertainty dominates. These repeated times on the same curve are correlated. The eight-point RMSE equally weights the sampled times. With MuPDF 1.23.10 and the linked PDF (SHA-256 `75048a1466eb48a7121ebb48da3598883927314348b764e0592000d66a415104`), the following commands regenerate and compare the CSV.

```sh
python3 research/studies/transport/extract_liu.py liu.pdf > liu-reextracted.csv
diff research/studies/transport/liu.csv liu-reextracted.csv
```

**Model comparison.** Calibrate on the 5 mm strip and reserve the 2 and 10 mm strips. Fit effective porosity φ from the through-origin regression of stored mass on observed height, using m = ρ φ w d h and water density 1 mg/mm³. This gives φ = 0.692 compared with 0.69 in the authors' Fig. 4. Fit the height coefficients on the same 5 mm data alone by minimizing squared error in mm. The baseline is h = A√t. The candidate follows the paper’s Eq. 14, dh/dt = A/(2√t) − M h, h(0) = 0. The exact solution used here is A Dawson(√(Mt))/√M, with Dawson's integral. Height is independent of width in both models. The candidate fit gives A = 1.590 mm/√s and M = 0.000413/s. The baseline fit gives A = 1.321 mm/√s.

| Reserved width | Model | Height mean error / RMSE, mm | Mass mean error / RMSE, mg |
| --- | --- | ---: | ---: |
| 2 mm | Square root | −0.75 / 2.86 | −1.22 / 1.34 |
| 2 mm | With evaporation | −0.03 / 1.07 | −1.07 / 1.09 |
| 10 mm | Square root | −2.93 / 3.25 | −4.33 / 4.78 |
| 10 mm | With evaporation | −2.20 / 2.32 | −3.58 / 3.62 |

**Interpretation.** The fitted loss term improves every held-out RMSE. The 10 mm strip still rises higher than the candidate predicts, with a 3.22 mm miss at 1010 s, and both reserved widths retain more water on the balance than predicted on average. A 0.5 mm width uncertainty alone is a quarter of the nominal 2 mm width. Height curvature supports a dissipative correction over these times. The data used here do not independently identify evaporation flux, boundary effects, or width-specific pore volume. The replay checks the M → 0 limit and separately integrates evaporated mass over the time-varying wet extent. The largest absolute water-budget residual is below 10⁻¹³ mg. The integrated supply is modelled, so this verifies the equations' accounting only.

## 2. Continued advance after reservoir removal

**Observation.** Kasetsirikul et al. show supplied and withdrawn strips in Fig. 2b. A dashed line marks removal at 7 clock units. The main panel omits axis titles. We interpret the axes as seconds and millimetres using the paper's distance-versus-time protocol and Fig. 2a's 1 cm scale and 10 s frame spacing. The authors studied several cellulose and nitrocellulose membranes and laminations. The caption of Fig. 2 does not uniquely identify the specimen or the paper's cross-section. The measured capacities for other identified conditions range from 6.42 to 79.3 µL/cm² in §4.3 using the method in §3.5. Assigning one of them to Fig. 2 would introduce an unsupported mass calibration. [Kasetsirikul et al., Fig. 2, §§3–4](https://doi.org/10.3390/chemosensors8030065) · [Publisher PDF](https://mdpi-res.com/d_attachment/chemosensors/chemosensors-08-00065/article_deploy/chemosensors-08-00065-v2.pdf)

**Extraction.** [kasetsirikul.csv](kasetsirikul.csv) stores our main-panel pixel clicks for the open squares and triangles. Running `pdfimages -f 3 -l 3 -png kasetsirikul.pdf fig` on the linked PDF yields the 528 × 379 panel as `fig-001.png`. The ticks 0 and 40 are at x = 36 and 504.5, y = 339 and 19. Interpret clicks at integer or half-second times. Uncertainty of about ±2 native pixels near the overlapping removal markers corresponds to ±0.25 mm vertically and ±0.17 s horizontally. These are reading tolerances. The paper gives no replicate dispersion for the withdrawn branch. The 0, 10, 20 and 30 s photographs in panel a independently show the continued advance and slowing. The red edge moves roughly 26–29 native pixels up the montage, compared with a 59 pixel scale bar for 10 mm. The photographic displacement is approximate because registration and edge thresholds affect it.

**Model comparison.** Condition both models on the withdrawn front at removal, L₀ = 19.06 mm. Fit only the supplied trajectory to L = c tᵖ in log space, obtaining a local velocity of 1.04 mm/s at 7 s. Score the three withdrawn observations at 17, 27 and 37 s. The simplest model immediately arrests the front. For a finite-volume alternative, normalize the initial fluid volume to L₀ per unit cross-section. Let s be the final saturation relative to the initial average and let the moveable pool occupy (1 − s)L₀ initially. Wetting another ΔL costs sΔL from that pool. Assume front velocity is proportional to the mobile fraction left, starting at the supplied-case velocity. Then ΔL = B[1 − exp(−v₀Δt/B)] with B = L₀(1/s − 1). The supply curve fixes v₀. It cannot determine s. Each sensitivity uses a declared illustrative value and neglects evaporation during this 30 s interval.

| Relative saturation s | Predicted extra distance by 37 s, mm | Final signed error, mm | RMSE at 17, 27 and 37 s, mm |
| ---: | ---: | ---: | ---: |
| 1.0, arrest | 0.00 | −5.75 | 5.33 |
| 0.9 | 2.12 | −3.63 | 3.23 |
| 0.8 | 4.76 | −0.99 | 0.77 |
| 0.7 | 7.99 | +2.24 | 1.88 |

**Interpretation.** The observed front advanced approximately 4.75, 5.44 and 5.75 mm after 10, 20 and 30 seconds of withdrawal. An instantaneous stop fails even at the first reserved time. A finite reservoir can sustain motion without added water. The absolute mass and release law remain ambiguous. The replay checks that the old region, newly wetted region and unspent mobile pool sum to the initial water charge at all compared times and that the mobile pool stays nonnegative. The published study supports a post-withdrawal state in a reference model. It gives no measured transfer time or saturation threshold for Japanese art paper.

## 4. Retardation of a dissolved colourant

**Observation.** Venditti et al. printed fluorescein sodium salt (FSS, 0.025 wt%) on Mondi DNS HSI NF paper at 0.2 mm/s. Fig. 3 compares five photographed deposition rates from 6.75 to 108 µg/s. In Fig. 3f the FSS wet widths are open diamonds and the dye widths are green diamonds. The initial deposition width was estimated at 0.2 mm in a separate high-speed run. The paper also has rhodamine B squares. They are a different dye. [Venditti et al., Fig. 3 and experimental methods](https://doi.org/10.1021/acs.langmuir.1c01624) · [Institutional PDF](https://pure.tue.nl/ws/portalfiles/portal/190181256/acs.langmuir.1c01624.pdf)

**Extraction.** [venditti.csv](venditti.csv) records our centre clicks for the five captioned FSS rates. To reproduce the coordinates, render PDF page 5 with `pdftoppm -f 5 -l 5 -singlefile -r 170 -png venditti.pdf page`. In the 1477 × 1933 rendering take the rectangle (770, 1021) through (1325, 1265), with the right and bottom excluded, and magnify twofold. The CSV coordinates refer to that crop from its top-left. Log-axis ticks 0.1, 1 and 10 mm are at y = 439, 248 and 57, respectively. The captioned rates correspond to the five rightmost diamonds. The leftmost extra rate on the plot is excluded from both fit and score. Approximate click uncertainty of ±3 magnified pixels gives about ±4% in a width. The plotted error bars are larger than the click uncertainty in several cases. We have no raw replicate values for statistical significance.

**Model comparison.** Fit the lowest, middle and highest captioned rates. Reserve 13.5 and 54 µg/s. The common wet-width model W = k qᵇ fitted in log space yields k = 0.162 and b = 0.826 when widths are mm and q is µg/s. Compare a passive tracer of width W with a dye in instantaneous linear equilibrium with the paper. In a one-dimensional sharp-front approximation, the mobile fraction 1/R advances through the increase from initial to final width, giving C = 0.2 + (W − 0.2)/R. Least squares on training dye widths gives R = 7.27. This is an effective retardation factor. The comparison has no kinetic binding measurement.

| Reserved rate, µg/s | Observed wet / dye width, mm | Predicted wet width, mm | Passive dye error, mm | Partitioned dye error, mm |
| ---: | ---: | ---: | ---: | ---: |
| 13.5 | 1.32 / 0.36 | 1.39 | +1.02 | +0.00 |
| 54 | 4.10 / 0.72 | 4.36 | +3.64 | +0.05 |

**Interpretation.** On these two held-out rates, dye-width RMSE falls from 2.67 to 0.04 mm. Wet-width RMSE is 0.19 mm. These data require substantial separation and give a compact check for a transport solver. The partition factor absorbs effects of adsorption, wetting and measurement thresholds. An equilibrium model and finite-rate adsorption can produce similar terminal widths. The experiments involve dissolved FSS, so the factor cannot calibrate particulate soot.

The replay assigns known solution mass q/speed per unit written length to solvent and dye by the printed concentration. It integrates uniform transverse profiles, including both free and bound dye, to check separate budget closure. The widths supply no water-loss or binding measurement. The conservative profiles assume water is retained at comparison and omit evaporation. The measured widths alone cannot validate those budgets or the predicted concentration profiles.

At two new print speeds inside the original dose range, applying the Fig. 3 calibration to the independent operating settings in Fig. 4 gives 0.066 mm dye-width RMSE. Predicting equal dye and water widths gives 2.538 mm. Changing the rate and speed together while keeping the nominal line dose fixed also changes the widths measurably. [Speed sweep, data and replay](venditti-speed.md)

A pure-water experiment on the same paper grade gives seven width and centre-moisture pairs at known downstream positions, plus a centreline profile at one fixed dose. They test a finite-dose model's time scale as well as its maximum spread. [Murali water-line observations](venditti-dynamics.md) · [CPU comparison](../../../reference/cases/printing/printed-line.md)

## Source use

The Liu PDF carries Elsevier copyright. Kasetsirikul et al. publish under CC BY 4.0. The Venditti institutional record identifies CC BY-NC-ND for its PDF. This directory ships our numerical observations and analysis. To inspect the original figures, obtain the PDFs through the linked sources.
