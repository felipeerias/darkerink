# Immersion, withdrawal and drying of a Japanese ink strip

Stock ink sets one transport coefficient. With that coefficient fixed, the simulated dark rise of the twentyfold dilution averages **2.39 mm**. The published mean is **20.2 ± 1.7 mm**. The pale fringe is too wide on both preparations and the diluted edge is too smooth. Slowing water locally where deposited ink accumulates raises the dilute prediction to 2.56 mm. Neither candidate reproduces the concentration effect. [Published study, Tables 1–2](https://doi.org/10.2115/fiber.66.199) · [Source measurements](../../../research/studies/japanese-ink-strip/observations.toml)

![Two simulated dry scans and the three measured endpoints](../../../examples/ink_strips/japanese-strips.png)

The panels show the same synthetic sheet under the two preparations. The diamonds on the scans locate the observed mean dark rise. The movie follows the stock specimen from its initially dry state, through immersion, withdrawal and complete drying. Water, mobile solids, deposited solids and the tone that would result from locally drying the present solids share one clock. The physical clock accelerates during the drying part of playback. Only the final dry appearance has a corresponding measurement. [Strip lifecycle movie](../../../examples/ink_strips/strip-immersion.mp4)

## What entered the calculation

Uchiyama and Yamauchi immersed the bottom 5 mm of a 20 × 50 mm washi strip for 60 s. The bath was at 21 °C. The authors dried the strip in 23 °C air at 50% relative humidity and measured the wire side. They reported 14.5% and 0.7% total nonvolatile solids by mass. These give 0.1696 and 0.00705 µg solids per µg water. The simulation treats the binder and soot together. The target paper and ink lack independent measurements of carbon capture or carbon mass versus scanner brightness. [Protocol and table values](../../../research/studies/japanese-ink-strip/observations.toml) · [Evidence on soot, binder, depth and optics](../../../research/studies/strip/soot-evidence.md)

Each cell carries areal loads of water, suspended solids and deposited solids. The sheet starts dry. The bath maintains saturation and its own suspended concentration in the immersed band, exchanging water and solids with a signed mass ledger. At withdrawal this supply stops. Conservative face fluxes continue to move water and suspended solids during drying. All outer edges are sealed to lateral flow. Only rows above the bath lose water to the air during immersion. After withdrawal the entire sheet can evaporate. The model uses the same in-plane transport in both directions, and omits gravity, sorption in the fibres and through-thickness pigment separation. [Paper and ink solver](../../transport/ink_sheet.py) · [Protocol driver](ink_strip.py)

| Input or choice | Value and basis |
|---|---|
| Capacity | 46.88 µg water/mm² from paper basis weight 29 g/m², bulk density 438 kg/m³, assumed fibre-wall density 1,500 kg/m³ and water filling the dry void volume. |
| In-sheet flow | Flux down the gradient of squared saturation, multiplied by capacity, diffusivity and the spatial mobility. Five Fourier modes of wavelength 0.5–8 mm describe hypothetical variations in formation. A common log amplitude of 0.35 and seeds 0–4 are used for both dilutions. |
| Wet capture | First-order capture with a 60 s half-life, chosen as a sensitivity scale. The original immersion supplies the time scale. Drying also immobilises the fraction of solids corresponding to the fraction of local carrier lost. The base strip has zero release. |
| Drying | At saturation the areal loss is 0.02858 µg/mm²/s, with the air-transfer coefficient of 0.0028 m/s borrowed from the printed-water study at the Japanese study's air conditions. Inside the sheet it scales with the square root of saturation. The simulated drying time has no measured counterpart here. |
| Dry optics | Compute 8-bit grey level as the rounded value of 255 exp(−κ × deposited solids), with κ = 4.715 mm²/µg. Half a pore filling of dilute ink is **assumed** to produce level 117. This anchors a working optical scale. The observed blank-paper cutoff is applied to the synthetic white background, without a measured local blank-paper texture. |
| Local clogging alternative | Divide the face mobility by 1 + mean adjacent deposit / 7.95 µg/mm². The denominator scale equals the solids in one stock pore filling. The strength of this feedback is assumed. |

For each candidate the only fit uses the published stock mean dark rise on seed 0. This gives D = 0.05916 mm²/s for common mobility and 0.07012 mm²/s for local clogging. The simulation uses no dilute endpoint, fringe, or box dimension in the fit. Previous research in the repository had already inspected these measurements, so they are retrospective checks. The reader applies the study's 115 and 117 dark levels, its common pale level 232 and the original 0.0315 mm scanner pitch. It measures the baseline-connected stain on 580 central columns and fits a box dimension on the dark contour. [Measurement method and conventions](../../../research/studies/japanese-ink-strip/README.md) · [Earlier dry-endpoint alternatives](../../../research/studies/strip/README.md)

## Measured and simulated dry strips

The measured ± values are specimen standard deviations across five independent strips per condition. The model columns average five hypothetical sheets, paired across dilutions to isolate the concentration effect. Their variability has no measured calibration.

| Preparation and observable | Measured mean ± SD | Common mobility, mean ± seed SD | Local clogging, mean ± seed SD |
|---|---:|---:|---:|
| Stock dark rise (mm), calibration on seed 0 | 6.7 ± 1.3 | 6.61 ± 0.13 | 6.62 ± 0.12 |
| Stock extra pale extent (mm) | 0.2 ± 0.1 | 1.63 ± 0.08 | 1.66 ± 0.08 |
| Stock dark-edge dimension | 1.1129 ± 0.0534 | 0.968 ± 0.027 | 0.968 ± 0.017 |
| Diluted dark rise (mm) | 20.2 ± 1.7 | 2.39 ± 0.07 | 2.56 ± 0.06 |
| Diluted extra pale extent (mm) | 1.8 ± 0.5 | 3.18 ± 0.14 | 3.42 ± 0.13 |
| Diluted dark-edge dimension | 1.5060 ± 0.0541 | 0.967 ± 0.013 | 0.993 ± 0.051 |

The dimension is a slope fitted over a finite set of pixel scales. Some nearly smooth simulated fronts give estimates slightly below one in this estimator. The synthetic paper varies more smoothly and less between seeds than the measured dark rise does between specimens. Printed reproductions of individual specimens offer a separate scale check. The source does not distribute the original registered scans. [Published image and scanner checks](../../../research/studies/japanese-ink-strip/README.md)

The common pale cutoff gives the sharpest diagnosis. The measured mean pale height is **6.9 mm stock and 22.0 mm diluted**. The common model gives **8.23 and 5.56 mm**. On any paired sheet with the same water and linear capture, dilution scales the deposit down at every pixel. Under any shared monotone darkening law, the dilute pale mask must then fit inside the stock one. Changing a common extinction coefficient cannot change that ordering. On seed 0, halving or doubling κ changes the diluted dark rise to 0.98 or 3.65 mm. The two published specimen groups were independent. Their mean pale heights follow by addition, but the SD of each pale height would require the covariance of its two measured components. [Evidence and derivation](../../../research/studies/strip/soot-evidence.md)

The companion paper weighed dry ink solids above the immersion line on separately manufactured kraft sheets using the same commercial ink. Paired changes in wet pressing changed the retained mass by factors of 1.97–5.48. A separate plain-paper experiment found a colour-strength ratio of 139 to 100 at equal carbon loading when pigment penetrated to different depths. These observations justify keeping transport, capture and optical depth independently inspectable. Neither supplies a rate or optical law for the target washi. The model outputs the dry solids above the dip line alongside the virtual scan. Common mobility gives 411 µg stock and 17.1 µg diluted, averaged over the five sheets. With clogging these fall to 395 µg stock and rise to 18.5 µg diluted. [Retained-mass and optical sources](../../../research/studies/strip/soot-evidence.md)

## Capture and immersion controls

With the stock-fitted common diffusivity fixed, switching off wet capture lets more suspended solids travel until evaporation immobilises them. The diluted dark rise on seed 0 increases from 2.39 to **3.47 mm**, and the pale fringe widens from 3.15 to **7.28 mm**. This tests the limiting case of releasing dilute solids from kinetic capture throughout the first wetting. The measured dilute values are 20.2 and 1.8 mm. The same switch on stock raises its dark rise to 11.43 mm. The assumed shared water flow, optical response and drying-deposition rule still limit how far a dark mark can extend.

The paper tested 5, 30 and 60 s immersion, reports no detectable duration effect and gives numerical endpoints only at 60 s. Running those times on seed 0 gives stock dark rises of **5.42, 6.24 and 6.71 mm** and diluted rises of **0.98, 1.98 and 2.39 mm**. This benchmark therefore predicts duration dependence. The authors supply neither per-duration scatter nor a detection limit for quantifying this discrepancy. [Study protocol and source](../../../research/studies/japanese-ink-strip/observations.toml)

## Numerical checks and reproduction

The principal grid spacing is 0.25 mm. Steps are at most 0.5 s during immersion and early drying, then 2 and 5 s, shortened to hit the same output times. Reducing all steps by half and spacing to 0.125 mm moves the common-model dark rise on seed 0 from 6.71 to 6.74 mm stock and from 2.39 to 2.49 mm diluted. For local clogging the corresponding changes are 6.71 to 6.77 mm and 2.58 to 2.71 mm. All 34 runs, including the six controls, end with zero water and zero suspended solids. Water and solids budgets close within 1.3 × 10⁻¹¹ and 4.1 × 10⁻¹² µg, respectively. The largest dark-rise shift is small compared with the diluted discrepancy. The dry times across the main comparisons are about 42–45 model minutes from first contact. [Numerical tests](../../tests/test_paper_ink.py) · [Bath and scan regression](../../tests/test_ink_strip.py)

From the repository root, the first command emits individual predictions, mass budgets, measured endpoints and optical sensitivities as JSON. The second rebuilds the two stock-only fits. The third regenerates the PNG and H.264 movie from the same driver and scanner. The reference uses Python 3.11+, NumPy, SciPy, Matplotlib, Pillow and FFmpeg.

```sh
python3 -m reference.cases.strips.ink_strip --jobs 4 --refine --controls > /tmp/darkerink-strips.json
python3 -m reference.cases.strips.ink_strip --jobs 4 --fit > /tmp/darkerink-strip-fits.json
python3 -m examples.ink_strips.render
```
