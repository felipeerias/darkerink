# Paired water and red-dye measurements on two porous strips

[fig3.csv](fig3.csv) contains two measurements from the same nominal 10 mm section at each sampling time. The black triangles in Rath and Toley's Figure 3 report effective saturation, the water-filled fraction of pore space. The red squares report normalized intrinsic concentration, the amount of dye per volume of recovered liquid relative to the feed concentration. Both are dimensionless. Figure 3A uses GE Whatman NC FF120HP nitrocellulose at 300, 600 and 900 s. Figure 3B uses GF/DVA glass fibre at 60, 90 and 120 s. The caption gives three replicates and defines the error bars as standard deviations. [Author preprint, v1, Fig. 3, SI S5–S6](https://doi.org/10.26434/chemrxiv.12696545.v1) · [Published article](https://doi.org/10.1021/acssensors.0c01840)

The authors fed red food dye from one end of a strip, removed the reservoir liquid at the prescribed time and immediately cut 1 cm sections. They weighed the liquid extracted by centrifugation and measured its absorbance at 520 nm against a calibration curve. The methods specify a 100 × 8 mm NC strip. Figure 3B extends to the same 100 mm and the caption specifies 1 cm cuts for both materials. The paper gives 1 mol/m³ as the model inlet concentration. Its experimental panel reports relative concentrations. Neither the exact identity of the dye nor the minimum recoverable volume per cut is given. [Experimental section, Fig. 3 and SI S5–S6](https://doi.org/10.26434/chemrxiv.12696545.v1)

| CSV field | Meaning |
| --- | --- |
| material, time_s | Specimen identifier and elapsed seconds from introduction of dye solution |
| x_left_mm, x_right_mm | Nominal section limits measured from the source end |
| saturation_fraction | Effective saturation read from the experimental triangle |
| concentration_ratio | Experimental intrinsic concentration divided by the feed concentration, for sections with a wet-branch square |
| concentration_status | `wet_measurement` for a square on the wet branch or `dry_plot_zero` for a square in the near-zero group beyond that branch |
| saturation_y_px, concentration_y_px | Marker ordinates in the full native raster, increasing downwards, including the near-zero red squares |

The 60 cuts give 59 readable saturation markers. The triangle at NC 600 s, 80–90 mm, cannot be located independently beneath the red square and model lines. Its saturation fields are empty. The 46 wet-branch dye values include readings above one. The other 14 squares lie near the concentration-axis baseline. The authors explicitly assign zero concentration where no fluid exists. An intrinsic concentration cannot be measured in a section that yields no liquid. We keep the pixel ordinates of these baseline squares and leave their concentration values empty. The publication gives no section-by-section recovery or assay detection limits that would distinguish missing liquid from a measured dilute extract. [Fig. 3 and discussion](https://doi.org/10.26434/chemrxiv.12696545.v1)

The wet/dry reading comes from the red markers. For example, the 80–90 mm section on GF/DVA at 120 s has a wet ratio of 0.968 and a saturation reading of −0.037. Preserving both captures disagreement between the measurements near the front. For a numerical replay, compare the water field after averaging over each cut. The corresponding dye observable is the dye mass in the cut divided by its water volume and then by the inlet concentration, assuming representative recovery. Adjacent cuts come from common strips, and separate strips were sacrificed at different times. The three time points therefore describe temporal transfer within a material. The averages and their product cannot recover the per-replicate water–dye covariance.

## Reproduce the marker readings

Use the preprint PDF including its cover and supplement, SHA-256 `9d6cd1e5a662ca5dedf2a189c5191762fd9a665c6cbcc04981bdb52bd1f7ae6e`. PDF page 15 contains one native 1356 × 1515 raster, object 169. Extract it with Poppler. [Archived v1 PDF](https://s3-eu-west-1.amazonaws.com/itempdf74155353254prod/12696545/Modelling-Guided_Design_of_Paper_Microfluidic_Networks___A_Case_Study_of_Sequential_Fluid_Delivery_v1.pdf)

```sh
pdfimages -f 15 -l 15 -png /tmp/rath-v1.pdf /tmp/rath-fig3
```

Count pixels from the upper left, starting at zero. The 0 and 1 ticks on the left saturation and right concentration axes align within a pixel in each panel. Convert each retained ordinate with `round((zero_y - marker_y_px) / (zero_y - one_y), 3)`. For partially covered triangles, use the exposed base or flank and nearby unobstructed triangles of the same size. The scatter markers for the two quantities are horizontally offset by roughly three pixels. The figure caption assigns both to the same cut.

| Material | Time (s) | Approx. x of first black / red marker (px) | Zero y (px) | One y (px) |
| --- | ---: | ---: | ---: | ---: |
| NC FF120 | 300 | 114 / 111 | 299.25 | 122.00 |
| NC FF120 | 600 | 567 / 564 | 299.25 | 122.00 |
| NC FF120 | 900 | 1019 / 1016 | 299.25 | 122.00 |
| GF/DVA | 60 | 110 / 108 | 675.25 | 497.75 |
| GF/DVA | 90 | 578 / 575 | 671.50 | 494.00 |
| GF/DVA | 120 | 1023 / 1020 | 671.50 | 493.75 |

Move about 25.1 px right for each following cut. The plotted continuous saturation and concentration curves are the authors' COMSOL results. Marker centres can generally be read to about ±2 px (±0.011 on either ordinate), or ±3 px for partly covered symbols. These are digitization estimates. Experimental variation can be much larger. For example the NC 900 s saturation bar at 80–90 mm spans y ≈ 151–212, giving SD ≈ 0.17. The table contains marker readings only. Per-replicate observations and errors in cut length are unavailable. [Fig. 3 caption](https://doi.org/10.26434/chemrxiv.12696545.v1)
