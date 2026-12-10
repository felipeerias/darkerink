# Finite ink drops and rewetting on Xuan paper

On the two reserved papers, the simulated 50 µL stain covers **22.46 cm² on Bamboo** and **20.49 cm² on Jingpi**. Wu, Wu and Chu report 22.7 and 19.6 cm². Edge irregularity increases from Qianlong to Bamboo to Jingpi in both the simulation and the pictured stains. For rewetting, the shared transport solver produces a water halo for both formulations. Soot moves beyond the original stroke when the deposited ink can release particles. [Drop study, Fig. 1](https://pl.nju.edu.cn/DFS/plweb/pdf/16.2.pdf) · [Rewetting study, Fig. 6](https://doi.org/10.1186/s40494-022-00739-w)

![Dry soot maps and comparison of stain area and edge irregularity](../../../examples/ink_drops/finite-drops.png)

## Equal drops on three papers

Wu et al. delivered each drop from 1 mm above the sheet and reported the final stained area. In a separate test they averaged the apparent contact angle of a 4 µL water drop at 0.02 s over 200 positions. The angles were 36.8°, 50.1° and 60.6° for Qianlong, Bamboo and Jingpi. SEM images also gave 77, 52 and 40 fibre overlaps per millimetre. The pictured edges supply an additional observable. At a fixed image threshold, measure the radius along 360 rays and remove Fourier modes 0–2 (size, miscentring and elongation). The remaining RMS radius divided by the mean radius gives the percentages below. Image thresholds from 140 to 185 preserve the ordering. There is one pictured stain per paper and its diameter spans roughly a hundred pixels. [Source, §§2.2, 3.1, 3.2 and 3.5](https://pl.nju.edu.cn/DFS/plweb/pdf/16.2.pdf) · [Image measurement and threshold sweep](../../../research/studies/marks/README.md)

| Paper | Measured area (cm²) | Spreading pool (cm²) | Immediate in-sheet (cm²) | Local stationary pool (cm²) | Measured edge (%) | Spreading pool edge (%) |
|---|---:|---:|---:|---:|---:|---:|
| Qianlong, calibration | 24.5 | 24.43 | 24.99 | 19.75 | 1.91 | 1.87 |
| Bamboo, reserved | 22.7 | 22.46 | 23.08 | 16.91 | 2.30 | 2.19 |
| Jingpi, reserved | 19.6 | 20.49 | 21.03 | 14.11 | 2.49 | 2.66 |

The three water-entry treatments each deliver 50,000 µg of water and an assumed 500 µg of soot. The immediate in-sheet case distributes the liquid over the smallest saturated disk that can contain the dose, approximately 15.65 mm in radius with the chosen capacity. For the other two cases the nominal incident area is a circular spherical-cap footprint computed from the separate contact-angle test. Water above the sheet capacity remains in a surface reservoir. Both cases start with identical loads over that footprint. Permitting lateral surface flux increases the reserved areas by 5.55 and 6.38 cm² with other coefficients held fixed. A stationary reservoir with a separately Qianlong-calibrated sheet diffusivity of 0.31 mm²/s gives 21.30 and 18.05 cm² on the two reserved papers. Endpoint areas alone leave the rate and partition of early surface spreading unresolved. [Driver and source construction](ink_drops.py) · [Conservative transport kernel](../../transport/ink_sheet.py)

Paper-specific mean sheet diffusivity scales with the ratio of $\cos\theta$ to its Qianlong value, borrowing the wetting dependence of capillary pressure. The local mobility is a shared, seeded spatial field with a positive lognormal multiplier of mean one. Its log amplitude scales as $\sqrt{77/N}$ with the measured overlap count $N$, testing the idea that averaging more fibre contacts reduces fluctuations. The 3–12 mm wavelengths describe variations in effective mobility across the sheet. They are an assumed correlation scale, distinct from individual fibre dimensions. The local field also multiplies the surface flux in the mobile-reservoir case. None of the spatial fields was recovered from a specimen. [Implementation](ink_drops.py) · [Connectivity and capillary interpretation, §§3.4–3.5](https://pl.nju.edu.cn/DFS/plweb/pdf/16.2.pdf)

Only Qianlong sets the common diffusivity scale (0.20 mm²/s) and log-mobility amplitude (0.35). The tests on Bamboo and Jingpi are retrospective because the earlier marks study inspected both papers’ outcomes, their ordering and candidate contact-angle models. A local grid varies the diffusivity across 0.19–0.21 mm²/s and the log-mobility amplitude across 0.30–0.40. The score sums squared area and edge errors scaled by 0.5 cm² and 0.2 percentage points respectively. These scales weight the two observables without assigning experimental uncertainty. The available water capacity of 65 µg/mm², excess-layer diffusivity of 2 mm²/s, saturated evaporation rate of 0.04 µg/mm²/s, capture rate of 0.00025/s, zero release and 10 µg/µL soot concentration are working assumptions. Deposited soot above 0.025 µg/mm² defines the simulated area and edge. The study provides neither a soot-loading to grayscale calibration nor time-resolved 50 µL moisture maps. Its reported areas cannot individually identify these coefficients. [Earlier marks study](../../../research/studies/marks/README.md) · [Solver](../../transport/ink_sheet.py) · [Model observation and calibration](ink_drops.py)

At 0.60 mm cell spacing and 5 s steps, the three mobile-reservoir cases dry at model times 2,285, 2,390 and 2,515 s. All nine source and paper combinations finish with zero water remaining and water and solids ledger discrepancies below $3\times10^{-10}$ µg. Water at the domain boundary stays below numerical detection in these runs. With a 0.45 mm mesh and 2.5 s steps, the mobile-reservoir areas are 24.59, 22.62 and 20.61 cm² and edge residuals are 1.68%, 2.09% and 2.42%. Thus differences of a few tenths of a percentage point in edge roughness are comparable to numerical sensitivity. [Executable comparisons](ink_drops.py)

Two additional paired field seeds preserve both three-paper rankings. Across the three seeds the edge residuals range from 1.38–1.87%, 1.67–2.19% and 2.11–2.66%. Removing physical heterogeneity leaves grid and segmentation residuals of 0.97%, 0.96% and 1.16%. Changing the common soot cutoff to 0.015 or 0.04 µg/mm² shifts Bamboo to 23.30 or 21.36 cm² and Jingpi to 21.12 or 19.58 cm². Where the reported area and a simulated contour fall within a fraction of a square centimetre, both the visibility convention and lack of replicated edge observations matter. [Observed edge thresholds](../../../research/studies/marks/edge.csv) · [Model observation](ink_drops.py)

## Clean water on a dry stroke

Liu and Liu wrote with commercial Guhuan ink (CM) and a gelatin–chitosan ink (CG) on semi-processed PiMade Xuan. Before adding water, CM showed a dark extension and CG showed a water halo with retained pigment. After adding water near the top of the stroke, CM pigment spread while CG showed a water mark. The measured comparison is the presence or absence of a dark extension beyond the old mark. The authors provide no drop volume, waiting time or released mass for this test. [Methods and Fig. 6](https://doi.org/10.1186/s40494-022-00739-w)

The replay starts with the same idealized dry stroke for both formulations and adds an assumed 4 µL of clean water near its tip. It uses the pre-drop observations to assign releasable CM and fixed CG deposits. Both receive the same water and dry-pigment dose, initial support, paper mobility and wet capture rate. The controls hold release at zero or let it scale with local wet saturation. A fully fixed model for both inks misses the CM extension. In the paired model the maximum area outside the original support with water above 1 µg/mm² is 352 mm² for each ink at 20 s sampling intervals. Once dry, 13.70 µg of the initial 60.98 µg of soot lies outside the CM mark, while 0 µg lies outside the CG mark. The 68.4 mm² of visible CM extension uses the same 0.025 µg/mm² cutoff as the drop study. These magnitudes are simulation diagnostics. The figure supports the qualitative contrast. [Two-formulation movie](../../../examples/ink_drops/rewetting.mp4) · [Rewetting driver](ink_drops.py)

The assumed stroke is 2.2 mm wide with 3 µg/mm² of dry soot inside it. The rewetting example uses sheet and surface diffusivities of 0.15 and 0.6 mm²/s, the same 65 µg/mm² capacity, evaporation at 0.06 µg/mm²/s and wet capture at 0.002/s. The illustrative CM release rate at saturation is 0.02/s. Reducing it to 0.005/s still gives visible release but only 4.32 µg outside the original mark. Reducing the 0.30 mm mesh and 2 s steps to 0.24 mm and 1 s gives 13.37 µg for the original CM rate. The movie’s 1,200 s duration is simulated time. A new rate estimate would require timed pigment or liquid measurements. [Rewetting input and diagnostics](ink_drops.py)

## Reproduction

Run from the repository root with NumPy, SciPy, Matplotlib and FFmpeg installed. The PNG and movie contain simulation results. The original publications retain their own figure rights.

```sh
python3 -m reference.cases.painting.ink_drops --calibrate
python3 -m reference.cases.painting.ink_drops --suite
python3 -m reference.cases.painting.ink_drops --paper Bamboo --mode spreading_pool --spacing .45 --dt 2.5
python3 -m reference.cases.painting.ink_drops --paper Bamboo --mode stationary_pool --diffusivity .31
python3 -m reference.cases.painting.ink_drops --paper Bamboo --seed 79
python3 -m examples.ink_drops.render both
python3 -m unittest reference.tests.test_ink_drops
```
