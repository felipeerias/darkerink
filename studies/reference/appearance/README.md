# Ink reflectance, drying rims and prewetted washes

These three studies replay measured optical and geometric observables. Errors throughout are prediction minus observation. The calibration splits exercise transfer across conditions already visible in the publications. No new specimens were involved.

A follow-up study examines measured surface heights, pigment accumulation in valleys and the transition from puddles to water in surface cavities. [Paper-tooth evidence and figure extraction](paper-tooth.md)

## Reproduce the comparisons

Run from the repository root with Python 3. The replay uses the standard library and includes the signed errors at each reserved time.

```sh
python3 studies/reference/appearance/replay.py
```

[observations.json](observations.json) contains selected readings. [extract.py](extract.py) records native-image coordinates, axis calibrations, point-selection rules and the blue-curve sampling algorithm. To regenerate the readings, install Poppler’s `pdfimages` and `pdftoppm` and Pillow, download the three PDFs and run the following commands. The PDFs and their figures remain with their authors. Wada’s paper bears the Kobe University society’s copyright and the watercolour preprint uses the arXiv distribution licence. Only derived observations and original analysis are included here. [Wada, version of record](https://doi.org/10.24546/81002883) · [González-Gutiérrez et al., arXiv v1](https://arxiv.org/abs/1909.09098v1)

```sh
curl -fsSL https://da.lib.kobe-u.ac.jp/da/kernel/81002883/81002883.pdf -o /tmp/appearance-wada.pdf
curl -fsSL https://arxiv.org/pdf/1909.09098v1 -o /tmp/appearance-gonzalez.pdf
curl -fsSL https://www.jstage.jst.go.jp/article/jasis/19/0/19_1/_pdf/-char/ja -o /tmp/appearance-wada2009.pdf
python3 studies/reference/appearance/extract.py /tmp/appearance-wada.pdf /tmp/appearance-gonzalez.pdf /tmp/appearance-wada2009.pdf > /tmp/appearance-readings.json
diff studies/reference/appearance/observations.json /tmp/appearance-readings.json
```

The PDF SHA-256 values used here were `17b8ef87036699ac3509c5ebee4c56499b038a0fcfa3e78df471531607683381` for Wada (2007), `729bea7a6d228af42094e5ab551b62b571a8cc77c707544584feafc9a8d341dd` for Wada and Aoki (2009) and `008e0d7568a57862441e5556900248256dfbf9a87b97a6e54ea2bc8883ac9ea6` for the watercolour paper. Kobe adds a dated cover page. The extraction checks embedded figure dimensions for the 2007 paper and the watercolour study. The 2009 figure uses vector marks, which are checked on the rasterised page at 144 dpi.

## 3. Diluting and crossing black ink

Wada measured reflected power in the visible range on four single-stroke locations and a crossing, with an unmarked paper reference and white backing. Each ink had its own stock preparation. The stock for solid ink was ground to a consistency suitable for small characters. Figure 6 labels three inks across dilution. Its caption and legend leave the paper unspecified. Figure 5 identifies papers, with the ink and concentration omitted from individual symbols. Combining the two plots into one fully labelled series would introduce a fictitious association. [Wada, §§2.1, 3.1 and Figs. 5–6](https://da.lib.kobe-u.ac.jp/da/kernel/81002883/81002883.pdf)

Fit the 25% and 100% readings of each ink. Reserve the 70% reading. Compare interpolation linear in concentration with an attenuation curve approaching a dark floor, `R(c) = F + (100 − F) exp(−kc)`, where blank paper has relative response 100. This comparison uses percentage points of paper-relative reflectance.

| Ink | 25% reading | Reserved 70% reading | 100% reading | Linear error | Dark-floor error |
| --- | ---: | ---: | ---: | ---: | ---: |
| 寶笏 | 19.32 | 10.00 | 5.23 | +0.86 | −4.36 |
| 大器 | 10.68 | 7.73 | 5.91 | +0.09 | −1.80 |
| 賢者 | 10.91 | 25.23 | 8.64 | −15.68 | −16.59 |

The 賢者 reading lies above both endpoints. A monotone curve fitted to the endpoints cannot capture this rise. Dilution changes the prepared fluid and can change the deposit a brush leaves. No deposited masses are available to identify an optical coefficient per gram of soot. Manual reading to within about two native pixels contributes roughly ±0.45 percentage points to each Fig. 6 value. The paper supplies no replicate error for these joined readings.

Four isolated filled triangles in Fig. 5 provide matched single/cross readings on polyester. Fit the lowest and highest single reflectance of these four to `W/100 = (S/100)^p`, treating `p` as an effective layer strength. Reserve the two interior marks. Changes observed at crossings were −0.70 and −0.93 points. Unchanged reflectance missed by +0.70 and +0.93. Two identical absorbing coats (`p=2`) missed by −12.85 and −20.74. The fitted exponent 1.125 missed by −2.60 and −3.31. Marker selection excludes overlapping symbols and restricts the result to these four legible points. Two pixels correspond to about ±0.21 on the horizontal and ±0.46 on the vertical axis.

Two **named ink/paper observations** can be recovered independently. Fig. 3 and Table 4 identify 寶笏 and 五百 at 25% stock on 毛辺 (Maobian). For each, a single hollow-square point for that paper matches the tabulated single reflectance within 0.4 points. Inferred crossing changes are −5.69 and −4.55 points. Transferring the polyester exponent gives signed errors +1.79 and +0.26. This identification relies on matching ordinates. The two points do not establish a material-specific three-dilution law. [Wada, Fig. 3, Fig. 5 and Table 4](https://da.lib.kobe-u.ac.jp/da/kernel/81002883/81002883.pdf)

Wada and Aoki’s follow-up supplies an additional observable with **both ink and paper identified at all three dilutions**. Figure 4 gives scanner-derived CIELAB lightness for 五百 on polyester. The 25%, 70% and 100% readings are approximately 64.65, 39.60 and 33.74 L*, with two-pixel reading uncertainty of ±0.40 L*. Table 3 gives polyester blank lightness 96.25. Using the cubic branch of the CIE formula, convert these to relative luminance divided by blank-paper luminance. Fit the same two models to the endpoint concentrations and score the reserved intermediate in L*. Linear interpolation misses by +10.11 L* and the saturating curve by −1.03 L*. This supports a saturating approximation for this ink, substrate and scanner. The 2007 spectrometer comparisons use a different observable. [Wada and Aoki (2009), Table 3 and Fig. 4](https://www.jstage.jst.go.jp/article/jasis/19/0/19_1/_pdf/-char/ja)

## 9. Drying watercolour rims

The substrate was 300 g/m² cold-press Fabriano, 25% cotton. Drops were 50 µL. Dry-paper tests were run at 22 °C and 35% RH. Use the Permanent Rose upward triangles in Fig. 3f and the permanent pink profile identified in the Fig. 3b caption. Retain the published dimensionless ordinate `d/d₀`. Concentration is read from the logarithmic `φp` axis as a fraction of the authors’ stock. The printed series positions and the nominal serial dilutions in Methods differ. We use plotted coordinates, omit the lowest obscured triangle and preserve the visible error-bar half spans. The caption does not define these bars statistically. [González-Gutiérrez et al., Fig. 3, Methods and Table I](https://arxiv.org/pdf/1909.09098v1)

Compare a concentration-independent rim with `w = A √φp`. The latter follows if a fixed fraction of pigment fills a rim with a triangular cross-section and fixed perimeter, slope and packing density. Those assumptions are tested jointly. Fit the three points near 0.059, 0.201 and 0.332. The fitted proportionality is 0.346. A two-pixel reading tolerance adds about ±0.0022 to the ordinate and ±2% relative to the abscissa.

| Reserved stock fraction | Observed rim ratio | Plotted half bar | Constant-width error | Wedge error |
| ---: | ---: | ---: | ---: | ---: |
| 0.111 | 0.138 | 0.018 | +0.007 | −0.023 |
| 0.503 | 0.309 | 0.012 | −0.164 | −0.064 |

For the half-stock profile, start with pigment uniformly spread over the disk. An outward radial displacement maps initial squared radius `q` to `Q = q + a q(1−q)`. It pins the edge, conserves pigment by its Jacobian and yields density `[(1+a)²−4aQ]^(−1/2)`. The baseline has `a=0`. Both use the same linear relation from density to optical signal, with gain fixed by the measured area-integrated intensity. This conditions the test on total signal and evaluates profile shape. Fit `a` on alternating radii, then evaluate the nine interleaved radii. The best `a=0.483` gives RMSE 0.100 compared with 0.107 for a uniform disk. The observed maximum is near `r/r₀=0.92` and signal falls steeply outside it. This advection model places its maximum at 1. The shape discrepancy persists even when it conserves mass. The trace is readable to roughly ±0.003 in intensity on flat portions. On the steep outer slope an x error of one pixel changes relative radius by about 0.002 and intensity by up to about 0.013.

At half stock the nominal dry material is 0.1875 mg from the 0.0075 g/mL stock. Assuming water-like suspension density and negligible volatile additives gives 49.8125 mg water in the dose. In a final dry, closed-solids calculation the whole solid dose is deposited and the net added water eventually evaporates. The split between water temporarily absorbed by the paper and water lost directly from the drop is unmeasured. Integrating the displaced pigment density by equal-area midpoint quadrature recovers 0.99999894 of the initial mass in 512 annuli and 0.99999993 in 2048. These are numerical checks. The published intensities alone give no independent deposited mass or velocity field.

## 10. Washes on prewetted paper

The same authors distinguish puddled paper (I), water in surface cavities (II) and water predominantly between pores and fibres (III). Figure 4 supplies a colloidal-ink growth trace for each preparation. The right axes show stain diameter divided by dry-paper stain diameter. Sample eight common times between 0.03 and 0.58 in units of the reported `tc=2490 s`. Figure 6 supplies a separate series at equal areal water loading, 0.0306 g/cm², at 25 °C. Its denominator is labelled `d₀`. Each figure keeps its own normalisation. [González-Gutiérrez et al., Figs. 4 and 6](https://arxiv.org/pdf/1909.09098v1)

Reserve II in both figures. For Fig. 4, the pooled baseline at each time is the average diameter from I and III. A coarse two-store model assigns accessible surface water to I and II and transfers the I response to II. A sensitivity case assigns II half the accessible-area contribution, interpolating squared diameter between I and III. Fig. 4 does not assert equal initial water for its three time traces. Fig. 6 is the controlled equal-loading comparison.

| Diameter model | Fig. 4 mean signed error | Fig. 4 RMSE | Fig. 6 errors at the two stage-II positions |
| --- | ---: | ---: | ---: |
| Pooled diameter | −3.04 | 3.09 | +1.56, −0.39 |
| Both surface-wet stages share a response | −0.45 | 1.01 | +6.87, +4.92 |
| Half of accessible area | −2.64 | 2.70 | +3.30, +1.35 |

The Fig. 6 red-circle stage means at I and III are 12.53 and 1.92. The two stage-II observations are 5.66 and 7.61 with plotted half bars of about 1.01 and 1.09. Their left and right positions are retained because the plot does not key them to early and late. An unlabelled black-square series at II is excluded. At equal loading, treating the unknown surface fraction as anywhere in [0, 1] permits the full diameter interval 1.92–12.53 under the area interpolation. This is uncertainty from an unidentified initial condition, far larger than reading the Fig. 6 plot to within ±0.07 diameter units. In Fig. 4 a two-pixel y error contributes approximately 0.04–0.13 units depending on the panel. In the steep initial section a one-pixel x shift can add several tenths.

The pooled model also assigns the same characteristic shape at equal loading. Transferring the stage-I response to II would predict the spreading tips of a puddled sheet. Figure 6a instead shows a stage-II colloidal deposit with a visible peripheral ring in the late preparation, and a smaller ringed or compact mark on stage-III sheets. Diameter transfer alone misses this change. A surface-water variable or a measurable proxy for its distribution is justified on this paper. These figures do not determine a unique exchange law, initial partition or evaporation-rate field. The paired data constrain geometry and appearance. A joint budget through the whole wash would require the initial surface/subsurface partition and pigment distribution alongside the reported aggregate balance.
