# Red-dye concentration crossings in prewetted nitrocellulose

The feed in this experiment changes from water to red dye after the NC FF120HP strip has saturated. The initially dye-free water ahead of the advancing dye makes both the location and the width of the concentration change observable. [nc-red-crossings.csv](nc-red-crossings.csv) contains 15 locations at normalized concentrations 0.2, 0.5 and 0.8 read from the experimental markers in Rath and Toley, Figure S1A. The half-concentration location advances from 4.35 mm at 10 min to 24.50 mm at 60 min. At 30 min the transition between 0.8 and 0.2 spans about 3.34 mm. [Author preprint, v1, SI S1 and Fig. S1A](https://doi.org/10.26434/chemrxiv.12696545.v1)

The authors laminated one side of an 8 × 110 mm NC FF120HP strip, saturated it with water from a source well, and left it for 30 min in a chamber at relative humidity of at least 80%. They then added a 1:10 dilution of the stock dye to the well, imaged the strip every 10 s and processed the green camera channel for red dye in ImageJ. Each Figure S1A series represents a spatial optical profile at one time. The caption identifies dots as experiments and continuous lines as model predictions. SI S1 reports an effective red-dye diffusivity of (1.667 ± 0.76) × 10⁻¹⁰ m²/s across three measurements, obtained by fitting the profiles with both diffusion and advection. It gives only a common upper bound of 5 × 10⁻⁵ m/s for the fitted velocities of the three dyes. The authors attribute the flow tentatively to evaporation. Figure S1A gives no replicate profiles, uncertainty in optical concentration or per-crossing error bars. [Experimental protocol and reported fits, SI S1](https://doi.org/10.26434/chemrxiv.12696545.v1)

The columns give elapsed seconds, normalized optical concentration, crossing location in mm, the corresponding horizontal native pixel coordinate and an estimated reading uncertainty in pixels. This differs from the 520 nm absorbance measurement on recovered fluid in [Figure 3](observations.md). A score across levels and times from Figure S1A measures agreement with one published set of profiles. Using the authors' fitted diffusion coefficient carries information from this assay into the model.

## Reproduce the crossings

Use PDF page 28 of the pinned v1 preprint including its cover and supporting information, SHA-256 `9d6cd1e5a662ca5dedf2a189c5191762fd9a665c6cbcc04981bdb52bd1f7ae6e`. It contains one native 1722 × 1065 raster, object 200. [Archived v1 PDF](https://s3-eu-west-1.amazonaws.com/itempdf74155353254prod/12696545/Modelling-Guided_Design_of_Paper_Microfluidic_Networks___A_Case_Study_of_Sequential_Fluid_Delivery_v1.pdf)

```sh
pdfimages -f 28 -l 28 -png /tmp/rath-v1.pdf /tmp/rath-s1
```

Use native pixel coordinates from the upper left. In panel A the 0 and 4 cm ticks are at x ≈ 89.25 and 395.0. Convert the recorded abscissa with `x_mm = round(40 * (x_px - 89.25) / (395.0 - 89.25), 2)`. The zero and unit concentration ticks are at y ≈ 246.5 and 73.0, giving crossing rows near y = 212, 160 and 108 for 0.2, 0.5 and 0.8, respectively. At each row, locate the centres of the scatter symbols on the principal descending edge. Where the row falls between two markers, interpolate horizontally between their centres. Where markers coalesce, follow the middle of the marker band and its discernible symbols just above and below the row. Square or triangular shoulders and the thicker circles distinguish observations from nearby unbroken thin curves. For example, at 10 min the 0.2 crossing is around x = 130.5. The smooth black prediction at the same height passes near x = 125.5. Reading the line would shift this measurement by about 0.65 mm.

| Time (min) | Experimental marker | Retained concentrations |
| ---: | --- | --- |
| 10 | Black square | 0.2, 0.5 |
| 20 | Red circle | 0.2, 0.5 |
| 30 | Blue upward triangle | 0.2, 0.5, 0.8 |
| 40 | Teal downward triangle | 0.2, 0.5, 0.8 |
| 50 | Magenta leftward triangle | 0.2, 0.5, 0.8 |
| 60 | Olive rightward triangle | 0.5, 0.8 |

At 10 min the 0.8 crossing is obscured by other series and the thin black curve. At 20 min the inlet-side red markers oscillate through 0.8 with overlapping traces, giving several candidate locations. At 60 min the tail flattens around 0.2 and returns through that level downstream. These three combinations have no CSV row. The retained 2–2.5 px estimates correspond to roughly 0.26–0.33 mm of horizontal reading uncertainty. They describe raster and marker ambiguity. Several crossings within one optical profile share the same image, scaling and background fluctuations.
