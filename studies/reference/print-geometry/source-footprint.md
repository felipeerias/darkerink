# Moisture peaks beneath the moving nozzle

At a fixed speed of 0.05 mm/s, Murali et al. observed a **fourfold increase in peak in-sheet moisture** between 30 and 500 Hz. Doubling the rate again left the peak at the same plotted value, although the downstream wet end advanced from 26.95 to 38.94 mm. A source rule can therefore be tested against two different quantities at the same five settings. One measures water concentration near impingement and the other measures how far water remains detectable. [Measured peaks](moisture-peaks.csv) · [Measured ends](wet-ends.csv) · [Original paper](https://doi.org/10.1016/j.ijheatmasstransfer.2021.121466)

| Drop frequency (Hz) | Measured peak excess moisture (kg/kg) | Authors’ simulated peak on the labelled axis (kg/kg) |
| ---: | ---: | ---: |
| 30 | 0.276 | 0.346 |
| 100 | 0.483 | 0.606 |
| 300 | 0.880 | 0.880 |
| 500 | 1.126 | 0.989 |
| 1000 | 1.126 | 1.055 |

Fig. 3.6a plots the maximum moisture above ambient at 600 s, when the printed length is 30 mm. Its labelled logarithmic axis is on the left. At the five overlapping rates the authors’ predictions have 0.094 kg/kg RMSE, alongside 7.83 mm RMSE for wet ends in Fig. 3.6b. The authors describe saturation near the impingement point at 500 and 1000 Hz, and incomplete saturation at the three lower frequencies. At 1000 Hz, changing the paper speed also changes this regime. Sections 3.3.1–3.3.2 report saturation below 0.5 mm/s and incomplete saturation above 0.5 mm/s. The reported optical peak, the imposed model moisture, and the separately weighed holding capacity have different measurement conventions. The fixture preserves the plotted excess moisture directly. [Thesis Figs. 3.5–3.6 and §§3.3.1–3.3.2](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=49) · [Optical calibration and capacity](../transport/venditti-dynamics.md)

## Where the water remains after 600 s

Figure 3.5a measures excess moisture along the centre of each 30 mm print. At 100 Hz the plotted value falls from 0.583 kg/kg beneath the nozzle to 0.377 at 2 mm and 0.069 at 4 mm. At 500 and 1000 Hz the paper still holds 0.325 and 0.777 kg/kg, respectively, 20 mm behind the nozzle. The 1000 Hz value at 20 mm matches the previously extracted Fig. 3.8a measurement at the same setting. Count it once when combining the speed and frequency sweeps. [Centreline measurements at fixed distances](longitudinal-moisture.csv) · [Thesis Fig. 3.5a](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=49) · [Speed-sweep comparison](../transport/venditti-dynamics-water.csv)

| Hz | Extracted stations | Range of those stations (mm) | Highest visible centreline sample, Fig. 3.5a (kg/kg) | Reported peak, Fig. 3.6a (kg/kg) |
| ---: | ---: | ---: | ---: | ---: |
| 30 | 3 | 0 to 0.50 | 0.212 | 0.276 |
| 100 | 11 | 0 to 4 | 0.660 | 0.483 |
| 300 | 17 | 0 to 15 | 0.908 | 0.880 |
| 500 | 20 | 0 to 25 | 1.208 | 1.126 |
| 1000 | 14 | 3.5 to 37.5 | 1.208 | 1.126 |

The centreline maxima in this table use the plotted sample vertices before resampling at fixed stations. The 100 Hz centreline reaches a value 0.177 kg/kg above the separate maximum reported in Fig. 3.6a. The source does not resolve the difference by giving replicate data or a reduction procedure linking the panels. The two sets of readings remain separate. The 30 Hz trace has its first sample at −0.002 mm and rises from 0.025 there to 0.176 kg/kg only 0.093 mm farther downstream. Consequently the exact registration of the nozzle matters even with adequate numerical resolution. A water-content match at one station cannot establish the shape of this short wet region.

The extraction uses centreline distances of 0–1 mm every 0.25 mm, then every 0.5 mm through 5 mm, then every 2.5 mm through 40 mm. Each saved value interpolates two successive vertices of the same coloured path within the moisture axes. Their separation must be at most 0.105 mm. The traces contain gaps, including at the highest moisture near the nozzle. For instance the 1000 Hz trace gives no bracketing samples at 0 mm and the 500 Hz trace gives none at 0.25 mm. Missing rows mean that the plot supplied insufficient support at that station. They carry no implied water value.

Some detached trace fragments far behind the nozzle remain visible, including at low dose. The fixture admits a connected path only when its peak reaches 0.2 kg/kg. Lower readings on that path are retained. This explicit selection gives a profile of the main wet region. The reported longitudinal wet end is a different observable defined by the authors using a 0.1 kg/kg crossing. Figure 3.5a's nominal near-nozzle and tail samples derive from a single trace at each frequency. The 65 reported values are spatially correlated and each frequency has a different coverage. Report errors by frequency when comparing a candidate water law.

## Moisture during the first seconds at 300 Hz

Fig. 3.10a gives the longitudinal centreline profiles at 1, 10, 50, 100, 300 and 600 s. The measured water content at the impingement point rises from 0.414 kg/kg at 1 s to 0.860 at 10 s. It ranges from 0.829 to 0.962 kg/kg at the four later times. The maximum value anywhere along each profile generally occurs at a slightly different position. The six centreline maxima and the six values at the nozzle are paired readings from the same six traces. At 600 s the profile maximum is 0.942 kg/kg and the separate frequency plot gives 0.880 at the same nominal setting. These panels leave the experimental repeatability at that setting unresolved. [Transient fixture](transient-peaks.csv) · [Thesis Fig. 3.10a](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=53)

The first second also gives a conditional area estimate. Assuming the measured per-drop mass at 1000 Hz applies at 300 Hz gives 7.8 µg of delivered water. If all that water is in the sheet, and the measured centreline peak of 0.420 kg/kg bounds the entire map, it occupies at least $7.8/(0.420\times77)=0.24$ mm², equivalent to a circular radius of 0.28 mm. An early surface pool or evaporative loss would reduce the water mass used in this estimate. Water can also reach beyond the deposition footprint during the first second. The estimate concerns **wet sheet area**.

## The radius in the published source condition

The methods report roughly 40 µm diameter droplets in flight and a weighed mass rate of 26 µg/s at 1000 Hz. In the numerical model, drops are delivered continuously to a circular region whose radius is $R_c$. For a moving sheet with an unsaturated impingement zone, a smoothed source fills the circle with flux normalized to the delivered mass rate. For saturated conditions, the paper holds the disk at $0.99\theta_{w,\max}$ and chooses $R_c$ to balance outward Darcy flow and evaporation against the input. That branch starts with the disk already wet. Implementing it in a mass audit requires recording its initial inventory. [Experimental setup, §3.2.1](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=45) · [Source equations 3.23–3.27](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=58)

The paper gives one numerical radius indirectly. At 500 Hz and 0.05 mm/s, §3.5.3 gives a crossing time $2R_c/U\approx10$ s, corresponding to **$R_c\approx0.25$ mm**. That is an inferred simulation setting. The spatial profiles and saturation regimes described above are the direct experimental comparisons. The source leaves open the numerical radius at the other settings and the function $U_c(f)$ selecting its two branches. [Thesis §3.5.3](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=63)

For a calculation in SI units, a full-disk boundary flux in kg/s is $\oint \mathbf J_{2D}\cdot\mathbf n\,dl$ with $\mathbf J_{2D}=\rho_w\int\mathbf v_{w,\parallel}\,dz$, reducing to $\rho_w t_p\mathbf v_{w,\parallel}$ under the authors’ thickness-uniform approximation. Eq. 3.25 prints $\rho_w\mathbf v$ inside a line integral. Substituting the three-dimensional Darcy velocity in m/s directly would leave units of kg/(m s). The depth integration is explicit in Eqs. 3.4–3.7. An implementation on a symmetry half-sheet must apply the same half/full convention to input, evaporation and boundary flux. Adding water to cells until they reach a target moisture is a distinct possible extension of the present finite-volume solver. Equivalence to the published outward-flux condition requires a mass-balance comparison. [Thesis §§3.4.1 and 3.4.4](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=55)

## Reproduction

Use the [TU/e thesis PDF](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf) with SHA-256 `40b03f07000d3cdf7a48cfde1215da12df840192ecff4f04c31b261e8b0e3c60`. The extractor uses MuPDF's vector paths on PDF pages 49, 50 and 53. Fig. 3.5a uses x ticks 159.53693 and 220.33457 pt for 0 and 20 mm, and y ticks 134.51079 and 92.49005 pt for 0 and 1 kg/kg. Independent interpolation from the marker centres was possible at 63 of 65 saved stations. Those readings agree with the connected-line extraction within 0.00008 kg/kg. At the two remaining 100 Hz stations the continuous source polyline provides the samples. The vertices of the lines joining the stars and diamonds give the marker centres in Fig. 3.6a. Plot coordinates for the labelled 1 and 0.5 kg/kg ticks are 334.21299 and 352.98890 pt from the top. The 10 and 100 Hz ticks are at 163.19576 and 263.11366 pt from the left. Fig. 3.10a has linear axes. The peak is the maximum on the centreline trace passing through the impingement point. The nozzle reading interpolates between the two adjacent data points bracketing that location, spaced about 0.09 mm apart. The four decimals retained in the CSVs allow reproducible comparisons. The camera calibration and specimen variations govern physical precision. [Extraction script](extract_peaks.py)

```sh
python3 studies/reference/print-geometry/extract_peaks.py --longitudinal murali-thesis.pdf > /tmp/murali-profile.csv
diff studies/reference/print-geometry/longitudinal-moisture.csv /tmp/murali-profile.csv
python3 studies/reference/print-geometry/extract_peaks.py murali-thesis.pdf > /tmp/murali-peaks.csv
diff studies/reference/print-geometry/moisture-peaks.csv /tmp/murali-peaks.csv
python3 studies/reference/print-geometry/extract_peaks.py --transient murali-thesis.pdf > /tmp/murali-transient-peaks.csv
diff studies/reference/print-geometry/transient-peaks.csv /tmp/murali-transient-peaks.csv
```
