# Water and ink on paper

The v1 painting model and the specialist benchmarks each generate their own figures and films. The timers show physical model time. Published comparisons identify which material and observable each coefficient can describe. [Full scope and results](../painting-v1.md)

| Output | What to look for | Evidence and replay |
|---|---|---|
| [Copper in the Current · film, 2 min 30 s](copper-in-the-current.mp4) · [Dry octopus · PNG](copper-in-the-current.png) | A reaching arm crosses a patch of cool light while the near arm curls back under the web. Watch the short strokes that turn copper into violet. | [References and replay](#copper-in-the-current) |
| [After the Rain · film](after-the-rain.mp4) · [Dry hibiscus · PNG](after-the-rain.png) | Three pink and coral pulls open each petal. A darker charge gathers in the throat before the anthers and five stigma pads go on. | [Flower references and replay](#after-the-rain) |
| [Five brush movements · HD grid](brush-movements.png) · [Animated grid](brush-movements.mp4) | Compare a fold, reversal, rounded bend, hook and press-and-lift stroke in carbon ink and ultramarine. Each pair shares the same handle path and timing. | [Sources and controls](../paint-brush.md#turns-and-changes-in-brush-pressure) · [Simulation and replay](../brush_movements_view.py) · [Turns in the poem](torinaku-turns.png) |
| 鳥啼歌 · [Mixed-script film](torinaku-mixed.mp4) · [Dry sheet](torinaku-mixed.png) · [Hiragana film](torinaku-kana.mp4) · [Dry kana sheet](torinaku-kana.png) | Read each sheet down the rightmost column first. Follow the eleven strokes of 鳥 in the mixed text or the single turning stroke of ゑ in the kana text. | [Stroke data and attribution](../data/torinaku/README.md) · [Brush gestures and simulation](../torinaku_movie.py) |
| [The Last Pool · MP4](the-last-pool.mp4) · [Dry landscape · HD PNG](the-last-pool.png) | A grey heron stands in a tidal channel. Watch the reflected sky develop, then the hills, sedges and broken reflections. | [Salt grass with two brush loads](salt-grass-soft-load.png) · [Brush paths and pigment loads](../saltmarsh_strokes.py) · [Simulation and rendering](../saltmarsh_movie.py) |
| [Switchwater · MP4, 36 s](switchwater.mp4) · [Dry painting · HD PNG](switchwater.png) | Seven fluid washes meet wet-on-wet. Eight lower-flow foreground marks cross the dry wash, including opposed blue and vermilion zigzags. | [Stroke endings, before and after](switchwater-lift-detail.png) · [Brush paths and palette](../switchwater_strokes.py) · [Simulation and rendering](../switchwater_movie.py) |
| [Scanned and generated cold-press grain](generated-coldpress-relief.png) · [Crossed strokes](generated-coldpress-strokes.png) | Two seeds generate fresh arrangements of the scanned sheet’s ridges and hollows. All three papers receive identical brush doses at two matched tooth heights. | [Fit and replay](../fibre-grain.md#generating-the-scanned-grain) · [Measurements](generated-coldpress.csv) |
| [Crossed strokes on paper grain](fibre-grain-strokes.png) · [Relief comparison](fibre-grain-relief.png) | Mixed or directed fibre bundles and a scan-derived cold-press pattern carry the same brush loads at four matched heights. | [Surface construction and replay](../fibre-grain.md) · [Measurements](fibre-grain.csv) |
| [Fine tooth and flow grid · PNG](tooth-fluidity-fine.png) · [Magnified crossings](tooth-fluidity-fine-detail.png) | Sixteen dry crossings in quarter increments. Rows run from 0.25 to 1 µm tooth and columns from 0.25× to 1× surface mobility. The outline marks the 0.75 µm, 0.25× reference. | [Per-cell measurements](tooth-fluidity-fine.csv) · [Replay](../tooth_fluidity.py) |
| [Paper tooth and paint flow · PNG](tooth-fluidity.png) · [Magnified crossings](tooth-fluidity-detail.png) | Compare the same two dry strokes across four tooth heights and three surface mobilities. The outline marks the earlier textured setting. | [Per-cell measurements](tooth-fluidity.csv) · [Replay](../tooth_fluidity.py) |
| [Crossed blue and yellow strokes · MP4](crossed-strokes.mp4) · [Dry comparison · full-HD PNG](crossed-strokes.png) | Follow the same wet-on-wet crossing on flat white paper and on a white sheet with fibre relief. Both enlarged views show the crossing without the brush. | [Paper appearance control](crossed-strokes-controls.png) · [Simulation and replay](../crossed_strokes.py) |
| [Three gradients and a water drop · MP4](gradients-and-water.mp4) · [Dry sheet · full-HD PNG](gradients-and-water.png) | Watch the brush fade from ultramarine to bare paper, then blend two pairs of colours. A close-up follows a single clear-water drop on the dry rose–violet edge. | [Brush paths and loads](../gradient_strokes.py) · [Paper grain](../gradient_paper.py) · [Film replay](../gradient_movie.py) |
| [Three strokes, one gesture · MP4](three-materials.mp4) | Three loaded brushes touch down together on identical paper patches. Watch the contact widen and lift, then follow the share of each pigment still moving or bound at the surface or in the pores. | [Material settings and replay](../three_materials_movie.py) |
| [The Quiet Turn · MP4](the-quiet-turn.mp4) · [Final painting · full-HD PNG](the-quiet-turn.png) | A broad pull bends into each koi’s body. Separate strokes flick out the fins and tails, lay in the colour and add the eyes, barbels and ripples. The still shows the dry painting. | [Stroke score](../koi_strokes.py) · [Film replay](../koi_movie.py) |
| [Paper tooth, water and dry pigment · PNG](paper-tooth.png) | The same uniform wash on flat, shallow and deep sheets. The height, film and dry deposit maps show how much moves into the lowest quarter of the sheet. | [Numerical comparison](../paper-tooth.md) |
| [Brush marks on flat and toothed paper · MP4](paper-tooth.mp4) | Follow a full brush and a partly depleted brush on the same paths. The upper panels show surface water, and the lower paint panels show its dry-equivalent colour. | [Replayable scene](../scenes/paper-tooth.json) · [Brush contact](../paint-brush.md) |
| [Ink and watercolour on one sheet · PNG](painting-v1.png) | A four-colour flowering branch before and after overpainting. Water on the surface and inside pores is shown at the same time and scale. | [Scene](../scenes/flowering-branch.json) · [V1 results](../painting-v1.md) |
| [Painting, rewetting and lifting · MP4](painting-v1.mp4) | Follow finite-load strokes, deposition, drying and the removal of surface liquid. The wet frames show diffuse colour if dried in place. | [Replay and field outputs](../painting-v1.md#run-a-scene-or-embed-the-cpu-model) |
| [Watercolour on dry and prewetted Fabriano paper · PNG](paint-washes.png) | Compare the simulated and measured radial profiles and equal-water diameter ratios across three preparations. | [Wash comparison and regeneration](../paint-washes.md) |
| [Water and temperature on a moving print · PNG](moving-print.png) | Water and temperature occupy different regions of the same sheet. Alongside the two maps are measured and predicted profiles, the complete reserved 500 Hz cooling history, and the coldest position in the 300 Hz print. | [Thermal comparison](../thermal-prints.md) · [Infrared observations](../../studies/reference/print-geometry/infrared-transients.md) |
| [Dry Japanese ink strips · PNG](japanese-strips.png) | Virtual scans of stock and diluted ink share a millimetre scale. Compare dark rise, extra pale extent and edge dimension with the mean and variation of five measured strips per preparation. | [Strip comparison](../japanese-ink.md) · [Published endpoints](../../studies/japanese-ink-strip/observations.toml) |
| [Fifty-microlitre ink drops on three Xuan papers · PNG](finite-drops.png) | The same dose leaves different dry stain areas and contours. Qianlong sets the model coefficients, while Bamboo and Jingpi supply the two cross-paper checks. | [Drop comparison](../finite-ink-drops.md) · [Source observations](../../studies/reference/marks/README.md) |
| [From an ink bath to a dry strip · MP4, 15 s](strip-immersion.mp4) | Four synchronised views show the stock strip's water, mobile solids, deposited solids and tone if dried. The timer marks 60 s withdrawal and advances faster through drying. | [Model and optical assumptions](../japanese-ink.md) |
| [Clean water on a dry ink stroke · MP4, 7.5 s](rewetting.mp4) | Both formulations develop a water halo. Only the formulation allowed to release ink shows a visible extension beyond the original stroke. The photographs provide a qualitative endpoint and the dose and elapsed time are assumed. | [Rewetting comparison](../finite-ink-drops.md#clean-water-on-a-dry-stroke) |

## Copper in the Current

An oversized copper mantle leads into eight arms at different depths. Two run out of the frame, one folds behind the eye, and the front arm turns back into a tight coil. The pale cups appear in short stretches where an underside rolls towards the light. Two photographs supplied anatomical cues for this invented pose. The Monterey Bay Aquarium close-up shows the low eye above a stretched web. The side view in the iNaturalist guide shows the sac behind the head and the way a raised arm exposes its suckers. [Aquarium close-up](https://www.montereybayaquarium.org/wallpaper/giant-pacific-octopus-wallpaper) · [Side view](https://www.inaturalist.org/photos/622390)

In Monet’s *Water Lilies* (1906), patches of reflected sky run through clusters of warmer, shorter marks. At La Grenouillère in 1869, Monet and Renoir painted the same water with different rhythms of light and dark. Here a pale blue wash joins the open water. Short touches of jade, lilac and ochre break it up. Some of those same colours return on the octopus, especially where a copper arm turns into shadow. Gaps between transparent strokes carry the light. [Monet’s *Water Lilies*](https://www.artic.edu/artworks/16568/water-lilies) · [Monet’s *La Grenouillère*](https://www.metmuseum.org/art/collection/search/437135) · [Renoir’s *La Grenouillère*](https://collection.nationalmuseum.se/en/collection/item/19486/)

All 534 gestures use the existing pressure-driven round brush with a finite load. On the 96 × 64 mm sheet, its widest contact is 5.71 mm. Each arm takes several passes, with a lift and a fresh load between them. A pale cross-wash starts on damp, generated cold-press paper with 0.5 µm RMS relief. Pigment moves and binds during each wet group, and the group dries before the next glaze. The film accelerates the preparatory washes and many of the water marks. The PNG and the film’s closing hold show the same dry sheet, simulated at 768 × 512 cells and exported at 1920 × 1280. [Brush paths and palette](../octopus_strokes.py) · [Simulation and film export](../octopus_movie.py)

```sh
OPENBLAS_NUM_THREADS=1 python3 -m reference.octopus_movie
```

## After the Rain

One open Chinese hibiscus leans out from a leafy branch. The ruffled margins and colour differ on each of its five petals. The column crosses the face of the flower, with short gold anthers along its sides and five carmine stigma pads near the tip. Gabriel De Aza’s frontal photograph shows the petal overlap and dark eye. The oblique view from I.E.S. Universidad Laboral shows the depth of the cup. Giuliano Maiolini’s pale flower in the NC State collection shows how much light a fold can catch beside the red throat. The composition, silhouettes and brushwork were drawn for this painting. [Frontal flower](https://commons.wikimedia.org/wiki/File:Hibiscus_rosa_-sinensis.jpg) · [Oblique flower](https://unilaboralbiodiversidad.wordpress.com/2016/10/12/hibiscus-rosa-sinensis/) · [NC State flower gallery](https://plants.ces.ncsu.edu/plants/hibiscus-rosa-sinensis/)

The paper is 80 × 60 mm with 0.5 µm RMS cold-press relief. The broad washes use prescribed brush loads. Each petal receives three overlapping curved pulls from lip to throat, with more carmine at the base and diluted paint over the folded edge. On the supporting leaves, the flower’s silhouette guides the negative painting. A narrow reserve in the petal washes leaves light for the projecting column. Short strokes of fresh water open two petal folds while they are still wet. The existing pressure-driven brush paints those accents, the stems and the pollen. All marks pass through the reference sheet’s water and pigment transport and spectral colour calculation. The film compresses drying between passes. Its final hold and the PNG come from the same dry sheet, simulated at 960 × 720 cells and exported at 1920 × 1440. [Brush paths](../hibiscus_strokes.py) · [Wash and film replay](../hibiscus_movie.py)

```sh
OPENBLAS_NUM_THREADS=1 python3 -m reference.hibiscus_movie
```

## Regenerate the gallery

The mixed-script 鳥啼歌 sheet follows the Noto Sans JP preview, including 栄えて and 帆船群れゐぬ. The second sheet follows the 48-hiragana specimen used by type designer 今田欣一. It preserves ゐ, ゑ and the unvoiced base kana. Each sheet has four verses, with space inside each verse for the break after seven morae. [Mixed-script font specimen](https://fontsource.org/fonts/noto-sans-jp/) · [Hiragana specimen](https://typekids.hatenablog.jp/entry/2020/07/01/130139)

Each numbered KanjiVG centreline drives one pressure-controlled contact. The brush lifts between strokes and shares a finite ink supply throughout each character. Timing and pressure are authored. The ink uses the stock Japanese strip ink’s 14.5% nonvolatile solids and the reference carbon optics and capture settings. The paper is the generated 0.5 µm RMS cold-press surface. Intersecting strokes meet wet within each character and drying time between characters is compressed. The 936 × 1664 simulation grid is enlarged to 1080 × 1920 for both exports. The stroke geometry, both poem films, their two final sheets and the two Torinaku corner-detail PNGs carry CC BY-SA 3.0. [Japanese ink measurements](../japanese-ink.md) · [KanjiVG attribution and licence](../data/torinaku/README.md)

The earlier pressure trial replays the original turns in ゑ, る and 鳥. The first detail renders all the solids delivered directly by the brush at their landing positions. The second renders the deposit after transport and drying with the same carbon optics. In the 5 mm detail for ゑ, 139 of 171 cells that dried grey were already visibly inked on contact. For る the count was 126 of 156, and for 鳥 it was 77 of 111. Here grey means a mean 8-bit RGB value of 130–220 and visibly inked means 230 or darker. The last detail tests one alternative gesture, reducing contact depth by up to 62% around the chosen turn while keeping the handle path, timing, initial load and material settings fixed. The angular fold in 鳥 also becomes thinner in this trial. [Corner details](torinaku-corners.png) · [Replay and measurement](../torinaku_corners.py)

The current poem adds a changing footprint and scores the hand’s motion in four characters. At the two illustrated kana reversals the footprint compacts as the handle comes back over the tuft. This accounts for most of the visible reduction in the grey fan. The additional light re-press and short retrace have a smaller effect on the final silhouette. The fold in 鳥 retains a broad descending stroke. [Compare the three dry turns](torinaku-turns.png) · [Technique sources and model assumptions](../paint-brush.md#turns-and-changes-in-brush-pressure)

```sh
OPENBLAS_NUM_THREADS=1 python3 -m reference.torinaku_movie mixed
OPENBLAS_NUM_THREADS=1 python3 -m reference.torinaku_movie kana
OPENBLAS_NUM_THREADS=1 python3 -m reference.torinaku_corners
OPENBLAS_NUM_THREADS=1 python3 -m reference.torinaku_corners --movements
OPENBLAS_NUM_THREADS=1 python3 -m reference.brush_movements_view
```

*The Last Pool* uses 125 pressure-controlled brush strokes on an 80 × 45 mm sheet of generated cold-pressed paper with 0.5 µm RMS relief. Four passes dry in sequence. Surface mobility runs at 4× for the sky and reflected light, 1.3× for the land, 0.45× for water and bank details, and 0.25× for the heron and reeds. Partly loaded brush strokes catch the paper ridges in the salt grass. The frames show paint moving during contact, between gestures and through accelerated drying. Both exports share the 640 × 360 transport grid, enlarged to 1920 × 1080.

In the current film the eleven salt-grass strokes start with the brush two-thirds full and one-quarter of the previous pigment concentration. The lowest fill at lift is 49.5%. Every sampled cell in the brush sweep receives pigment, both at 8 and at 16 cells/mm. At film resolution, the 5th and 95th percentiles of the pigment dose are 95.9% and 104.5% of the corresponding flat-paper dose. These figures describe fresh brush transfer. The comparison shows the dried banks. [Compare the two brush loads](salt-grass-soft-load.png)

Earlier contact trials used the two left-bank strokes at 0:58. The original contact rule missed 346 of the 942 cells under the unrestricted brush sweep. Revising the rule gave coverage in all 942 cells at the original 56% starting fill. At 10% fill, 16.9% received zero pigment, rising to 18.0% on the finer mesh. [Earlier deposit diagnostic](salt-grass-contact-comparison.png) · [Effect of revising the contact rule at fixed load](salt-grass-contact-refinement.png)

```sh
OPENBLAS_NUM_THREADS=1 python3 -m reference.saltmarsh_movie
```

*Switchwater* uses the seeded cold-press generator (seed 31) on an 80 × 45 mm page. RMS tooth height is 0.5 µm after averaging to the 0.1 mm transport grid. The same relief catches a low side light on the warm-white sheet. All 15 strokes use one brush at a working depth of 2.6 mm, giving a 2.86 mm wide footprint through the body of each stroke. The hand keeps moving while it eases the depth to zero over the last 5.41 mm or the final 35% of the path, whichever is shorter. The narrowing contact leaves a painted tip. Water and pigment loads differ between brushfuls. The background uses 4× surface mobility (4.4 mm²/s), then dries before the foreground is laid over it at 0.25× (0.275 mm²/s). Wet strokes within each pass exchange water and pigment. The dried background contributes its spectrum beneath the foreground glaze. The 24 fps film accelerates during drying. The final PNG and film are displayed at 1920 × 1080 from the same 800 × 450 simulation. [Paper generator and fit](../fibre-grain.md#generating-the-scanned-grain)

```sh
OPENBLAS_NUM_THREADS=1 python3 -m reference.switchwater_movie
```

The tooth and paint flow grid uses the crossed strokes below. Each case receives the same timed brush doses, the same pigment binding rates and the same faint optical paper grain. Down each column only the vertical amplitude of the fibre relief changes. The row labels give nominal native-sheet RMS heights in µm. The CSV also gives the realised RMS after sampling the 48 mm crop at 10 cells/mm. Across each row the surface-water spreading coefficient takes values of 0.275, 1.1 and 4.4 mm²/s. This provides a relative fluidity control for surface flow. All twelve cases share pore transport, infiltration and evaporation settings. Converting the flow settings to viscosity in mPa·s would require calibration for the liquid and paper.

At 1× mobility the fine-scale blue pigment variation progresses from 0.73% on flat paper through 7.81% and 18.57% to 47.34% on the deepest tooth. The blue arm’s RMS width stays within 0.01 mm of 1.93 mm across these four heights. Faster flow widens the strokes and increases mottling on each raised surface. At the deepest tooth and fastest flow, halving the transport time step changed the variation from 57.24% to 57.38% and the width from 2.171 to 2.176 mm. The earlier finer mesh gave 49.50% at the outlined 1× setting.

In the crossing comparison a horizontal ultramarine stroke is followed by a vertical lemon-yellow stroke. A single brush calculation supplies identical water and pigment maps to both sheets on each frame. Both use the gradient study’s paper and binding parameters, with the yellow-ochre transport rates serving as an illustrative proxy for lemon yellow. The 48 × 48 mm sheets have the same mean neutral reflectance, 15 simulation cells per millimetre and the same drying schedule. The textured case uses a crop of the gradient study’s fibre relief. The movie shows the diffuse colour of the pigment currently in each cell.

The four-panel control holds the dry pigment field fixed across each row and changes the visible paper backing. Comparing the two images in either column shows what the surface relief did to the pigment. Both pigments move with surface and pore water. Their independent surface dispersion coefficient is zero, as in the earlier gradient trial. The detail crops preserve the simulated pixel values.

The two sheets each received 4.41 µL of water, 44.08 µg of ultramarine and 62.45 µg of lemon yellow. Both were dry by 67.5 simulated seconds. The following measurements use the blue arm 14–18 mm from the left edge. The grain measurement uses its interior, 22.5–25.5 mm from the top, and subtracts a Gaussian local mean with a 0.4 mm standard deviation. The width uses the full transverse pigment profile in the same strip.

| Blue arm measurement | Brush input | Dry, flat | Dry, textured |
|---|---:|---:|---:|
| Fine-scale RMS variation in pigment mass / mean mass | 1.23% | 0.74% | 49.50% |
| Transverse RMS width | 1.752 mm | 1.930 mm | 1.921 mm |

On uniform white, the fine-scale luminance variation in the dry blue arm was 0.45 levels out of 255 for flat transport and 27.52 levels for transport over fibre relief. Switching on the visible grain gave 0.58 and 27.66 levels respectively. The sharp appearance comes mainly from where water leaves the pigment. These measurements describe this simulated brush load and paper relief. Halving the transport step gave blue pigment variations of 0.73% and 49.55% and widths of 1.930 and 1.922 mm. Run `python3 -m reference.crossed_strokes --check-refinement` to reproduce this check with the same brush doses.

The gradient study uses a warm sheet with fine fibres and 6.5 µm RMS surface relief. The same ridges catch the side light in the blank margins and guide water across the painted areas. Five brush gestures produce the three gradients. After they dry, a single 50 µL drop straddles the lower swatch and bare paper. The water calculation begins with a 10 mm diameter contact patch. The clock shows simulated seconds after contact, and the sheen follows the depth and slope of the water film. The final still shows where the pigment settled after the water evaporated. The fibre geometry, lighting and pigment release rates are illustrative.

The expanding front needs several transport steps per displayed interval to resolve which fibres it reaches. At 80 simulated seconds the 5 µg/mm² water contour reached 12.65 mm from the drop centre along the grid axes and 12.63 mm along the diagonals. Halving the transport steps reproduced both radii within 0.025 mm. The drop dried at 216 simulated seconds. It carried 5.25 µg of existing pigment onto paper that had held less than 0.0001 µg/mm². The replay checks conservation for each pigment separately.

The three-stroke comparison uses an identical 4.4 s brush gesture, initial load and irregular paper height map for each material. The map has a 6.5 µm RMS height and three assumed submillimetre correlation scales. The spectral palettes supply the colour. Binding rates and passage into paper pores are illustrative. The film follows the three patches to 350 s and accelerates after brush lift.

The gallery copy of *The Quiet Turn* records the earlier dry-brush model. Replaying its partially loaded koi marking uses the current contact rule. Each of the 40 gestures specifies a timed handle path, contact depth and finite brush load. The visible bristles use the same moving footprint that delivers water and pigment. The brush lifts and travels between marks. A group of strokes can mix while wet, and the film accelerates drying between groups. The colours come from cadmium red, Prussian blue, yellow ochre and carbon. The 128 × 72 mm sheet has 15 cells per millimetre, one per pixel in the 1920 × 1080 PNG. The brush and its shadow appear only in the film.

Run these commands from the repository root with Python 3.11+, NumPy, SciPy, Pillow, Matplotlib and FFmpeg with its H.264 encoder. The print comparison combines the complete runs with finer early-time checkpoints at 1 and 10 s. Both strip images use the same paper realisation and stock calibration. The drop illustration and rewetting film use the same solver as their respective numerical comparisons.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m reference.tooth_fluidity --jobs 3
python3 -m reference.tooth_fluidity --fine --jobs 3
python3 -m reference.crossed_strokes
python3 -m reference.gradient_movie
python3 -m reference.three_materials_movie
python3 -m reference.koi_movie
python3 -m reference.paint_tooth --jobs 4 --figure reference/gallery/paper-tooth.png
python3 -m reference.paper_tooth_movie
python3 -m reference.paint_gallery
python3 -m reference.paint_washes --jobs 4 --figure reference/gallery/paint-washes.png
python3 -m reference.thermal_print --jobs 4 --output /tmp/nf-heat.json
python3 -m reference.thermal_print --speed .05 --frequency 300 500 --time 1 10 \
    --dx .04 --dy .02 --step .015625 --side 5 --margin 7 --jobs 4 --output /tmp/nf-heat-early.json
python3 -m reference.thermal_compare /tmp/nf-heat.json --refinement /tmp/nf-heat-early.json \
    --figure reference/gallery/moving-print.png
python3 -m reference.strip_gallery
python3 -m reference.drop_gallery both
```
