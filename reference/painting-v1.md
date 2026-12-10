# Painting reference v1

A single CPU model now takes a painting from the first water or brush contact to a dry, layered colour image. It supports ink and multiple watercolours on the same sheet. The example paints a four-colour flowering branch, dries the wash, adds ink over it, then rewets and lifts part of one flower. All three stages use the same transports, deposits and paper history. The sheet is 72 × 48 mm. Its timing, formation, doses and material coefficients describe a constructed example. [Example inputs](../examples/flowering_branch/flowering-branch.json) · [Movie](../examples/flowering_branch/painting-v1.mp4) · [Portable reference checkpoints](../examples/flowering_branch/flowering-branch-observations.csv)

![Final mark, two stages in painting it and the water in each layer at 20 seconds](../examples/flowering_branch/painting-v1.png)

An optional micrometre-scale height map now gives the surface film valleys and spill points. The same map changes where a partly depleted brush touches. Flat, shallow and deep sheets have been compared with identical finite water and pigment doses. [Paper-tooth comparison](paper/paper-tooth.md) · [Flat and textured brush strokes on film](../examples/paper_tooth/paper-tooth.mp4)

## The scope in one view

| Part of the painting | What v1 computes | Evidence, limits and next discriminator |
|---|---|---|
| Application | Timed handle paths with contact depth, an offset brush footprint, finite brush water and paint per species, partial contact, lifts and depletion. Alternatively, prescribe a drop, prewet region or measured stroke mask. | Reserved brush widths, offsets and longitudinal extents have RMS errors of 0.71, 1.13 and 1.65 mm. Transfer with speed, bristle splitting and refill history remain assumed. [Brush comparison](brush/paint-brush.md) |
| Paper and water | A mobile film exchanges water with a finite pore reservoir. Both move laterally. Pore mobility can depend on grain, spatial formation and accumulated deposit. Evaporation first consumes surface water, then draws on pore water. | On three Xuan papers the v1 transfer preserves the observed rankings of dry area and edge irregularity. Its areas are 26.58, 24.20 and 21.81 cm² against 24.5, 22.7 and 19.6 cm². Earlier coefficients therefore need rechecking when the surface model changes. [Transfer study](cases/painting/paint-transfer.md) |
| Pigments and material history | Every species moves with its carrier. Filtering at the surface, wet capture, optional surface dispersion, release and drying transfer material between measured inventories. The solver records where bound pigment last settled, at the surface or from the pore liquid. A blot takes only accessible surface liquid and its suspended colour. | After a stock-only refit the Japanese strip predicts 2.33 mm dilute dark rise against 20.2 ± 1.7 mm observed. The target ink contains unmeasured amounts of soot and binder. Use the common pale threshold, independent retained-mass evidence and depth-sensitive observations to discriminate between hypotheses. [Strip transfer](cases/painting/paint-transfer.md#japanese-strip) · [Soot evidence](../research/studies/strip/soot-evidence.md) |
| Watercolour washes and rims | The same two water stores can start at equal total load in a puddled, mixed or internally wet preparation. A prescribed pinned domain and spatial evaporation can drive pigment to a rim. | On Fabriano paper the pooled-to-internal diameter ratio is 1.43 against 6.53 measured. In the edge-enhanced dry drop, the fine-grid rim width is 0.026 stain radii against 0.159 measured and still narrows under refinement. The new static relief resolves cavities. Their wetting, dynamic contact-line motion and size-dependent pigment arrest still need testing against these observations. [Measurements and comparison](cases/painting/paint-washes.md) · [Radial profiles and prewet ratios](../examples/washes/paint-washes.png) |
| Colour and layering | A wavelength-dependent absorption and scattering model renders nine watercolours and an effective carbon ink under D65. Paints still wet together form a mixture. Previously dried local deposits form ordered glazes on rewetting. A released portion returns to the active mixture. Optional pore visibility changes the optical contribution of buried colour. | On 348 held-out watercolour mixtures the renderer gives 0.1093 spectral RMSE and mean 11.34 ΔE76. The calibration substrate, paints and measurement geometry are known. The conversion from physical deposit mass to optical depth is assumed. Ordered glaze spectra and wet gloss need separate observations. [Spectral model and tests](optics/paint-optics.md) |
| Complete marks | A scene can replay timed brush strokes or use prescribed stroke-shaped doses and compare the whole dry result. The reference exports physical fields and a rendered observation at each specified time. | On five held-out published drawings with supplied stroke masks v1 overpredicts width by 3.91 figure pixels and gives zero fish gaps against 12.71% observed. A simple Gaussian comparator scores better on the final images. The source omits handle paths, speed, pressure and ink load, which limits attribution to a particular component. [Whole-drawing results](cases/painting/paint-drawings.md) |

The dedicated moving-print solver still supplies the transient heat and moisture comparison on printing paper. The free-painting path uses prescribed evaporative demand. Bringing the thermal solver into painting would require reconciling heat storage and air exchange with two water reservoirs and the selected art paper. Fibre swelling has a separate measured transient. Binder chemistry, paper cockling, bristle-resolved pickup, wet specular reflection and device performance remain open. The reusable WebGPU library and the showcase belong to later project phases. [Thermal comparison](cases/printing/thermal-prints.md) · [Swelling measurements](cases/strips/swelling.md) · [Project direction](../docs/project-brief.md)

## Run a scene or embed the CPU model

From the repository root use Python 3.11+, NumPy, SciPy and Pillow. Matplotlib renders the scientific figures and FFmpeg encodes the film. The painting replay itself works offline with the bundled fitted palette.

```sh
OPENBLAS_NUM_THREADS=1 python3 -m reference.painting examples/flowering_branch/flowering-branch.json \
    --out /tmp/darkerink-branch --fields
diff examples/flowering_branch/flowering-branch-observations.csv /tmp/darkerink-branch/observations.csv
OPENBLAS_NUM_THREADS=1 python3 -m benchmarks.tools.refinement examples/flowering_branch/flowering-branch.json --jobs 2
OPENBLAS_NUM_THREADS=1 python3 -m examples.flowering_branch.render
```

The replay writes one PNG per observation, a JSON manifest with the complete scene, effective paper and colourant coefficients, gross supplies, remaining brush inventories, removed material and balance errors, and a compact CSV of physical masses. With `--fields`, each compressed NumPy archive includes water in each layer, suspended mass per layer and species, total bound mass, the part bound in pores and the physical and optically weighted glaze stacks. All mass fields are µg/mm². Masses integrate over square cell area. A field row increases down the page. Replay filenames use the observation index and the manifest carries its actual physical time. The CSV records reference values to six decimal places in µg. Grid or solver variants can compare at the same physical times. [Scene runner](painting.py) · [Numerical refinement driver](../benchmarks/tools/refinement.py)

```python
import json
from pathlib import Path
from reference.painting import Painting

scene = json.loads(Path("examples/flowering_branch/flowering-branch.json").read_text())
painting = Painting(scene)
painting.advance_to(20)
rgb = painting.image()
surface_water = painting.sheet.surface_water.copy()
ledger = painting.observe()
```

To supply an experimental source directly, `painting.apply(water_ug_mm2, {"carbon": pigment_ug_mm2})` adds scalar or cellwise loads at the current time. Set `layer="pore"` for absorbed liquid or `layer="deposit"` with zero water to initialise a dry mark. The scene format supports four actions.

| Action | Physical input and interpretation |
|---|---|
| `stroke` | Each point is [time in s, x in mm, y in mm, depth in mm]. Zero depth lifts the brush. Water and named pigment masses are initial finite inventories. Each stroke starts with the stated load. Same-time strokes can coexist. With `dry_contact`, paper formation and optional surface elevation determine which parts of a depleted brush touch. |
| `drop` | At `time_s`, spread a specified water mass and species masses over the disk at `center_mm` and `radius_mm`. Subpixel integration conserves the dose. A prescribed disk must fit inside the sheet. A brush crossing the boundary instead retains the undelivered fraction. |
| `prewet` | Apply a uniform areal water load to a rectangle or the whole sheet. For a pore application the free pore volume fills first and excess goes to the surface. |
| `lift` | Prescribe a disk and total water demand. The blot removes up to the locally available surface water with its current suspended concentration. Retained pigment can become available after rewetting and release. The removed mass has its own ledger. |

Actions at the same instant follow input order, following any brush transfer over the preceding interval. Observations at that instant include the impulses. The solver lands on scheduled input knots and observations. Intermediate user-requested stops can change the numerical time partition. An optional `on_step` observer samples already completed steps, as the movie does. [Action scheduling and optical history](painting.py) · [End-to-end boundary tests](tests/test_painting.py)

For example, this ink stroke stops and presses at a fold. Each movement addresses the original stroke clock in seconds. The same fields apply to watercolour. [Movement controls and sources](brush/paint-brush.md#turns-and-changes-in-brush-pressure)

```json
{"kind":"stroke","points":[[0,4,5,0],[0.3,6,5,1.5],[1.5,20,5,1.6],[2.4,20,13,1.5],[3,20,17,0]],
 "water_ug":800,"pigment_ug":{"carbon":100},"turning_contact":true,
 "movements":[{"kind":"fold","start_s":0.6,"at_s":1.5,"end_s":2.2}]}
```

### Setting paper tooth

To generate a physical height map, add `"relief": {"rms_um": 6.5, "wavelength_mm": 1.5, "seed": 31}` to the scene. RMS is the areal standard deviation of elevation on the continuous sheet. The lateral scale is in millimetres. The generator combines six waves with wavelengths from 0.65 to 1.6 times that scale and averages height over each simulation cell. Keeping the seed, page size and wavelength fixed gives the same specimen under mesh refinement. A coarse mesh smooths fine tooth. Omitting relief retains the original flat sheet. [Height generator](paper/relief.py)

For a measured map, use `"relief": {"elevation_um": [[8, 0, -4], [6, 1, -2]]}` with the actual raster of signed heights in µm. It covers the full `size_mm` rectangle in page order and can have a different resolution from the simulation. Values are source pixel averages. The runner uses area-overlap averaging, with piecewise-constant heights when expanding the pixels. A common offset cancels from the flow and contact. At water density 1 mg/mm³, a surface loading of 1 µg/mm² is a film 1 µm deep. Each `--fields` checkpoint includes `elevation_um` alongside `surface_water`, `pore_water` and the pigment arrays. For an exposed water surface add the height and film depth on wet cells. [Scene and map tests](tests/test_paper_relief.py)

Adjust `dry_contact_scale_um` to control how strongly a given elevation changes a depleted brush's contact. The default is 20 µm, an assumed compliance scale. The brush compares local elevation with the area-weighted mean under its moving footprint. This difference, the fine-contact pattern and the remaining fill determine the local fraction of wet contact. The water solver uses elevation directly. The figure uses a uniform dose to isolate transport. The lower stroke in the movie also responds to relief during brush delivery. [Controlled wash](paper/paper-tooth.md) · [Two-stroke inputs](../examples/paper_tooth/paper-tooth.json)

## Reading the inventories and the image

At 20 s the example holds **1,050 µg** of surface water and **12,239 µg** in pores. The original wash is fully dry by the 699 s observation. Applying the dark strokes and rewetting the first flower exercises deposited history on the same cells. The blot at 1,305 s asks for 500 µg of water. It recovers **475.48 µg** with 0.0646 µg of carmin and smaller amounts of the other pigments. At 2,200 s both waters and both mobile pigment fields are empty. Of **306.57 µg** retained pigment, **75.00 µg** last bound from the pore liquid. The synthetic scene uses a shared optical mass scale of 1.25 µg/mm² and counts pigment at both depths equally. [Scene inputs](../examples/flowering_branch/flowering-branch.json) · [Checkpoint data](../examples/flowering_branch/flowering-branch-observations.csv)

A dry glaze stores a subset of the bound inventory. Counting it a second time would artificially darken every overpaint. When part of a glaze releases, only its never-released share keeps its old optical position. Regions that stayed wet can mix while nearby dry areas retain their layer order. A cell wetted laterally and dried within a solver step still registers the wetting. Consecutive steps with transient wetting count as a single wet episode. Tests check physical versus optically weighted mass, wet mixtures versus dry overprints and finite source inventories. [History regressions](tests/test_painting.py) · [Transport and depth equations](transport/paint-transport.md)

The optional `pore_visibility` mapping, one fraction per paint, permits a direct optical sensitivity test without changing any transport. In an equal-mass control with 0.30 µg/mm² of carbon, a surface deposit renders as sRGB (144, 143, 147). With pore visibility set to 0.5, the same dry mass bound in pores renders as (186, 185, 190). The weighting is an observation assumption. The literature supports a dependence on pigment depth but supplies no transferable visibility fraction for the Japanese strip. For its existing common-flow, common-capture experiment, simply rescaling all dilute concentrations still leaves the dilute pale mask inside the stock one. [Measured depth evidence](../research/studies/strip/soot-evidence.md) · [Optics](optics/paint-optics.md)

Halving the time steps on the 0.4 mm grid changes the final image by **0.26** RMS levels per 8-bit RGB channel. At the finer step, halving the cell size to 0.2 mm changes it by **0.97** levels after averaging the fine cells over the coarse cells. The corresponding integrated absolute differences in the four final retained-pigment fields total **0.99 and 2.86 µg**. Immediately after blotting, the time refinement changes the surface-water distribution by **74.6 µg** in integrated absolute difference. Visually similar final marks can thus conceal larger intermediate field differences. The refinement driver reports every observation, species and balance. [Convergence replay](../benchmarks/tools/refinement.py)

## Subsequent research

The [research baseline](../research/baseline.md) records the completed investigations into the questions below and the remaining limits of the measurements. It includes the executable check against the original flowering-branch observations and new spatial checkpoints.

## Questions that motivated the comparisons

1. **Separate movement from visibility in Japanese ink.** Use the existing code to vary filtration and capture with formulation, and independently vary where the bound material is seen. Compare mass above immersion, the two thresholds and edge dimension. The companion kraft handsheets constrain relative dry-solids uptake, while the source units and different papers restrict absolute transfer. Tagged soot and binder or independently measured optical depth would strengthen this test. [Evidence and source pointers](../research/studies/strip/soot-evidence.md)
2. **Resolve contact-line arrest and connected surface water.** The Fabriano cold-press paper provides a radial profile and equal-water comparisons that separate these effects. Preserve the measured outer decline and finite peak width during grid refinement. The simple pinned-edge model puts substantial mass in the outer tenth while its peak narrows as cell size falls. Test a finite deposition width and the relief-dependent filling of surface cavities against both experiments. [Wash report](cases/painting/paint-washes.md) · [Published experiment](https://arxiv.org/abs/1909.09098)
3. **Recover source delivery before fitting whole drawings.** Recorded pen motion, contact, brush loading and refill history would distinguish missing brush gaps from subsequent paper spread. The public stroke masks and snapshots are enough to score existing hypotheses. The authors’ gated per-stroke data are a separate lead. [Whole drawings](cases/painting/paint-drawings.md) · [Public crossing and paper comparisons](../research/studies/sequence/README.md)
4. **Measure transfer across papers and optical geometry.** Keep the current whole-recipe split for dry mixtures. Separate pigment concentration, dry areal load, backing spectrum and the order of dry coats when a published dataset supplies them. Use the specialist heat case to assess any future temperature-driven evaporation implementation, then test it on art paper. [Spectral evidence](optics/paint-optics.md) · [Thermal evidence](cases/printing/thermal-prints.md)

These are proposals for subsequent work. The versioned inputs, field exports, numerical controls and measured failures give an efficient implementation several distinct comparison targets now. The reference code and fitted model parameters use MPL 2.0. The small CIE-derived display integration table carries its own CC BY-SA 4.0 attribution. The original swatches, papers and figure images stay external. [Optical data provenance](optics/paint-optics.md#replay-and-provenance) · [Project licence](../LICENSE)
