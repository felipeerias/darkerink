# Spectral appearance of dry ink and watercolour

The scene renderer predicts diffuse reflectance at 31 wavelengths and converts it to an sRGB image. Across 348 dry mixtures of nine Schmincke watercolours excluded from fitting, its spectral RMSE is **0.1093** on a reflectance scale of 0–1. Its mean colour error is **11.34 ΔE76** under D65. For 五百 calligraphy ink on polyester, it predicts scanner lightness **38.34 L\*** for the reserved 70% dilution, against **39.60 L\*** measured. The watercolour and ink experiments use different substrates, observation geometries and preparations. [Watercolour data and paper](https://www.azadehasadi.net/paintdatasets.html) · [Ink lightness experiment, Fig. 4 and Table 3](https://www.jstage.jst.go.jp/article/jasis/19/0/19_1/_pdf/-char/ja)

## From simulated load to a pixel

The renderer takes areal masses of named paints in µg/mm². The caller supplies one mapping for an intimate mixture, or a sequence of mixtures in bottom-to-top order for distinct dry glazes. A deposit covers a diffuse, opaque backing. For each layer and wavelength, it sums effective absorption and scattering optical depths across its paints in proportion to their loading. Write those totals as K and S and let g = √[K(K+2S)], u = tanh(g)/g with u = 1 at g = 0. The layer has diffuse reflectance r = Su/[1+(K+S)u] and transmittance τ = sech(g)/[1+(K+S)u]. Adding it over backing reflectance B gives r + τ²B/(1−rB). Repeating that calculation in order incorporates multiple diffuse reflections between layers. An unpainted cell retains the backing spectrum. A purely absorbing layer gives B exp(−2K). [Implementation](reflectance.py) · [Finite-layer optical model](https://doi.org/10.1186/s40494-018-0181-6)

The authors weighed wet tube-paint and water fractions and sampled spectra from dried swatches. They applied 0.05 mL but the painted patch lengths varied and dry solid mass per area is unavailable. The scene uses **1 µg/mm² as the assumed mass corresponding to unit recipe fraction** for all paints. This parameter can be changed independently of transport. It converts the conserved areal mass into a relative loading for display and has no measured calibration on the simulated paper. The fitted optical depths include pigment concentration, binder, layer thickness and substrate interactions. When rendering a wet scene from both mobile and deposited pigment, the image represents its local dry-equivalent colour. The optical model receives no gloss, water-film reflection or depth-resolved scattering at this stage. [Authors’ preparation and measurement](https://www.azadehasadi.net/paintdatasets.html)

The default substrate uses a smooth eight-parameter fit to the Hahnemühle Fine Art Archival Inkjet paper spectrum. Its RMSE against the 31 measured bands is 0.00233. A caller may provide a scalar diffuse backing, its spectrum, or spatially varying spectra. The colour conversion integrates with 10 nm spacing under D65 and the CIE 1931 2° observer, normalises each tristimulus component to the 400–700 nm white diffuser, then restores the sRGB D65 white point. The displayed image uses channel clipping, the sRGB transfer function and 8-bit quantisation. The spectral output retains colours outside the display gamut. [CIE observer](https://doi.org/10.25039/CIE.DS.xvudnb9b) · [CIE D65](https://doi.org/10.25039/CIE.DS.hjfjmt59) · [sRGB conversion](https://www.w3.org/TR/css-color-4/#color-conversion-code)

## Calibration and independent checks

The earlier spectral study fitted K and S at all 31 measured bands. This renderer independently fits them every 20 nm, giving 16 pairs per tube, then linearly interpolates each optical depth at intermediate bands. The fits use the five or six single-paint dilutions available per tube and the measured substrate. The integrated renderer uses the smooth backing approximation. Both fits reserve every mixture of two to four tubes, including their dilutions. The project had previously inspected these swatches, so this comparison is retrospective. [Split, full-band baseline and source checksums](../../research/studies/spectra/README.md) · [Fit and scoring code](calibrate.py)

| Recipe set | Swatches | Spectral RMSE | Mean signed L* error | Mean ΔE76 | 90th percentile ΔE76 |
|---|---:|---:|---:|---:|---:|
| Single tubes, fitted | 49 | 0.0325 | +0.28 | 5.63 | 9.73 |
| All reserved mixtures | 348 | 0.1093 | +0.77 | 11.34 | 23.96 |
| Two tubes | 256 | 0.1118 | +0.57 | 12.12 | 26.45 |
| Three tubes | 77 | 0.1075 | +1.52 | 9.16 | 14.26 |
| Four tubes | 15 | 0.0696 | +0.38 | 9.21 | 15.93 |

The previous linear reflectance baseline scored 0.1835 RMSE and 21.25 mean ΔE76 on these mixtures. The colour discrepancies that persist with absorption and scattering are large enough to be visible. These measurements concern intimate mixtures on one paper. They do not determine transport, wet appearance or the optical difference between a wet-on-wet and a dry-on-dry crossing. [Measured swatch comparison](../../research/studies/spectra/README.md)

For the carbon channel, a wavelength-neutral two-flux layer fits the observed 25% and 100% lightness readings on a neutral backing with L* = 96.25. The fitted optical depths are K = 2.0650 and S = 0.3411 at unit recipe fraction. The 70% preparation, excluded from this fit, has a signed error of −1.25 L*. Wavelength neutrality and transfer of this polyester result to the scene paper are assumptions. The source measured an ink preparation with binder, so these effective coefficients cannot identify pure soot absorption per unit mass. [Measured ink series](../../research/studies/appearance/observations.json) · [Extraction and material-specific limitations](../../research/studies/appearance/README.md#3-diluting-and-crossing-black-ink)

Tests check pure absorption and scattering, a white diffuser, load-unit scaling, spatial backings and layer composition. Splitting a homogeneous premix into two identical half-depth layers preserves its spectrum. Glaze order affects the predicted colour for distinct layers. At loadings of 0.3 µg/mm² Permanent Carmin and 0.7 µg/mm² Ultramarine, the model gives sRGB (91, 69, 82) with Carmin above, (72, 74, 51) with Ultramarine above and (76, 71, 77) as one premix. The values diagnose the calculation. The swatch archive supplies no ordered glaze series to score them against. [Optical tests](../tests/test_paint_optics.py)

## Measured glaze order and surface wetness

The [glaze and sheen comparison](../../research/studies/optics-deformation/README.md) measures all fifteen reverse-order pairs in a photographed chart, with single-coat controls. It also tests a mass-only trigger against four drying traces and gives the smooth-interface angular response.

## Refinement leads

A direct next comparison is dry layer order and effective thickness. Tominaga et al. address thickness through estimated KX and SX in measured watercolours. Apply the same forward renderer to independently measured substrates and glaze order before assigning crossing errors to the brush or transport model. The separate ink study identifies measured differences in optical strength at equal carbon loading when penetration depth changes. A depth-weighted observation of the surface and pore inventories would be testable against that type of evidence. Timed directional reflectance or wet/dry pairs would address the separate wet-gloss question. [Tominaga et al., watercolour reflectance model](https://library.imaging.org/admin/apis/public/api/ist/website/downloadArticle/ei/28/9/art00012) · [Evidence on pigment depth and optical strength](../../research/studies/strip/soot-evidence.md)

## Replay and provenance

From the repository root, the following commands exercise the exact renderer and rebuild its numerical comparison. The three input paths correspond to the [download and checksum instructions](../../research/studies/spectra/README.md#replay).

```sh
python3 -m unittest reference.tests.test_paint_optics
python3 -m reference.optics.calibrate /tmp/asadi-swatches.zip /tmp/cie-observer.csv /tmp/cie-d65.csv
```

The optional `--regenerate` flag rebuilds [the fitted depths](../materials/paint-depths.csv), [the fitted backing](../materials/paint-paper.csv) and [the colour weights](../materials/paint-d65-weights.csv). The reference code and project-generated model parameters carry MPL 2.0. The original Asadi Shahmirzadi–Babaei–Seidel swatches and backing data remain with the authors. The shipped colour-weight file derives from both CIE 2019 tables and carries its own attribution and **CC BY-SA 4.0** notice. It contains the CIE observer multiplied by D65 and normalised over the 31 displayed bands. [Observer metadata](https://files.cie.co.at/Publications-datasets/CIE_xyz_1931_2deg.csv_metadata.json) · [D65 metadata](https://files.cie.co.at/Publications-datasets/CIE_std_illum_D65.csv_metadata_v2.json) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
