# Crossed strokes and paper grain

| Output | What to look for | Evidence |
|---|---|---|
| [Crossed blue and yellow strokes · MP4](crossed-strokes.mp4) · [Dry comparison · full-HD PNG](crossed-strokes.png) | Follow the same wet-on-wet crossing on flat white paper and on a white sheet with fibre relief. Both enlarged views show the crossing without the brush. | [Paper appearance control](crossed-strokes-controls.png) · [Simulation and replay](replay.py) |
| [Paper tooth and paint flow · PNG](tooth-fluidity.png) · [Magnified crossings](tooth-fluidity-detail.png) | Compare the same two dry strokes across four tooth heights and three surface mobilities. The outline marks the earlier textured setting. | [Per-cell measurements](tooth-fluidity.csv) · [Replay](flow_grid.py) |
| [Fine tooth and flow grid · PNG](tooth-fluidity-fine.png) · [Magnified crossings](tooth-fluidity-fine-detail.png) | Sixteen dry crossings in quarter increments. Rows run from 0.25 to 1 µm tooth and columns from 0.25× to 1× surface mobility. The outline marks the 0.75 µm, 0.25× reference. | [Per-cell measurements](tooth-fluidity-fine.csv) · [Replay](flow_grid.py) |
| [Crossed strokes on paper grain](fibre-grain-strokes.png) · [Relief comparison](fibre-grain-relief.png) | Mixed or directed fibre bundles and a scan-derived cold-press pattern carry the same brush loads at four matched heights. | [Surface construction and replay](../../reference/paper/fibre-grain.md) · [Measurements](fibre-grain.csv) |
| [Scanned and generated cold-press grain](generated-coldpress-relief.png) · [Crossed strokes](generated-coldpress-strokes.png) | Two seeds generate fresh arrangements of the scanned sheet’s ridges and hollows. All three papers receive identical brush doses at two matched tooth heights. | [Fit and replay](../../reference/paper/fibre-grain.md#generating-the-scanned-grain) · [Measurements](generated-coldpress.csv) |

The tooth and paint flow grid uses the crossed strokes below. Each case receives the same timed brush doses, the same pigment binding rates and the same faint optical paper grain. Down each column only the vertical amplitude of the fibre relief changes. The row labels give nominal native-sheet RMS heights in µm. The CSV also gives the realised RMS after sampling the 48 mm crop at 10 cells/mm. Across each row the surface-water spreading coefficient takes values of 0.275, 1.1 and 4.4 mm²/s. This provides a relative fluidity control for surface flow. All twelve cases share pore transport, infiltration and evaporation settings. Converting the flow settings to viscosity in mPa·s would require calibration for the liquid and paper.

At 1× mobility the fine-scale blue pigment variation progresses from 0.73% on flat paper through 7.81% and 18.57% to 47.34% on the deepest tooth. The blue arm’s RMS width stays within 0.01 mm of 1.93 mm across these four heights. Faster flow widens the strokes and increases mottling on each raised surface. At the deepest tooth and fastest flow, halving the transport time step changed the variation from 57.24% to 57.38% and the width from 2.171 to 2.176 mm. The earlier finer mesh gave 49.50% at the outlined 1× setting.

In the crossing comparison a horizontal ultramarine stroke is followed by a vertical lemon-yellow stroke. A single brush calculation supplies identical water and pigment maps to both sheets on each frame. Both use the gradient study’s paper and binding parameters, with the yellow-ochre transport rates serving as an illustrative proxy for lemon yellow. The 48 × 48 mm sheets have the same mean neutral reflectance, 15 simulation cells per millimetre and the same drying schedule. The textured case uses a crop of the gradient study’s fibre relief. The movie shows the diffuse colour of the pigment currently in each cell.

The four-panel control holds the dry pigment field fixed across each row and changes the visible paper backing. Comparing the two images in either column shows what the surface relief did to the pigment. Both pigments move with surface and pore water. Their independent surface dispersion coefficient is zero, as in the earlier gradient trial. The detail crops preserve the simulated pixel values.

The two sheets each received 4.41 µL of water, 44.08 µg of ultramarine and 62.45 µg of lemon yellow. Both were dry by 67.5 simulated seconds. The following measurements use the blue arm 14–18 mm from the left edge. The grain measurement uses its interior, 22.5–25.5 mm from the top, and subtracts a Gaussian local mean with a 0.4 mm standard deviation. The width uses the full transverse pigment profile in the same strip.

| Blue arm measurement | Brush input | Dry, flat | Dry, textured |
|---|---:|---:|---:|
| Fine-scale RMS variation in pigment mass / mean mass | 1.23% | 0.74% | 49.50% |
| Transverse RMS width | 1.752 mm | 1.930 mm | 1.921 mm |

On uniform white, the fine-scale luminance variation in the dry blue arm was 0.45 levels out of 255 for flat transport and 27.52 levels for transport over fibre relief. Switching on the visible grain gave 0.58 and 27.66 levels respectively. The sharp appearance comes mainly from where water leaves the pigment. These measurements describe this simulated brush load and paper relief. Halving the transport step gave blue pigment variations of 0.73% and 49.55% and widths of 1.930 and 1.922 mm. Run `python3 -m examples.crossed_strokes.replay --check-refinement` to reproduce this check with the same brush doses.

## Replay

Run from the repository root.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m examples.crossed_strokes.flow_grid --jobs 3
python3 -m examples.crossed_strokes.flow_grid --fine --jobs 3
python3 -m examples.crossed_strokes.replay
python3 -m examples.crossed_strokes.grain_grid --jobs 3
python3 -m examples.crossed_strokes.grain_grid --generated --jobs 3
```
