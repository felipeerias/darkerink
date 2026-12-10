# Gentle paper grain under crossed brushstrokes

The four columns compare the original synthetic tooth, two surfaces built from curved fibre bundles, and a surface derived from a scan of cold-pressed Terschelling paper. Each row matches the RMS height of the original tooth on the actual 48 × 48 mm simulation sheet. The nominal row labels match the earlier grid. Averaging height into 100 µm cells and cropping the original sheet gives sampled RMS heights of 0.239, 0.477, 1.91 and 6.21 µm. [Dry stroke grid](../../examples/crossed_strokes/fibre-grain-strokes.png) · [Height, slope and cross-sections](../../examples/crossed_strokes/fibre-grain-relief.png)

At 2 µm nominal height, the mixed fibres produced about as much fine-scale blue pigment variation as the original 0.5 µm tooth (4.9% and 4.1%). The patches of colour on the mixed surface were broader. On the directional sheet the blue took on a diagonal grain, while on the scanned sheet the pools ran mainly across the page. The table gives the measured fine-scale variation in dry blue pigment for every panel. [Per-panel measurements](../../examples/crossed_strokes/fibre-grain.csv)

| Nominal RMS height | Original tooth | Mixed fibres | Directional fibres | Scanned grain |
| ---: | ---: | ---: | ---: | ---: |
| 0.25 µm | 2.2% | 1.2% | 1.2% | 1.3% |
| 0.5 µm | 4.1% | 1.6% | 1.7% | 2.2% |
| 2 µm | 14.8% | 4.9% | 5.4% | 7.5% |
| 6.5 µm | 39.8% | 13.0% | 14.5% | 20.7% |

## How the sheets differ

The two procedural papers share one broad, gently rolling surface and the same positions, lengths and curvature of the fibre bundles. Each bundle follows a bowed, tapered curve with a median length of 2.25 mm before clipping to 0.7–4.5 mm. Smoothing across a 0.22 mm Gaussian standard deviation gives it rounded shoulders. The mixed paper has fibres laid at random angles. On the directional paper the fibres favour a 35° angle clockwise from the horizontal, with local variation and occasional crossing fibres. The 50 µm native raster is area-averaged onto the transport mesh. These ridges represent the collective surface relief of fibres at the resolved scale. Fibre widths measured on real art papers can be well below a single simulation cell. [Generator](fibres.py) · [Paper microscopy and scale comparison](paper-relief-audit.md)

The fourth column uses the relative-height channel of a Terschelling cold-press map from the NTU *Substrate profiles for MNPR* dataset. Its pattern comes from scans taken in two directions and subsequently edited into a seamless map. We assigned a 48 mm width to a single 960-pixel crop, applied 0.35 mm Gaussian smoothing, then area-averaged it to the same mesh. Its chosen scale and RMS heights are experimental parameters. The archive does not establish absolute elevation for that sheet. The compact crop is included for offline replay. [Source and permissions](../../research/studies/appearance/terschelling-relative-height.txt) · [MNPR dataset](https://doi.org/10.21979/N9/HI7GT7) · [Authors’ extraction procedure](https://mnpr.artineering.io/substrates/extraction-tutorial)

| Surface at 1.91 µm sampled RMS | RMS slope, rise/run | 95th percentile slope | Grain direction |
| --- | ---: | ---: | --- |
| Original tooth | 1.03% | 1.84% | Weak, near horizontal |
| Mixed fibres | 0.40% | 0.71% | Nearly isotropic |
| Directional fibres | 0.40% | 0.73% | 36° clockwise |
| Scanned grain | 0.59% | 1.05% | 8° clockwise |

The slope values use both components of the surface gradient. The relief grid's grey detail shows the signed slope along a single lighting direction on a common scale. The direction in the table is the axis with the smallest mean squared height gradient. Its perpendicular-to-parallel gradient variance ratio was 1.03 for mixed fibres, 2.13 for directional fibres, and 2.20 for the scanned grain. The scanned pattern's orientation refers to the image coordinates. [Geometry measurements](../../examples/crossed_strokes/fibre-grain.csv)

## Replaying the strokes

Each run uses the same ultramarine and lemon-yellow brush doses, stroke timing, paper backing, pigment coefficients and 0.25× surface mobility. The dry stroke grid therefore varies only the bed that carries the surface water and pigment. The faint optical grain in the unpainted margins is common to every panel. Blue pigment variation is measured on dry mass in a 4 × 3 mm blue-only patch, after subtracting a 0.4 mm Gaussian local average. Each replay checks the supplied doses, water balance, complete drying and final inventory for both pigments. [Replay](../../examples/crossed_strokes/grain_grid.py) · [Measurement definitions](paper-relief-audit.md#same-height-different-slopes)

```sh
OPENBLAS_NUM_THREADS=1 python3 -m examples.crossed_strokes.grain_grid --jobs 4
```

To use either procedural paper in an existing reference painting, generate the map at the scene's physical size. This example assigns 2 µm RMS on the native grid before the runner area-averages it to its cells. Omitting the angle selects mixed fibres.

```python
from reference.paper.fibres import fibre_surface

surface = fibre_surface(*scene["size_mm"], seed=31, grain_angle_deg=35)
scene["relief"] = {"elevation_um": (2.0 * surface).tolist()}
```

## Generating the scanned grain

The seeded cold-press generator makes fresh arrangements of ridges and shallow hollows. It uses nine coefficients fitted once to the upper half of the Terschelling relative-height crop. At generation time it draws noise across a sheet of the requested size, weights its wavelengths and directions to reproduce the measured grain, and adjusts its height distribution to reproduce the slight asymmetry between peaks and hollows. The seed determines where those features fall. The generator runs offline with the fitted coefficients alone. [Generator](coldpress.py) · [Scanned and generated relief](../../examples/crossed_strokes/generated-coldpress-relief.png) · [Crossed strokes on all three sheets](../../examples/crossed_strokes/generated-coldpress-strokes.png)

The lower half of the crop gave a separate check. Each half was smoothed independently, with a 1.4 mm margin discarded. We compared matching 45.2 × 21.2 mm windows at 100 µm per cell and 1.91 µm RMS height. The low pockets below the 25th height percentile were identified by edge-to-edge cell connectivity, excluding pockets touching the window boundary. Their median area was somewhat smaller on the generated sheets. These measurements describe the effective geometry at the horizontal and vertical scales chosen for the earlier grid. [Fit and checks](../../research/studies/appearance/fit_coldpress.py) · [Scan provenance](../../research/studies/appearance/terschelling-relative-height.txt)

| Check on a separate patch | Scanned grain | Generated, seed 31 | Generated, seed 32 |
| --- | ---: | ---: | ---: |
| RMS slope | 0.601% | 0.609% | 0.598% |
| Ridge direction, clockwise from horizontal | 9.5° | 8.3° | 8.1° |
| Horizontal / vertical correlation length (mm) | 0.827 / 0.529 | 0.860 / 0.515 | 0.872 / 0.539 |
| Interior low pockets | 146 | 154 | 140 |
| Median pocket area (mm²) | 0.565 | 0.445 | 0.460 |

With the original brush doses and 0.25× surface mobility, the 0.5 µm nominal tooth produced 2.15% fine blue pigment variation on the scanned control and 2.56% and 2.45% on the two generated sheets. At 2 µm the corresponding values were 7.48%, 9.41% and 8.56%. Both seeds gave somewhat more mottling in the measured patch. [Stroke measurements](../../examples/crossed_strokes/generated-coldpress.csv)

The working paper for new painting studies uses this generator at **0.5 µm RMS**. *Switchwater* sets that height after averaging to its transport grid. For the scene height-map input below, the multiplier sets the native-grid RMS and cell averaging can reduce it slightly. [Switchwater painting](../../examples/switchwater/switchwater.png) · [Paper and lighting setup](../../examples/switchwater/render.py)

```python
from reference.paper.coldpress import coldpress_surface

surface = coldpress_surface(*scene["size_mm"], seed=32)
scene["relief"] = {"elevation_um": (0.5 * surface).tolist()}
```

```sh
OPENBLAS_NUM_THREADS=1 python3 -m research.studies.appearance.fit_coldpress
OPENBLAS_NUM_THREADS=1 python3 -m examples.crossed_strokes.grain_grid --generated --jobs 4
```
