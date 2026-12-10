# How far water travels along a printed line

A stationary nozzle delivered pure water to moving Mondi DNS HSI NF paper. In the nozzle frame, fresh paper arrives from negative $x$ and carries the deposited liquid towards positive $x$. At 1000 Hz and 0.05 mm/s, the nozzle travelled 30 mm relative to the paper in 600 s. The measured wet end was **38.94 mm**. At 300 Hz, the wet end grew from 13.02 to just 13.38 mm between 300 and 600 s, while the printed length grew from 15 to 30 mm. Together these observations constrain longitudinal spreading and local drying. They cannot identify how much of the centre-moisture discrepancy at 20 mm is due to either process. [Murali et al., primary experiment](https://doi.org/10.1016/j.ijheatmasstransfer.2021.121466) · [Experimental figures and threshold, thesis §§3.3.1–3.3.3](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=49)

## What was measured

- In Figs. 3.6b and 3.11a, the wet end is the downstream position where the **centreline excess moisture** falls to 0.1 kg of water per kg of paper above ambient. At 77 g/m² sheet mass that corresponds to 7.7 µg/mm². The two panels give 17 readings at 15 distinct settings. Fig. 3.6b contains five experimental blue stars. Both coloured series in Fig. 3.11a are experimental. At 600 s and 300/500 Hz the figures report 15.81/26.95 mm and 13.38/25.57 mm respectively. The differences of 2.43 and 1.38 mm provide a comparison at matching nominal settings. The paper does not identify these as replicate pairs or give an uncertainty distribution. [Wet ends by panel](wet-ends.csv) · [Fig. 3.6](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=50) · [Fig. 3.11](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=54)
- Fig. 3.8a provides additional speed coverage at 1000 Hz and a 30 mm print length. For each curve the fixture reports the leftmost and rightmost visible sample with at least **0.2 kg/kg** excess. Using a higher threshold avoids classifying isolated 0.10-level points at the dry end. Curves overlap or terminate, including in the nozzle region. Treat each coordinate as a point the model should wet to at least that level. The actual footprint can extend farther in either direction. In particular, the two visible high-speed points at 7.45 and 7.72 mm give little information on the ends at 5 mm/s. [Visible wet points](visible-bounds.csv) · [Fig. 3.8a](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=52)
- The authors calibrated transmission against residual water mass on a separately wetted sheet. The calibration is indexed by mass, without elapsed drying times. The printed Fig. 3.7 maps are annotated, cropped raster panels. They lack a tabulated transverse profile, a per-panel pixel-to-mm scale and a raw-intensity registration. The 0.2 mm/s map is also absent from that figure. Computing absolute retained mass from those images would require establishing both the spatial and intensity mappings against independent anchors. Peak and FWHM alone leave the integral undetermined. [Calibration, Fig. 3.3](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=47) · [Transmission maps, Fig. 3.7](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=51)

## A geometric test of independent transverse sections

For sections receiving liquid only while under a nozzle of longitudinal half-width $R$, all excess water must remain between $-R$ and $Ut+R$. Transverse spreading, evaporation and fibre exchange can reduce the detectable region within this interval. All have zero supply to an untouched section outside it. At an assumed $R=0.1$ mm, 10 of 15 distinct wet ends exceed the far bound. The largest overrun is 8.84 mm. Even $R=0.5$ mm leaves nine violations. The pure-water study reports an airborne drop diameter near 0.04 mm. Its instantaneous impact footprint was not measured. The 0.2 mm full width used in the dye-line study provides a nominal scale for the sensitivity. [Experimental setup](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=44) · [Published dye-line footprint and finite-source calculation](../../../reference/cases/printing/printed-line.md)

At 0.2 mm/s the profile has water above **0.2 kg/kg** at $x=-1.19$ mm upstream and $x=32.84$ mm downstream. At 0.05 mm/s those locations reach $-1.54$ and $38.48$ mm. Longitudinal flow during this print is large enough to invalidate an independently aging transverse section for these observables. Its influence on the centre of the line requires an actual two-dimensional mass balance. [Speed sweep](visible-bounds.csv)

## A moving source in two dimensions

The diagnostic deposits a circular Gaussian at rate $q$. A parcel deposited $a$ seconds ago now has centre $Ua$, variance $v(a)=\sigma_0^2+2Da$ per axis and retained mass fraction $\exp(-ka)$. The deposition FWHM is 0.2 mm along each axis, with $\sigma_0=\mathrm{FWHM}/\sqrt{8\ln 2}$. The mass flow of 26 µg/s at 1000 Hz was weighed. At the other frequencies the replay assumes the same 0.026 µg per drop. With distance in mm and time in s, the predicted sheet water in µg/mm² is

$$
W(x,y,t)=\int_0^t \frac{q e^{-ka}}{2\pi v(a)}
\exp\!\left[-\frac{(x-Ua)^2+y^2}{2v(a)}\right]\,da.
$$

The kernel conserves the surviving water mass on an infinite sheet. The calculation evaluates the 2D density, divides by the sheet mass per area, and locates the outermost centreline threshold crossings. A profile below the threshold has no detected end and scores zero length. The model assigns all applied water to one Gaussian field, which can exceed the paper's measured 94 µg/mm² holding capacity. A separately tracked surface pool and an occupancy-dependent in-paper flux would be needed to interpret those overloaded regions physically. Gaussian deposition also has infinite mathematical support, so the finite-$R$ argument above applies to the distinct bounded-footprint slice model. [Implementation](replay.py)

Only the 300 Hz readings at 10, 50 and 100 s set $D$. The default $k=0.000198$ s⁻¹ comes from the earlier width calibration. The other 12 distinct conditions test transfer. The two extra readings from the fixed-time sweep are reported separately. Conditions on the same curves share the experimental setup and calibration. [Earlier timing fit](../../../reference/cases/printing/printed-line.md) · [Complete source rows](wet-ends.csv)

| Choice | Fitted $D$ (mm²/s) | Fit RMSE (mm) | Reserved RMSE (mm) |
| --- | ---: | ---: | ---: |
| Width-derived clock, 0.2 mm footprint | 0.01426 | 0.462 | 5.625 |
| Same clock, 0.1 mm footprint | 0.01433 | 0.463 | 5.616 |
| Same clock, 0.4 mm footprint | 0.01398 | 0.458 | 5.659 |
| Zero loss, 0.2 mm footprint | 0.01456 | 0.450 | 5.848 |
| Centre-derived clock, $k=0.00220$ s⁻¹ | 0.01149 | 0.574 | 3.661 |

At 300 Hz the default fit predicts 15.79 and 29.33 mm at 300 and 600 s. At 1000 Hz and 600 s it predicts 33.74 mm against the measured 38.94 mm. It overestimates peak sheet capacity on 9 of the 12 reserved settings. At 0.2 mm/s its 0.2 kg/kg interval is $[-0.26,29.34]$ mm, shorter on both sides than the measured visible range. With the faster centre-derived clock the terminal prediction moves to 21.33 mm at 300 Hz and 30.36 mm at 1000 Hz. A single constant isotropic coefficient and the transferred linear loss clock do not reproduce both the late plateau and the strong overrun. This case supports testing a capacity-limited moving-source model against upstream water, terminal wet length and previously measured transverse width and centre moisture together. [Paired width and centre observations](../transport/venditti-dynamics.md)

At the original observation section 20 mm behind the nozzle, the same 2D solution now **underestimates centre moisture and overestimates transverse width at all seven speeds**. At 0.2 mm/s it gives 0.390 kg/kg and 3.98 mm, against 0.629 kg/kg and 2.59 mm measured. On the three previous reserved speeds above the through-thickness load estimate (0.05, 0.2 and 1 mm/s), its centre and width RMSEs are 0.161 kg/kg and 1.593 mm. The earlier mobile-pool section gave 0.392 kg/kg and 0.445 mm on those same speeds. Both transport geometry and the constitutive law changed between models, so the difference cannot be attributed to longitudinal exchange alone. [Transverse reference data](../transport/venditti-dynamics-water.csv) · [Earlier section-only replay](../../../reference/cases/printing/printed-line.md)

![Measured and predicted downstream wet end with changing elapsed time and drop rate. Filled markers set the diffusion coefficient.](wet-ends.png)

## The authors’ own two-dimensional simulation

The red diamonds in Fig. 3.6b give the authors’ computed downstream wet ends for the same 0.05 mm/s, 600 s print. Five of the eight diamonds coincide with experimental frequencies. The remaining simulations at 10, 20 and 50 Hz are preserved in a separate file and excluded from scoring. Each comparison below uses the blue experimental marker from the same panel. [Source simulation output](author-simulation.csv) · [Observed wet ends](wet-ends.csv) · [Fig. 3.6b](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=50)

| Frequency (Hz) | Measured (mm) | Authors’ simulation (mm) | Simulation minus measured (mm) |
| ---: | ---: | ---: | ---: |
| 30 | 0.60 | 3.89 | +3.29 |
| 100 | 4.31 | 14.88 | +10.57 |
| 300 | 15.81 | 28.75 | +12.94 |
| 500 | 26.95 | 30.75 | +3.80 |
| 1000 | 38.94 | 37.50 | −1.44 |

The five-point RMSE is 7.83 mm and the mean absolute error is 6.41 mm. The published model captures most of the 1000 Hz overrun and gives shorter wet lengths at lower loads. Its largest absolute error occurs at 300 Hz. The authors describe the frequency dependence as displaced along the frequency axis by about a factor of three. We score the frequencies as printed. [Authors’ comparison, §3.5.1](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=61)

The source couples in-plane Darcy transport to heat transfer and a vapour-concentration-driven evaporative flux. In the unsaturated deposition regime, the authors normalize a smoothed circular source so that integrated input equals the droplet mass times frequency. In the saturated regime, they hold a disk at 99% of maximum moisture and adjust its radius so that outward Darcy flow balances droplet input less evaporation within the disk. They initialize the saturated case with the wet disk already present. The transition depends on paper speed and drop frequency. The source identifies the van Genuchten pressure scale, saturated permeability and the two shape exponents as fit parameters. The comparison is therefore with a published calibrated model. The chapter does not specify a held-out split for the red diamonds. [Hydraulic law, §3.4.1](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=56) · [Source conditions, §3.4.4](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=58)

The same prints have measured peak moisture near the nozzle and six time-resolved centreline profiles at 300 Hz. They provide an independent way to set a source radius and score its downstream consequences. [Peak and footprint evidence](source-footprint.md) · [Finite-dose source comparison](../../../reference/cases/printing/deposition-contact.md)

The complete moving-print comparison also uses 65 centreline readings across the five frequencies. A separate reconstruction integrates the water in one of the authors’ simulated maps and compares it with the nominal nozzle dose. [Longitudinal measurements](longitudinal-moisture.csv) · [Published map inventory](author-field-inventory.md) · [Hydraulic reference results](../../../reference/cases/printing/hydraulic-prints.md)

## Reproduction

The extraction uses MuPDF vector paths from PDF pages 50, 52 and 54 of the author's thesis, SHA-256 `40b03f07000d3cdf7a48cfde1215da12df840192ecff4f04c31b261e8b0e3c60`. Each marker centre is read in PDF coordinates using the panel's axis ticks. The recorded decimals preserve the extraction. Experimental precision is limited by optical calibration, the heterogeneous sheet and the threshold definition. [Extraction code](extract.py) · [Thesis](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf)

```sh
python3 research/studies/print-geometry/extract.py murali-thesis.pdf > /tmp/murali-ends.csv
diff research/studies/print-geometry/wet-ends.csv /tmp/murali-ends.csv
python3 research/studies/print-geometry/extract.py --bounds murali-thesis.pdf > /tmp/murali-bounds.csv
diff research/studies/print-geometry/visible-bounds.csv /tmp/murali-bounds.csv
python3 research/studies/print-geometry/extract.py --author-simulation murali-thesis.pdf > /tmp/murali-model.csv
diff research/studies/print-geometry/author-simulation.csv /tmp/murali-model.csv
python3 research/studies/print-geometry/replay.py --plot /tmp/murali-wet-ends.png
python3 research/studies/print-geometry/replay.py --loss .00220
python3 -m unittest discover -s research/studies/print-geometry -p test_geometry.py
```

The tests exercise analytic stationary and translating-source limits, two-dimensional integrated mass with loss, threshold detection and exclusion of repeated settings. Doubling Gauss–Legendre quadrature order from 8 to 16 changes the fitted $D$ by less than $10^{-12}$ mm²/s and the reserved RMSE by less than $10^{-9}$ mm. [Verification tests](test_geometry.py)
