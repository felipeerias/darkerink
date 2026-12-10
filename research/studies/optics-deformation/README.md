# Dry glaze order, visible surface water and bending paper

## Reversing two dry watercolour layers

Shahin painted six horizontal watercolours, let them dry, and glazed the same six down the page. Both orders of all 15 distinct pairs occur in one photograph. We measured the published image of the actual chart. Rows give the first layer and columns the second. We followed the labels visible on the sheet for the two blues. The author identifies the Daniel Smith Essentials set, describes its yellow as Hansa Yellow Light, and labels that row “Lemon Yellow”. [Chart, procedure and final photograph](https://myartaspirations.com/the-best-way-to-make-a-watercolor-glazing-chart/)

For each crossing take the median R, G and B in a central square, then calculate the RMS of the three **encoded image-channel differences** between reversed crossings (0–255). Across the 15 pairs the median distance is **41.21 levels**, range **7.05–107.19**. For rose and ultramarine the distance is **34.38 levels**, or **28.18–54.59** when moving a smaller sampling square to nine nearby centres. Narrow gaps in the chart also let us sample the six individual horizontal and vertical strokes. Even before any crossing, the same paint differs between passes by a median **28.04 levels**. For ultramarine that difference is **62.60**. These controls include dilution, lighting, texture and brush variation. They cannot be subtracted as a universal camera correction. [All patch values and sampling sensitivity](observations.json) · [Measurement code](measure.py)

The reference predicts different spectra when dry layers with distinct scattering are reversed. This chart provides an independent appearance benchmark for the *combined* painting and photography process. The author supplies neither dry mass per coat nor reflectance spectra, a camera calibration or identical draws of paint in the two directions. Reporting a spectral error, ΔE, or a fitted scattering coefficient from these RGB differences would claim more than the evidence supports. Asadi's library supplies calibrated premix spectra. Tominaga et al. measure paint on white and black backings and study mixed paints. CNR's MoWCReS database supplies independent single-pigment watercolour spectra. These are complementary tests of optics, each with its own observable. An order-specific spectral score still requires both orders of the same material at matched load on measured paper. [Reference optics and existing 348-mixture evaluation](../../../reference/optics/paint-optics.md) · [Tominaga et al.](https://library.imaging.org/admin/apis/public/api/ist/website/downloadArticle/ei/28/9/art00012) · [MoWCReS measurements](https://fors.ifac.cnr.it/mowcres/)

### How much of the reversal can pass strength explain?

We predicted both crossings of each paint pair using only the horizontal and vertical single-coat patches. At the intersections of the five horizontal and five vertical gaps we also sampled bare paper. The median of these 25 patch colours is (235, 245, 252) in the encoded photograph. This gives the single coats and their underlying paper a common brightness reference. The chart has a visible illumination gradient. [Single coats, blank paper and comparison crossings](observations.json) · [Patch coordinates and source checksums](measure.py)

For each camera channel, assume sRGB encoding and decode the blank to `W` and the single-coat patch to `S`. The coat’s effective factor is `min(S/W, 1)`. Patches brighter than the estimated blank thus transmit the full channel value in this absorbing-only approximation. Predict the intersection of horizontal A with vertical B by multiplying their two factors into `W`, then re-encode. Applying the same two factors in either order gives the same colour. Swapping the paints between horizontal and vertical passes changes which measured factors enter. The crossings supply evaluation data only. [Calculation and per-pair replay](glaze_null.py)

| Evaluation on 15 reversed pairs | Result |
| --- | ---: |
| RMSE for predicting zero signed RGB difference | 61.66 levels |
| RMSE from measured single-coat factors | 39.88 levels |
| Predicted and observed difference vectors with a positive dot product | 14/15 |
| Pairs with a smaller vector error than predicting zero | 9/15 |
| Median predicted / observed pair magnitude (RMS across three channels) | 59.30 / 41.21 levels |

The two RMSE scores give all 45 signed channel differences equal weight. Predicting the 30 individual crossing colours gives 28.78 levels RMSE. For rose and French ultramarine the model predicts a 102-level red difference where the chart shows 3. Multiplying encoded channels directly gives 40.12 levels RMSE for the reversal. Substituting the darkest and brightest actual blank patches by mean channel level gives 39.52 and 39.88 levels with the sRGB assumption. These checks vary the overall reference white and encoding. They leave local illumination differences, uneven paint, annotation and unknown camera processing in the data.

The pass controls explain some of the reversal even when layer multiplication is commutative. The pairs share six paints, one chart and one exposure. The remaining residual combines scattering, spatial variation in load and other photographic effects. Use this chart to check whether a proposed explanation survives the single-pass controls. An optical layer-order test can prescribe matched loads, reverse them over the same spectral backing and check the CPU calculation. A physical calibration of that test needs measured reflectance and matched dry loads for both applications.

## Visible film and wet gloss

González-Gutiérrez et al. marked puddles, visible cavity water and the internally wet matte stage on four Fabriano drying traces. To test a simple gloss trigger we group the first two stages as visibly surface-wet. Fit a single water/paper mass threshold on three traces, minimising the average of the two class error rates, then predict the fourth. Across all four held-out traces the rule finds **6/8** surface-wet observations and **2/4** internally wet observations. The fractions label selected moments, not the whole lifetime of a drop. The mass ratios are read to 0.001 from the figure. On other papers, Sugarman and Vitale likewise observed a transition to matte while water remained in the pores. [Fabriano measurements and extraction](../appearance/paper-tooth.md) · [Conservation drying experiment](https://cool.culturalheritage.org/jaic/articles/jaic31-02-003.html) · [Recorded observations](surface-stages.csv)

A smooth air–water interface with index ratio 1.333 gives unpolarised Fresnel reflectance of **2.04%, 2.79%, 5.97% and 21.24%** at 0°, 45°, 60° and 75° incidence. These figures describe the ideal specular fraction for a locally flat, fully covered interface at each specified angle. A camera sees a highlight according to film coverage, local slopes, its view and the illumination. The source stage labels support using exposed surface water separately from pore saturation. They supply no calibrated angular reflectance for a painted sheet or universal threshold in film thickness. The current renderer supplies dry-equivalent diffuse colour. [Threshold replay and Fresnel calculation](sheen.py) · [NIST water refractive index](https://www.nist.gov/publications/index-refraction-liquid-water)

## Wet-sheet deformation

Lee et al. measured Whatman Grade 1 strips of nominal dry thickness 180 µm. Saturated free strains were **1.56 ± 0.15% across the machine direction**, **0.32 ± 0.12% along it**, and **26.5 ± 2.2% through the thickness**. The last corresponds to about **47.7 ± 4.0 µm** of thickness increase at the nominal dry thickness. A fixed paper height map omits this evolving strain and the out-of-plane displacement it can induce when in-plane expansion is constrained. A rigid translation of the whole sheet, local thickening and bending against supports are different observables. [Measurements and Fig. 9](https://softmath.seas.harvard.edu/wp-content/uploads/2019/10/2016-14.pdf)

Figure 9 shows a suspended, end-constrained strip. We extracted the original raster photographs under the vector theory lines. The plot spans 20 mm horizontally and ±4 mm vertically per panel. We tracked the bright sheet, filtered the centreline and used its interior upper extent. Taking the end of the strip instead of the graph zero gives a second reading. The difference between these readings is registration sensitivity. Neither gives a statistical error bar. The strip has 20 mm half-span by symmetry; each panel measures the pictured half. [Digitisation code](measure.py) · [Figure and boundary conditions](https://doi.org/10.1063/1.4944659)

| Time (s) | Wet length in pictured half (mm) | Peak from axis (mm) | Peak from fixed-end level (mm) |
| ---: | ---: | ---: | ---: |
| 3.1 | 5 | 0.638 | 0.529 |
| 14.3 | 10 | 0.825 | 0.778 |
| 37.7 | 15 | 1.074 | 1.027 |
| 66.0 | 20 | 1.385 | 1.307 |

A fixed bed predicts zero displacement at every time. For the fully wet half-strip, the paper's small-strain estimate (1.956/π) × 20 mm × √0.0156 gives **1.56 mm**, roughly 0.17–0.25 mm higher than the photographic estimates. The strains and support conditions come from the same experiment. This calculation checks scale and the rigid-bed assumption. It supplies no measured buckling law for a taped or freely resting sized watercolour sheet. The existing [swelling benchmark](../../../reference/cases/strips/swelling.md) tests fibre uptake and thickness kinetics. This separate benchmark tests millimetre-scale shape. Coupling either to transport would require specifying restraints, directional wet strain, wet stiffness and, on a support, sheet contact.

## Replay

Run from the repository root with Python, NumPy, SciPy, Pillow and Poppler. Only project code, numerical readings and source fingerprints are stored here. The external photographs and PDFs can be reacquired for measurement.

```sh
curl -fL https://myartaspirations.com/wp-content/uploads/2022/03/How-to-make-a-watercolor-glazing-chart-step-3-1440x1350.jpg -o /tmp/glaze-order.jpg
curl -fL https://softmath.seas.harvard.edu/wp-content/uploads/2019/10/2016-14.pdf -o /tmp/wet-buckle.pdf
python3 research/studies/optics-deformation/measure.py /tmp/glaze-order.jpg /tmp/wet-buckle.pdf > /tmp/optics-bending.json
diff -u research/studies/optics-deformation/observations.json /tmp/optics-bending.json
python3 research/studies/optics-deformation/glaze_null.py --details
curl -fL https://arxiv.org/pdf/1909.09098v1 -o /tmp/fabriano-v1.pdf
python3 research/studies/appearance/measure_cavity_stage.py /tmp/fabriano-v1.pdf > /tmp/surface-stages.csv
diff -u research/studies/optics-deformation/surface-stages.csv /tmp/surface-stages.csv
python3 research/studies/optics-deformation/sheen.py
```

The JPG and beam PDF SHA-256 digests are enforced by the extractor. The Fabriano v1 PDF SHA-256 is `008e0d7568a57862441e5556900248256dfbf9a87b97a6e54ea2bc8883ac9ea6`.
