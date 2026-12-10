# 11. Dry watercolour mixture spectra

On 348 previously excluded multi-paint swatches, the finite-layer model cut spectral RMSE from 0.1835 to 0.1093 reflectance units. Its 90th-percentile colour error was still 23.91 ΔE76. Keep both baselines for renderer evaluation. This experiment identifies an advantage for mixing absorption and scattering under the conditions of the swatch dataset. It leaves substantial error to explain.

## Measurements and split

Asadi Shahmirzadi, Babaei and Seidel deposited 0.05 mL samples on Hahnemühle Fine Art Archival Inkjet paper (280 g/m²) with a silicone brush. They weighed the tube paints and water, then measured dry reflectance at 31 wavelengths spanning 400–700 nm at 10 nm spacing with an X-Rite Color i7 (diffuse illumination, 8° observation, specular excluded). The archive includes the actual backing spectrum. The first recipe column is added water. Follow the archive README for the order of the nine paints. Row order pairs each recipe with its spectrum. Rectangle length varied with dilution and viscosity. Dry-layer thickness, pigment volume fractions and measurement repeats are unavailable. [Authors’ dataset and paper](https://www.azadehasadi.net/paintdatasets.html)

The split uses only the recipe columns. Every recipe with one nonzero tube fraction goes into calibration (49 rows across nine paints and their dilutions). Every recipe with two, three or four tube paints goes into evaluation, including all dilutions of each such combination. This tests generalisation to mixing known paints on the same substrate. There is no plot digitisation.

## Comparison

* **Linear reflectance.** For each tube, linearly interpolate its measured spectrum at the mixture’s total tube-paint fraction, using bare paper at zero. Average these spectra by each tube’s share of the paint. The baseline exactly interpolates the calibration swatches.
* **Finite Kubelka–Munk layer.** Fit nonnegative effective absorption and scattering optical depths to the single-paint dilution series, independently at each band (two unknowns, five or six measurements). In a mixture, sum each optical depth weighted by the corresponding wet tube mass fraction. Evaluate the finite layer over the measured paper. The calculation assumes areal pigment loading scales with tube fraction. The fitted values combine thickness, composition and optical properties. Measuring layer thickness or reflectance on a second backing would constrain them further. [Finite-layer equations and weight-fraction mixture rule](https://doi.org/10.1186/s40494-018-0181-6)

| Model and sample | Spectral RMSE | Mean signed reflectance error | Mean signed L* error | Mean ΔE76 | 90th-percentile ΔE76 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Linear, 348 mixtures | 0.1835 | +0.1138 | +9.43 | 21.25 | 41.69 |
| Finite layer, 348 mixtures | 0.1093 | +0.0164 | +0.91 | 11.41 | 23.91 |
| Finite layer, 256 two-tube mixtures | 0.1117 | +0.0115 | +0.73 | 12.20 | 27.36 |
| Finite layer, 77 three-tube mixtures | 0.1074 | +0.0308 | +1.62 | 9.23 | 14.46 |
| Finite layer, 15 four-tube mixtures | 0.0698 | +0.0261 | +0.42 | 9.29 | 16.07 |

![Mixture colour errors compared swatch by swatch, with wavelength-dependent mean reflectance error](mixture-errors.png)

Points below the diagonal have smaller colour error with the finite layer. Some recipes above the diagonal still favour the linear mix. Add `--plot mixture-errors.png` to the replay command to regenerate the figure with Matplotlib.

Signed errors are prediction minus observation. RMSE pools all bands and swatches. ΔE76 is Euclidean distance in CIELAB per swatch. We use D65 and the CIE 1931 2° observer, with 10 nm rectangular quadrature restricted to the measured range. A perfect diffuser on the same grid defines white. The paper’s PCA compression metric answers a different question. The averages above describe these particular recipes. The authors give no specimen variance per recipe from which to derive physical acceptance tolerances. [CIE observer](https://doi.org/10.25039/CIE.DS.xvudnb9b) · [CIE D65](https://doi.org/10.25039/CIE.DS.hjfjmt59)

## Replay

Run from this directory with Python 3, NumPy and SciPy. The project supplies the analysis. The third-party originals stay at their publishers. The script pins all three downloads by SHA-256, reads the archive directly and checks the bare-paper, purely absorbing layer and white-point limits.

```sh
curl -fL https://www.azadehasadi.net/publication_files/spectralDatasets.zip -o /tmp/asadi-swatches.zip
curl -fL https://files.cie.co.at/Publications-datasets/CIE_xyz_1931_2deg.csv -o /tmp/cie-observer.csv
curl -fL https://files.cie.co.at/Publications-datasets/CIE_std_illum_D65.csv -o /tmp/cie-d65.csv
python3 replay.py /tmp/asadi-swatches.zip /tmp/cie-observer.csv /tmp/cie-d65.csv
```
