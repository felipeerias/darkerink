# Japanese strip and Xuan drops on the complete painting solver

The v1 painting solver retains the qualitative ordering of the three Xuan stain areas and edge irregularities. Transferring coefficients fitted with the earlier solver makes all three areas too large. On Japanese calligraphy paper the common-transport model again gives a diluted mark far shorter than the observed one. These comparisons run the actual v1 water and pigment updates against the earlier protocols, dry scans and measurement functions. [Transfer runner](paint_transfer.py) · [V1 layered transport](../../transport/sheet.py)

## Japanese strip

The 20 × 50 mm sheet starts dry. The bottom 5 mm is in a well-mixed bath for 60 s and is shielded from evaporation during immersion. Subsequent evaporation and flow continue until both liquid compartments are empty. Paper capacity, environmental evaporation, kinetic capture, spatial mobility on each seed and the solids-to-scan response are fixed at the values from the previous common-mobility case. The only imposed water begins in the pores. The experiment therefore exercises the v1 pore and deposition paths directly. The old code immobilised mobile solids in proportion to carrier loss. V1 allows the remaining suspension to concentrate, with wet capture ongoing and any remaining solids immobilised at complete local drying. [Japanese protocol and observed statistics](../../../research/studies/japanese-ink-strip/observations.toml) · [Earlier strip model and calibration](../strips/japanese-ink.md) · [Uchiyama and Yamauchi, Tables 1–2](https://doi.org/10.2115/fiber.66.199)

The table gives mean v1 predictions over five paired synthetic sheets, and published means with specimen standard deviations for five independent strips in each preparation. The primary column freezes the earlier stock diffusivity, D = 0.0591609 mm²/s. The alternative recalibrates only D to the stock dark rise on seed 0 and gives 0.0548920 mm²/s. In this alternative the fitted specimen reaches 6.7095 mm. Both calculations keep the diluted rise, both fringes and both edge dimensions out of the fit.

| Preparation and metric | Measured mean ± SD | V1, earlier D | V1, new stock-only fit |
|---|---:|---:|---:|
| Stock dark rise (mm) | 6.7 ± 1.3 | 6.84 | 6.62 |
| Stock extra pale extent (mm) | 0.2 ± 0.1 | 1.77 | 1.69 |
| Stock dark-edge dimension | 1.1129 ± 0.0534 | 0.968 | 0.971 |
| Dilute dark rise (mm) | 20.2 ± 1.7 | 2.41 | 2.33 |
| Dilute extra pale extent (mm) | 1.8 ± 0.5 | 3.33 | 3.21 |
| Dilute dark-edge dimension | 1.5060 ± 0.0541 | 0.966 | 0.970 |

Total dry solids above the dip line average 417.0 µg stock and 17.33 µg diluted at the earlier D. The new fit gives 401.9 and 16.70 µg. Both preparations see the same water and independently linear transfer and capture. The runner advances these two counterfactual tracers on one water solution and scans each one individually. Their optical masks at the shared pale threshold remain nested. The experimental mean pale heights of 6.9 mm stock and 22.0 mm dilute reverse that ordering. A concentration-dependent change in liquid transport, capture, visible depth, or a combination remains necessary to account for the data. The endpoint alone cannot select among them. [Optical and retained-solids evidence](../../../research/studies/strip/soot-evidence.md)

The transferred and newly fitted runs use a 0.25 mm mesh, exactly the earlier observation times and the earlier 0.5/2/5 s maximum steps. On seed 0 at the earlier D, halving both spacing and time steps moves stock dark rise from 6.90 to 6.96 mm and diluted rise from 2.43 to 2.52 mm. Water and each total-solids ledger close within 3.6 × 10⁻¹¹ µg over the ten main and one refined simulations. [Bath, water and pigment updates](../../transport/sheet.py) · [Identical scanner used in both comparisons](../strips/ink_strip.py)

## Finite 50 µL Xuan drops

The 50,000 µg of water and assumed 500 µg soot start in the same contact-angle-dependent disk used in the prior reference. V1 puts the dose on the surface. It can flow there, infiltrate, move with pore water and finally dry. In the earlier solver the surface pool was the local amount above pore capacity. V1 uses a distinct film even when pores underneath have room for water. The paper-specific measured water contact angles and fibre-overlap counts define the same pore-mobility properties as before. V1’s surface flow has a film-height-dependent mobility and the spatial heterogeneity acts on pore flow. It also has an explicit infiltration coefficient, fixed at the illustrative default 0.08 s⁻¹. These constitutive changes all affect the comparison. [Original drop endpoints and prior fits](finite-ink-drops.md) · [Wu, Wu and Chu, Fig. 1](https://pl.nju.edu.cn/DFS/plweb/pdf/16.2.pdf)

The old shared diffusivity of 0.20 mm²/s and formation amplitude of 0.35 were fitted on Qianlong alone. The v1 comparison transfers both without further fitting. Areas use the same dry-soot cutoff of 0.025 µg/mm². Edge irregularity is the percentage RMS residual of the radial contour after removing the lowest three Fourier modes. Only one pictured contour per paper is available, and the earlier research had inspected all three papers.

| Paper | Measured area (cm²) | Earlier solver (cm²) | V1 (cm²) | V1 area error (cm²) | Measured edge (%) | V1 edge (%) |
|---|---:|---:|---:|---:|---:|---:|
| Qianlong | 24.5 | 24.43 | 26.58 | +2.08 | 1.91 | 1.68 |
| Bamboo | 22.7 | 22.46 | 24.20 | +1.50 | 2.30 | 2.12 |
| Jingpi | 19.6 | 20.49 | 21.81 | +2.21 | 2.49 | 2.50 |

The primary 0.60 mm, 5 s calculations dry at model times of 2,315, 2,420 and 2,550 s. At 0.45 mm and 2.5 s the three areas become 26.68, 24.30 and 21.85 cm². The edges shift to 1.57%, 2.08% and 2.47%. A tenfold faster infiltration coefficient on the primary grid gives areas of 26.81, 24.40 and 21.95 cm². Numerical refinement and this infiltration change both preserve the ordering. Across all nine runs the two ledgers close within 1.0 × 10⁻¹⁰ µg and the outer cells stay dry. Timed paired measurements of surface and pore water would help distinguish early reservoir exchange from later pigment immobilisation. [Drop QA, reported angles, threshold and image limitations](finite-ink-drops.md)

## Reproduction

The command-line program emits JSON with per-specimen observables, dry time and budget residuals. The stock refit uses only the v1 seed-0 stock result. Use the default `strip` run for the transfer of the previously calibrated D. The drop runner always freezes the old Qianlong mobility parameters.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m reference.cases.painting.paint_transfer strip --jobs 5
python3 -m reference.cases.painting.paint_transfer strip --refit-stock --jobs 5
python3 -m reference.cases.painting.paint_transfer strip --seed 0 --refine
python3 -m reference.cases.painting.paint_transfer drops --jobs 3
python3 -m reference.cases.painting.paint_transfer drops --refine --jobs 3
python3 -m reference.cases.painting.paint_transfer drops --infiltration .8 --jobs 3
```
