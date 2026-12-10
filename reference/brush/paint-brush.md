# Finite brush supply

A timed handle path feeds water and any number of colourants to the painting surface. Every increment leaves the finite brush inventory in its current mixture proportions. A lift interrupts transfer, a dwell can continue feeding the same spot, and moving the brush off the page leaves the undelivered load in the brush. The measurements constrain the pressed footprint. Transfer length, flow during a dwell and partial contact under depletion are working parameters. [Brush implementation](contact.py) · [Brush measurements](../../research/studies/marks/README.md#7-brush-height-and-footprint)

## Footprint from brush measurements

After `advance_to(t)`, `BrushStroke.contact_footprint` reports the flat root, trailing unit direction, width and longitudinal extent of the last integrated contact at that time. Positions and lengths are in mm. The pointed toe is the root plus the trailing direction times the longitudinal extent. The property returns `None` during a lift. The gallery uses this geometry to place the visible bristles on the wet mark. [Brush and paint comparison](../../examples/three_materials/three-materials.mp4) · [Stroke-by-stroke koi painting](../../examples/the_quiet_turn/the-quiet-turn.mp4)

Wang et al. photographed a brush pressed into a surface at a series of depths and fitted a moving footprint. Its flat root lags the handle, with a parabolic outline tapering away from that root in the trailing direction. The root stays at its last contact location until the moving handle exceeds the depth-dependent maximum lag. At first contact it trails along the stroke tangent, with a fixed positive-x writing direction if the first contact is stationary. A lift resets that memory. The v1 brush uses the depth fits from the earlier numerical transcription and Wang’s root-location rule. It uses instantaneous width and longitudinal extent because the original discrete width and drag relaxation depend on the authors’ control interval. [Wang et al., Fig. 3 and Eqs. 1, 6–9](https://arxiv.org/pdf/1911.08002v2) · [Original transcription and split](../../research/studies/marks/brush-points.csv)

| Observable | Source and fit | Depths omitted from fit (mm) | Mean signed error (mm) | RMS error (mm) |
|---|---|---|---:|---:|
| Contact width | Wang, linear in depth | 3, 6, 9, 12 | −0.185 | 0.710 |
| Maximum lag of the root | Wang, quadratic in depth. The thesis supplies the ordinate scale | 3, 6, 9, 12 | −0.761 | 1.134 |
| Longitudinal extent | Chen, linear in depth on the separate dimensioned curve | 4, 8, 12 | +0.945 | 1.655 |

The resulting footprint is a composite of two published brush calibrations. The original Wang drag ordinate lacks dimensions. Positive input depth is limited to their common range of 0–15 mm, and zero depth means lift. Negative fitted widths near zero are clipped at zero. At 4 mm depth, the footprint has 4.49 mm width, 1.87 mm maximum root lag and 5.81 mm longitudinal extent. All three reserved errors refer to contact-patch geometry before water spreads on the sheet. [Depth-by-depth replays](../../research/studies/marks/README.md#7-brush-height-and-footprint) · [Chen, Fig. 6](https://repository.gatech.edu/server/api/core/bitstreams/e359b083-c055-41f4-a9fd-9cd4bd9330eb/content)

## Turns and changes in brush pressure

A stroke can score the hand movement and the response of the tuft independently. The `movements` list addresses seconds on the original handle path. `start_s` and `end_s` bound each movement, and `at_s` selects its apex. Each window preserves its endpoint poses and duration. Score disjoint windows on continuous moving legs of the path. The solver produces the pause, retrace or pressure change inside the window. For a round bend or hook, the supplied positions describe that shape. [Five movements in two media](../../examples/brush_movements/brush-movements.png) · [Animated grid](../../examples/brush_movements/brush-movements.mp4) · [Implementation](movements.py)

| Movement | What the hand does in the reference | Evidence |
|---|---|---|
| `fold` · 折れ | Decelerate to the corner, stop in contact and press, then depart in the new direction. | [Nihon Shūji, illustrated lesson, p. 7](https://www.nihon-shuji.or.jp/assets/pdf/about/activity/NS_experience_book.pdf#page=8) |
| `return` · 折り返し | Ease onto a smaller contact, press lightly again, retrace a short section of the arriving line, then rejoin the outgoing stroke. | Yuasa demonstrates a slight overlap in the two reversals of る and a pause before the lower part of ゑ. [る](https://matsumotoshoeido-shodo.jp/blog/1234/) · [ゑ](https://matsumotoshoeido-shodo.jp/blog/1472/) |
| `round` · 曲がり | Follow the scored curve at steady tangential speed, carrying the chosen depth through the turn. A longer window gives a slower bend. | [Miyamoto, elementary brush-writing instruction](https://www.nichibun-g.co.jp/data/education/line/e-book/line10/HTML/index9.html) |
| `hook` · はね | Pause to gather the tip, then ease off along the scored hook. Score zero final depth for lift-off. | [Miyamoto, terminal strokes](https://www.nichibun-g.co.jp/data/education/line/e-book/line10/HTML/index9.html) |
| `press_lift` | Begin on the tip, press the belly onto the paper, then return to the tip. The three scored depths set the two ends and the broadest part of a leaf. | [Louise De Masi, photographed watercolour strokes](https://www.louisedemasi.com/tips/2024/1/15/watercolor-for-beginners-basic-brush-strokes-to-practice) |

The model controls penetration in mm. Dwell fractions, depth ratios and retrace length are illustrative. Takimoto measured five teachers writing with a size-4 mixed-hair brush. For the whole fold stroke in 和, the regular-script averages were 3.2 s and 383 gf peak load, compared with 2.0 s and 343 gf in semi-cursive script. The pressure history at the corner and its conversion to depth in our tuft remain open. [Takimoto, Table 1](https://www.jstage.jst.go.jp/article/jacse/23/0/23_31/_pdf/-char/ja#page=5)

With `turning_contact: true`, the bristles can gather as the handle moves back over them. The model tracks the footprint's area centroid as a proxy for the centre of force. It stays on the same paper point while the handle is within its maximum lag. The ratio of actual to maximum lag interpolates sections between a circle at zero extension and the existing parabolic contact at full extension. The upright diameter comes from the width fit. Karimov et al. describe slack and stretched contact and compare angular robot strokes with traced geometry. The circle, centroid proxy and interpolated sections are assumptions for this brush. Water and pigment still come from the finite reservoir. [Karimov et al., §§2.2–2.3 and 3.4](https://doi.org/10.3390/robotics13060094) · [Contact and conservation checks](../tests/test_turning_contact.py)

In 鳥啼歌 the annotations apply to the two reversals of る, three in ゑ, the fold and terminal hook in 鳥 and a rounded portion of の. The close-up compares the previous dry rendering, the changing footprint by itself and the footprint with scored movements. [Five-millimetre details](../../examples/torinaku/torinaku-turns.png) · [Stroke timings](../../examples/torinaku/render.py)

## Transfer and dry-brush texture

For a partly loaded brush, each bristle footprint uses the mean elevation of the cells it actually touches, weighted by contact area. This lets the tuft follow a broad hollow. Within that footprint a lower part of the paper receives less liquid than a crest. Only the part of the footprint on the page contributes to the support height. [Brush implementation](contact.py) · [Two-stroke scene](../../examples/paper_tooth/paper-tooth.json)

If the remaining water is M, its release obeys dM/dt = −a M (v+v₀) (W/6 mm) / L. Here v is handle speed, W is pressed width, a is the active contact fraction on the page, and L is a user-selected transfer length in mm. At full contact, the default L = 25 mm gives one e-fold of depletion over 25 mm for a 6 mm wide footprint with the dwell term disabled. The default dwell equivalent v₀ = 1 mm/s supplies water even without sideways movement. A filled brush transfers at the local uniform areal density assumed inside the measured parabolic boundary. There is no loss during complete lifts, and all colourants share the same finite-reservoir decrement.

With partial contact enabled, let *f* be the fraction of the brush's full water capacity still present. Define a dimensionless height offset *d* as local elevation minus footprint mean elevation, divided by the compliance scale. An optional prescribed fine-contact rank *r* adds *r* − 0.5 to *d*. The effective wet contact fraction is zero for an empty brush and otherwise equals **clip(*f* + (1 − *f*) *d* / *f*, 0, 1)**. A neutral surface receives the fraction *f*. A wet brush tolerates a larger hollow, and a nearly dry brush can skip the same hollow entirely. This is an effective transfer model. Both the fill sensitivity and the default 20 µm compliance scale are assumptions. The footprint measurements constrain brush geometry. [Matched landscape strokes before and after](../../examples/the_last_pool/salt-grass-contact-refinement.png)

For a faint continuous stroke, use fill to control contact and pigment concentration to set the strength of the mark. With neutral fine-contact rank, a sufficient condition for transfer everywhere inside the sampled footprint is **S f² > (1 − f) D**, where *S* is the compliance scale and *D* is the peak-to-valley range of the sheet. The footprint mean lies between those two heights, so the condition covers even the deepest possible hollow. Check the remaining fill at lift, when it is lowest. On the 0.5 µm RMS saltmarsh sheet, *D* is about 4.6 µm. At *S* = 20 µm, a remaining fill of 38% suffices on both meshes tested. The salt grass starts at 67% and finishes at or above 49%. These are settings for this generated sheet. [Dried brush-load comparison](../../examples/the_last_pool/salt-grass-soft-load.png)

Prior drawing comparisons found that imposing depletion across an entire drawing without reproducing refills overpredicted missing ink by 25.12 percentage points. Separate brush loads and a spatial contact diagnostic make those assumptions testable. A brush can add clean water and thereby release deposited pigment through the sheet kinetics. A separate painting action can lift available surface water and suspended pigment. Returning that pickup into a moving brush, selective pigment transfer, hair splitting and redipping a partially mixed brush remain extensions. [Evidence and dry-gap measurement](../../research/studies/marks/README.md#12-held-out-drawings-and-a-brush-size-comparison) · [Measured junction transitions](../../research/studies/sequence/README.md)

The [scaled turn comparison](../../research/studies/brush-turns/README.md) tests the two footprint modes against physical turns. A separate [moving pickup experiment](../../research/studies/brush-pickup/README.md) exercises bidirectional transfer.

### What published measurements constrain

Fumihiko Nagase measured the normal force on a paint-loaded Japanese detail brush (*mensō-fude*) for Kutani ceramic decoration. He lowered the upright brush onto an electronic balance in 1 mm steps. Reading the plotted markers in Fig. 4.5 gives about 7.3, 17.8 and 37 g of indicated load at 4, 8 and 12 mm of travel. Using 9.81 mN per gram, the interval stiffness ΔF/Δz is about **0.026 N/mm from 4 to 8 mm** and **0.047 N/mm from 8 to 12 mm**. These are estimates for the whole tested tuft under normal loading. The study reports the balance readings as a curve and offers a depth-squared approximation in Fig. 4.6. [Nagase (2007), §4.4.2, Figs. 4.5–4.6](https://dspace.jaist.ac.jp/dspace/bitstream/10119/3576/3/103paper.pdf#page=42)

Ronggeng Wang and colleagues tested synthetic PET/PBT brush fibres and varied their stiffness using glass reinforcement. Their three fibre moduli were 1.583, 4.621 and 6.936 GPa. In tests on paper the softer brushes held more liquid and released a smaller fraction. The authors used a 1 cm dip, 45° inclination and 30% deformation. This gives a measured trend for coupling a future brush material model to the reservoir. [Wang et al. (2021), Fig. 5, *Paint release control of brush*](https://doi.org/10.1063/5.0025665)

The current dry-contact length *S* describes how wet coverage changes with **local paper height**. For neutral fine-contact rank and fill 0 < *f* < 1, the model first predicts zero transfer at a hollow depth *h* = *S f*²/(1 − *f*) below footprint support. At *S* = 20 µm this is 10 µm at 50% fill and 0.22 µm at 10% fill. These are model predictions. A published stroke with measured fill and a contact or fresh-deposit map registered to paper topography in µm could constrain *S* directly. Multiple fills would also test the assumed dependence on *f*. Whole-tuft force measurements and single-fibre moduli constrain different mechanical quantities. The 20 µm value remains provisional.

## Numerical checks and use

The path is piecewise linear in physical time, position and contact depth. It is subdivided in distance, pressure and expected depletion. The midpoint parabolic patch is sampled in equal-area coordinates. For a point a fraction u of the distance from the flat root to the rear tip, the full transverse width is W√(1−u), giving the analytic centroid at 0.4 of the longitudinal extent. Samples outside the sheet retain their share of the brush inventory. The water decrement is integrated exactly over any portion of a fixed substep with its contact fraction held constant.

A stationary 6 mm deep patch has longitudinal and transverse standard deviations of 2.195 and 1.525 mm. The maximum absolute error across its two centre coordinates and its two standard deviations is 0.0292 mm on a 1 mm grid, 0.0070 mm on a 0.5 mm grid and 0.0021 mm on a 0.25 mm grid. The tests also compare against the analytic depletion over full, half and absent contact, check two species through lifts and overlaps, and split an identical path into 76 caller updates and extra collinear input samples. [Executable checks](../tests/test_paint_brush.py)

```python
from reference.brush.contact import BrushStroke

brush = BrushStroke((80, 120), .5,
                    [[0, 9, 12, 0], [1, 12, 13, 4], [4, 39, 15, 4], [5, 42, 15, 0]],
                    water_ug=2200, pigment_ug=[30, 8])
water, pigments = brush.advance_to(2.0)
# sheet is a PaintSheet with two colourants and the same spacing and shape.
sheet.add(water=water, pigment=pigments, layer="surface")
```

Run `python3 -m unittest reference.tests.test_paint_brush` for the checks and `python3 research/studies/marks/replay.py` to reproduce the original fit comparison.
