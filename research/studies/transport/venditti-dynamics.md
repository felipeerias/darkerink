# Time-specific water profiles on the Mondi printing paper

Murali et al. printed ultrapure water onto the same Mondi DNS HSI NF paper used in Venditti et al.’s fluorescein experiments. They measured the water distribution by transmitted light calibrated against added water mass. This gives two observables for a finite-dose calculation at a known position in the print. One is the transverse full width at half maximum (FWHM) of excess moisture inside the sheet. The other is the local water content at the centre of that transverse section. [Water-line experiment](https://doi.org/10.1016/j.ijheatmasstransfer.2021.121466) · [First author’s thesis, Ch. 3, Figs. 3.8a and 3.9a, printed p. 43](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=52) · [Dye-line experiment](https://doi.org/10.1021/acs.langmuir.1c01624)

## Observations and timing

The same nozzle deposited 26 µg/s of water at 1000 Hz as the substrate translated. For each speed, the authors imaged a 30 mm printed line and reported the transverse width 20 mm downstream of the jet. A section of sheet at that location passed beneath the jet $20/U$ seconds before imaging, with $U$ in mm/s. The nominal deposited dose per unit length is $26/U$ µg/mm. A one-dimensional transverse replay treats each section as aging independently after deposition. In the moving sheet, liquid can also flow along the line. The experiments place the sheet 12 mm above the light source, compared with roughly 6 mm above the support in the dye experiment. [Murali, §§3.2.1 and 3.3.2](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=44) · [Venditti et al., methods and Figs. 3–4](https://doi.org/10.1021/acs.langmuir.1c01624)

| Speed (mm/s) | Nominal age (s) | Water load (µg/mm) | Water FWHM (mm) | Centre excess water (kg/kg) |
| ---: | ---: | ---: | ---: | ---: |
| 0.05 | 400 | 520 | 5.802 | 0.777 |
| 0.1 | 200 | 260 | 3.425 | 0.616 |
| 0.2 | 100 | 130 | 2.586 | 0.629 |
| 0.5 | 40 | 52 | 0.979 | 0.432 |
| 1 | 20 | 26 | 0.699 | 0.311 |
| 2 | 10 | 13 | 0.350 | 0.221 |
| 5 | 4 | 5.2 | 0.070 | 0.139 |

The centre value is $\theta_w-\theta_{amb}$ in kg of added water per kg of ambient-equilibrated sheet. Multiply by 77 µg/mm² to recover excess water per area, or by $77/94$ to compare with the fraction of accessible water capacity. For the FWHM, apply the half-peak threshold to the in-sheet excess moisture profile at the observation time. The paper's optics measure the distribution within the sheet. At 2 and 5 mm/s the nominal load falls below the 18.8 µg/mm needed to fill a 0.2 mm footprint through its thickness. The fastest measurement has a plotted width of 0.070 mm and a low centre signal. Both observations deserve separate reporting when testing a thickness-averaged model. [Seven paired observations](venditti-dynamics-water.csv)

Changing speed changes dose and age together. To distinguish the progression along a single print, the second fixture samples the measured 0.2 mm/s centreline at five downstream positions. At a constant nominal 130 µg/mm, centre moisture declines from 1.198 kg/kg at 5 mm to 0.441 kg/kg at 25 mm. Those locations correspond to nominal ages of 25 and 125 s. The reading at 20 mm is the same measurement in both fixtures. Readings from the same optical map describe a spatial profile and share calibration and substrate conditions. [Within-line measurements](venditti-dynamics-profile.csv)

## The authors’ simulated water widths

Fig. 3.9a compares the same seven 1000 Hz experiments with water widths from the authors’ coupled Darcy and thermal calculation using a 10 mm convection length. The open red diamonds are simulated FWHM values 20 mm behind the nozzle, after 30 mm of printing. Comparing their absolute values adds information to the similar dependence on speed discussed in §3.5.2. At 0.05, 0.2 and 1 mm/s, for example, the authors predict **17.833, 6.667 and 1.733 mm** against the measured **5.802, 2.586 and 0.699 mm**. The resulting 7.359 mm RMSE gives a direct comparison on the three speeds reserved in our timed benchmark. Those speeds share the earlier paper’s material and parameter choices. Its methods give no independent fit split for the red diamonds. [Authors’ simulated FWHM at all seven speeds](venditti-dynamics-author-width.csv) · [Measured widths](venditti-dynamics-water.csv) · [Fig. 3.9a](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=52)

## Capacity, drying and surface liquid

A submerged sheet initially held excess water on its surface. Murali et al. removed that excess until the surface was free of puddles by microscopy, enclosed the sample to prevent evaporation, and weighed it. The reference mass of 77 g/m² describes the same paper equilibrated at about 30% relative humidity. Its added water capacity is approximately 94 g/m², which includes water in the voids and in the fibres. Using 94 µg/mm² as a lumped capacity above ambient directly matches the weighing convention. Venditti et al.’s numerical examples assume a dimensionless capacity of 1.5, a 1 mm half-width and an initial moisture content of 98% of model capacity. For the actual line experiments their estimated full deposition width was 0.2 mm. Fig. 5 of the dye paper contains modelled time histories. The source’s water fluxes, representative evaporation coefficients and dye reaction rates do not supply time-resolved experimental mass balances for our lines. [Murali, §§3.2.2–3.2.3](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=46) · [Venditti et al., Table 1 and Figs. 3–5](https://doi.org/10.1021/acs.langmuir.1c01624)

A comparison with reflected-light measurements helps interpret a numerical surface pool. In a related experiment on the calendered CF paper using sodium dodecyl sulfate at ten times its critical micelle concentration, the same group photographed the moving print at 0.05 mm/s after about 150 s. They found visible pools at 52, 78 and 104 µg/s. They reported no visible pool at 26 µg/s, despite a nominal 520 µg/mm load. Liquid can redistribute during nozzle passage, and snapshots leave the early pool lifetime unresolved. Those photographs constrain how a persistent pool should be interpreted on that surfactant-treated system. The lifetime and width of a fluorescein pool on NF paper remain unmeasured. [Murali, Fig. 4.4 and §4.2.5](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=77) · [Venditti et al., §2.5 and Supporting Information S2](https://doi.org/10.1016/j.colsurfa.2021.127832)

## Reproduction and uncertainty

The source for the digitization is PDF page 52 of the TU/e thesis, SHA-256 `40b03f07000d3cdf7a48cfde1215da12df840192ecff4f04c31b261e8b0e3c60`. The extractor reads the vector artwork with MuPDF 1.23.10. In Fig. 3.9a it finds the geometric centres of the seven blue experimental stars and converts their ordinate using the 1 and 100 mm ticks of the log axis. For the authors’ numerical results it takes the mean of each red diamond’s four corners and matches the nominal speeds on the same axes. The 5 mm/s symbol lies at page abscissa 348.35 pt. The nearby legend diamond at 348.49 pt falls outside the 0.1 pt speed-matching window. A change of 0.1 pt in an ordinate changes the inferred width by about 1.8% on the logarithmic axis. This scale illustrates coordinate sensitivity. The vector extraction and its stored four decimal places do not establish the physical precision of either series. In Fig. 3.8a, all seven curves are experimental centreline traces. The extractor linearly interpolates adjacent circular sample centres, converting the vertical coordinate with the 0 and 1 kg/kg ticks. Both fixtures use the plotted measurements, without smoothing. [Extractor](venditti-dynamics-extract.py)

```sh
python3 research/studies/transport/venditti-dynamics-extract.py murali-thesis.pdf > /tmp/water-widths.csv
diff research/studies/transport/venditti-dynamics-water.csv /tmp/water-widths.csv
python3 research/studies/transport/venditti-dynamics-extract.py --author-widths murali-thesis.pdf > /tmp/murali-author-widths.csv
diff research/studies/transport/venditti-dynamics-author-width.csv /tmp/murali-author-widths.csv
python3 research/studies/transport/venditti-dynamics-extract.py --profile murali-thesis.pdf > /tmp/water-centre.csv
diff research/studies/transport/venditti-dynamics-profile.csv /tmp/water-centre.csv
```

Repeatable vector coordinates do not give experimental precision. For example, shifting the 0.2 mm/s measurement from 20 mm to 19.75 or 20.25 mm gives 0.646 and 0.563 kg/kg, respectively, bracketing the central reading of 0.629. Local heterogeneity, moisture calibration, optical detection and print-to-print variation contribute to measurement uncertainty. The figures do not provide a replicate uncertainty for each extracted point. The width and centre measures together constrain drying and redistribution, but do not independently determine the total water evaporated.


## Temperature at the same position

The centreline temperature in Fig. 3.8b measures $T-T_{amb}$ on the same 30 mm prints. At 20 mm downstream the cooling magnitude runs from 5.60 K at 0.05 mm/s to 1.24 K at 5 mm/s. Five readings along the 0.2 mm/s profile join directly to the optical readings above. The 20 mm reading belongs to both views, giving eleven distinct positions and speeds overall. The observed variation across a single wet line provides a test for a heat model even when the moisture field is prescribed. [Eleven infrared readings, positive for cooling](venditti-dynamics-cooling.csv) · [Thermal comparison](../../../reference/cases/printing/print-mechanisms.md)

The extractor uses the seven experimental stroked polylines in panel (b). The 0.5 mm/s trace has an orange stroke. The zero and −6 K ticks lie at page ordinates 153.21779 and 194.40705 points. The horizontal axis is shared with the moisture panel. For each requested position, interpolate only across an uninterrupted segment under 1.5 points long. The thermal trace has different spatial sampling from the optical markers. Repeat the extraction using the same thesis PDF as above.

```sh
python3 research/studies/transport/venditti-dynamics-extract.py --cooling murali-thesis.pdf > /tmp/murali-cooling.csv
diff research/studies/transport/venditti-dynamics-cooling.csv /tmp/murali-cooling.csv
```
