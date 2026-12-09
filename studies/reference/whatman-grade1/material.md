# Hydraulic measurements on Whatman Grade 1

Rath, Sathishkumar and Toley measured the volume fraction accessible to water in Grade 1 filter paper as **0.70** and estimated its saturated intrinsic permeability as **1.7 × 10⁻¹³ m²**. Their Table 1 gives van Genuchten parameters **n = 1.30, α = 1 and l = 0.03** for this material. They report using these values for the Grade 1 uptake calculation. The separate nitrocellulose example in supplementary Table S1 has different parameters. [Primary paper, pp. 8760–8764](https://doi.org/10.1021/acs.langmuir.8b01345) · [Author supplement](https://doi.org/10.1021/acs.langmuir.8b01345.s001)

## What the curves measure

The authors spun initially saturated paper at successive centrifuge speeds and weighed it. The resulting suction versus water content is a **drainage** curve. Its use for uptake assumes that wetting follows the same relation. Effective saturation is normalized by the difference between saturated and dry weights. The 2019 correction acknowledges Buser’s earlier development of the centrifugal method. [Rath et al., methods](https://doi.org/10.1021/acs.langmuir.8b01345) · [Correction](https://doi.org/10.1021/acs.langmuir.8b04243) · [Buser’s 2016 thesis](https://hdl.handle.net/1773/38064)

The saturated permeability estimate uses front travel over the first 1 cm, a full-saturation assumption and a driving suction derived from the retention readings. The authors calculated the **partial permeabilities** by converting suction to pore radius, summing contributions proportional to the fourth power of radius and normalizing at saturation. Both curves therefore share an experimental input. The black squares in Fig. S4C are retention measurements. The black squares in Fig. S5C are the reconstructed relative permeabilities, κ/κsat. Red denotes the authors’ fitted curves in both panels. [Main text, Eq. 4](https://doi.org/10.1021/acs.langmuir.8b01345) · [SI S1, Eqs. S6–S8, and Figs. S4C–S5C](https://doi.org/10.1021/acs.langmuir.8b01345.s001)

Equations 6–7 use m = 1 − 1/n, relative permeability Sˡ[1 − (1 − S¹ᐟᵐ)ᵐ]² and dimensionless suction αH. SI p. S6 gives H = ψ/(ρg). Table 1 gives no unit for α. Taking H in metres, ρ = 1000 kg/m³ and g = 9.80665 m/s² gives a pressure scale of 9.807 kPa. At S = 0.50 this reconstruction gives 95.1 kPa, within the cluster of black squares near 100 kPa in Fig. S4C. The permeability reconstruction gives κ/κsat ≈ 0.096 at S = 0.95, where the square in Fig. S5C gives about 0.260. [Table 1 and Eqs. 6–7](https://doi.org/10.1021/acs.langmuir.8b01345) · [Supplementary curves](https://doi.org/10.1021/acs.langmuir.8b01345.s001)

The horizontal strip model has a saturated edge at the water reservoir and sealed remaining edges. Equation 8 sets the initial suction to the mean of the pressure readings weighted by measured saturation. Equation 9 rescales numerical water content to (S − Sᵢ)/(1 − Sᵢ). Applying Eq. 8 to the 32 transcribed points gives **102.46 kPa** and Sᵢ = **0.4894** under the tabulated law. Unresolved markers and missing original spin counts affect this estimate. This finite starting value describes the authors’ computational protocol. The strip’s dry gravimetric weight defines zero in the experimental profiles. [Paper, Eqs. 8–9](https://doi.org/10.1021/acs.langmuir.8b01345)

## Digitisation

The supplement PDF has SHA-256 `1aea084fb938325e21f2b3615030bbc0c53a60db9a643e5d6343db6cfa6bbb46`. Its native Fig. S4 (PDF page 8) and Fig. S5 (page 9) are each stored as four adjacent horizontal raster strips. Reconstruct them in a temporary directory with Poppler and Pillow. The two CSVs use the coordinates of the resulting complete figures, measured from the upper left. [Supplemental PDF record](https://acs.figshare.com/articles/journal_contribution/Experimental_Measurement_of_Parameters_Governing_Flow_Rates_and_Partial_Saturation_in_Paper-Based_Microfluidic_Devices/6834392)

```sh
pdfimages -f 8 -l 9 -png rath-2018-si.pdf native
python3 - <<'PY'
from PIL import Image

for start, name in ((0, "pressure"), (4, "permeability")):
    strips = [Image.open(f"native-{i:03d}.png") for i in range(start, start + 4)]
    figure = Image.new("RGB", (strips[0].width, sum(strip.height for strip in strips)))
    y = 0
    for strip in strips:
        figure.paste(strip, (0, y))
        y += strip.height
    figure.save(f"{name}.png")
PY
```

| Panel | Saturation | Ordinate |
| --- | --- | --- |
| S4C (1869 × 527 px) | (x − 1353) / 476 | ψ in kPa = (413.8 − y) × 600 / 280.4 |
| S5C (1854 × 500 px) | (x − 1348.5) / 466 | κ/κsat = (395.5 − y) / 310 |

**Pressure.** The [pressure CSV](pressure.csv) records 32 recoverable marker centres in decreasing pressure order. The visible corners of a partly obscured square and the typical square width of 10–11 pixels guide its centre. Some wet-end markers overlap almost completely. The digitisation includes representative centres for distinguishable portions of the groups. Allow about ±1 pixel per axis for an isolated square and ±3 pixels (±0.0063 in S and ±6.4 kPa) for partly covered or merged marks. The last legible cluster gives S ≈ 0.990 at 3.85 kPa. The zero-suction condition at full saturation is a model endpoint. The observed dry tail contains saturation reversals, including 0.350 at 662 kPa and 0.343 at 460 kPa. Preserve these in the input record and declare any monotone interpolation in the replay. At high pressures or low saturations the plot provides no measurements beyond its last square. [Author supplement, Fig. S4C](https://doi.org/10.1021/acs.langmuir.8b01345.s001)

**Permeability.** Figure S5C uses a linear ordinate. The [permeability CSV](permeability.csv) distinguishes 3 resolved positive readings above S = 0.8 and 14 square centres visually indistinguishable from zero within about ±2 pixels (±0.0065 relative permeability). The latter entries give plotted coordinates with a `near_zero` flag. Treat these observations as censored when comparing with small positive permeabilities. At S ≈ 0.55 and 0.60 the red fit covers too much of the square for a reading. The nearly covered upper-right endpoint has κ/κsat = 1 by the definition of relative permeability. The experimental procedure estimates κsat separately. [Author supplement, Fig. S5C and SI S1](https://doi.org/10.1021/acs.langmuir.8b01345.s001)

The visible squares of Fig. S5C are spaced by **0.05** in saturation. SI S1 illustrates its pore-bundle calculation with **ten intervals of width 0.10**, using the midpoint radius within each interval and accumulating contributions up to its upper edge. The figure and this illustrative partition leave uncertainty about the exact discretisation and interpolation used by the authors. The power of four makes the last radius bins especially consequential. An implementation can compare its computed relative permeabilities with the three resolved squares at S ≈ 0.851, 0.900 and 0.951 before using it to predict uptake. [SI S1 and Fig. S5C](https://doi.org/10.1021/acs.langmuir.8b01345.s001)
