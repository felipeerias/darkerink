# Water inventory in Murali’s published simulation map

At 0.2 mm/s and 1000 Hz, the simulated moisture map in Fig. 3.14a implies **about 7.9 mg of in-sheet water above the ambient baseline** across the full print. The authors measured a delivery rate of 26 µg/s, equivalent to **3.90 mg** during the 150 s print. The half-sheet shown in the plot contains about 3.96 mg. This comparison assumes the captioned run used the measured delivery rate, the stated 77 g/m² sheet mass and the mirror symmetry specified in Eq. 3.22. The plotted field gives a check on the reported width and dose. The experimental image does not enter the inventory estimate. [Numerical map and caption, Fig. 3.14a](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=63) · [Measured rate, §3.2.1](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=44) · [Sheet mass, Table 3.2](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=68)

## Reconstruction

The thesis PDF retains the original COMSOL raster used for the upper moisture panel. On PDF page 63 the third embedded image (zero-based index 002 in Poppler) shows `Time=150 s`, the scalar `Theta/theta_s`, a greyscale legend, a contour at $x=0.02$ m and a source-radius contour at $5\times10^{-4}$ m. The axis ticks carry the $10^{-3}$ m multiplier. Their scales are 0.03356 and 0.03365 mm/pixel along $x$ and $y$. The nozzle-to-contour distance of 20 mm independently identifies the longitudinal scale. The published panel labels the transverse axis in mm, with the grey field above $y=0$ and the temperature field below it. The native moisture image leaves the lower half white. The moisture boundary condition is explicitly symmetric at $y=0$. [Native map, Fig. 3.14a](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=63) · [Symmetry, Fig. 3.12 and Eq. 3.22](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=58)

The five labelled ticks from 0.2 to 1.0 kg/kg give 0.004474 kg/kg per greyscale level. The far-field background has level 3, corresponding to 0.074 kg/kg. Using $g$ for the pixel level and $b$ for the slope, the excess is $b(g-3)$. Subtracting the far field removes the absolute colour-bar intercept. The integration sums signed excess over the plotted half-sheet, uses the green channel to avoid counting the red contour as water, and multiplies by $2\,\Delta x\,\Delta y\,(77\;\mathrm{µg/mm^2})$. The upper and side edges of this area have returned to the dry background. The original figure is the only input to the extraction. [Extraction script](author_field_inventory.py)

| Reconstruction or control | Mass |
|---|---:|
| Half-field shown | 3.96 mg |
| Full mirrored field | 7.93 mg |
| Full field using contrast between the GAB ambient moisture (0.0708 kg/kg at 30% RH) and the source at $0.99\theta_{w,\max}$ to set the colour slope | 8.02 mg |
| Full field after rounding every signed excess down to a multiple of 0.2 kg/kg | 5.64 mg |
| Measured nozzle delivery over 150 s | 3.90 mg |
| Initial disk, upper bound using 0.5 mm radius and 94 µg/mm² capacity | 0.074 mg |

The round-down control intentionally discards moisture from every bin and includes the negative contribution of pixels below the background level. Its result still exceeds the delivered dose plus the initial disk. Near the $x=20$ mm contour, two unmarked sections give full widths at half local excess of 6.28 and 6.33 mm. The red diamond in Fig. 3.9a gives 6.67 mm at the same speed. Both figures place the authors’ simulated width near 6 mm, whereas the experimental marker gives 2.59 mm. The native map also gives about 255 µg/mm in those sections, compared with a deposited line load of 130 µg/mm. Longitudinal transport can change a single section’s inventory, which is why the full-area comparison matters. [Independent width extraction, Fig. 3.9a](../transport/venditti-dynamics.md#the-authors-simulated-water-widths)

The caption identifies Fig. 3.14c as a centreline section. At $x=20$ mm its 0.2 mm/s green curve reads about 0.77 kg/kg against the labelled vertical axis. Panel (a)’s native greyscale gives about 0.64 kg/kg of absolute moisture there. That roughly 20% difference between the plotted values limits the precision of comparisons across panels. The inventory above uses panel (a)’s own legend throughout. [Fig. 3.14a,c](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=63)

With the nominal supply and the entire initial disk counted, the inferred full field exceeds the available water by about 3.95 mg before accounting for net exchange with the air. Eq. 3.6 allows signed vapour exchange. An explanation relying solely on air exchange would require that much **net uptake**, despite evaporative cooling in the wet zone. The source uses a flux in one regime and a saturation constraint within an adjustable disk in the other. The numerical outputs and integrated source and air fluxes for this figure are unavailable here. The plot therefore leaves open which run settings, source normalization, or reporting conventions account for the discrepancy. A numerical reproduction can record the supplied mass on a full sheet and independently verify that a symmetry half-sheet receives half the full rate, including in the saturated-source regime. Agreement with the original simulation’s absolute widths alone would leave that mass check unresolved. [Water equation, Eq. 3.6](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=55) · [Source and initial conditions, Eqs. 3.23–3.27](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=58)

Run from the repository root with Poppler’s `pdfimages`, NumPy and Pillow installed. The script checks the thesis PDF’s SHA-256 before extracting.

```sh
python3 studies/reference/print-geometry/author_field_inventory.py murali-thesis.pdf
```
