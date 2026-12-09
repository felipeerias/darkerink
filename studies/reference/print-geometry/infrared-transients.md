# Infrared observations during line printing

Murali's measured cooling grows over the first 100 s of printing at 0.05 mm/s. At 300 Hz the maximum cooling grows from 0.48 K at 1 s to 5.24 K at 100 s and reaches 5.43 K at 600 s. At 500 Hz it grows from 0.66 to 6.05 K over the first 100 s and reaches 6.17 K at 600 s. The six observations at each frequency belong to one time history. The reference comparison designates 300 Hz as diagnostic and reserves the complete 500 Hz history for evaluation. This split applies to the transient IR comparison. Earlier water studies already used observations at both frequencies. [Cooling amplitude data](ir-cooling-history.csv) · [Murali, Fig. 3.11b](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=54)

## Experimental baseline and position of the minimum

Figure 3.10b shows absolute temperature along the centre of the 300 Hz print. Adding each profile minimum to the corresponding cooling amplitude in Fig. 3.11b gives **24.4500–24.4502 °C** at all six times. The two panels use the same minimum with an inferred experimental reference of **24.45 °C**. Score the anomaly once. The source simulation uses 298.15 K (25 °C) as its ambient boundary condition. Report the assumed model temperature and the observational baseline when comparing absolute temperatures. [Centreline fixture](ir-centerline-minima.csv) · [Murali, Figs. 3.10b–3.11b](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=53) · [Table 3.2](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=68)

| Time (s) | Minimum (°C) | Position behind nozzle (mm) | At nozzle (°C) |
|---:|---:|---:|---:|
| 1 | 23.98 | 6.46 | 24.63 |
| 10 | 22.66 | 6.46 | 24.65 |
| 50 | 20.38 | 6.46 | 24.40 |
| 100 | 19.21 | 8.69 | 24.31 |
| 300 | 19.38 | 10.03 and 14.50 | 24.53 |
| 600 | 19.02 | 10.03 | 24.18 |

At 300 s two distinct samples have the same minimum with warmer samples between them. The first and last minimum positions in the CSV designate the two actual samples in this case. At 1 s the printed length is only 0.05 mm, yet the weakest cooling trace places its lowest sample 6.46 mm behind the marked nozzle. The same sampled position persists at 10 and 50 s. Use the printed coordinates and preserve this discrepancy when testing a moving heat source. The paper supplies no independent IR-to-optical registration offset that would justify shifting the curves. Figure 3.10b's minima are along the centreline, while the authors define maximum cooling over the sheet. The 300 Hz arithmetic identifies a match for this series. [Murali, §3.3.1](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=50) · [Fig. 3.10](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=53)

## Reproducibility

Use the public thesis PDF with SHA-256 `40b03f07000d3cdf7a48cfde1215da12df840192ecff4f04c31b261e8b0e3c60`, Python and MuPDF's `mutool`. From this directory run the following commands. [Thesis PDF](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf) · [Extractor](extract_ir.py)

```sh
python3 extract_ir.py /path/to/thesis.pdf history | diff - ir-cooling-history.csv
python3 extract_ir.py /path/to/thesis.pdf minima | diff - ir-centerline-minima.csv
```

Fig. 3.11b uses the centres of six filled circles on each curve and the labelled logarithmic ticks at 1/100 s and 1/10 K. The marker centres and vertices of the lines connecting them agree within 0.0006 PDF points. Fig. 3.10b uses the measured traces, x ticks at 0/20 mm and temperature ticks at 17/20 °C. The nozzle temperature comes from linear interpolation between adjacent samples at their roughly 0.4465 mm spacing. The 154 open marker centres per trace reproduce the internal line vertices, including the coldest samples and the samples used for nozzle interpolation. Their discrepancies at those locations are below 0.0005 PDF points. Four decimals in the CSVs preserve the extraction. The publication supplies no per-time specimen scatter or position uncertainty. [Murali, Fig. 3.10–3.11](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=53)
