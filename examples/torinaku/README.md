# 鳥啼歌

鳥啼歌 · [Mixed-script film](torinaku-mixed.mp4) · [Dry sheet](torinaku-mixed.png) · [Hiragana film](torinaku-kana.mp4) · [Dry kana sheet](torinaku-kana.png)

Read each sheet down the rightmost column first. Follow the eleven strokes of 鳥 in the mixed text or the single turning stroke of ゑ in the kana text.

[Stroke data and attribution](data/README.md) · [Brush gestures and simulation](render.py)

The mixed-script 鳥啼歌 sheet follows the Noto Sans JP preview, including 栄えて and 帆船群れゐぬ. The second sheet follows the 48-hiragana specimen used by type designer 今田欣一. It preserves ゐ, ゑ and the unvoiced base kana. Each sheet has four verses, with space inside each verse for the break after seven morae. [Mixed-script font specimen](https://fontsource.org/fonts/noto-sans-jp/) · [Hiragana specimen](https://typekids.hatenablog.jp/entry/2020/07/01/130139)

Each numbered KanjiVG centreline drives one pressure-controlled contact. The brush lifts between strokes and shares a finite ink supply throughout each character. Timing and pressure are authored. The ink uses the stock Japanese strip ink’s 14.5% nonvolatile solids and the reference carbon optics and capture settings. The paper is the generated 0.5 µm RMS cold-press surface. Intersecting strokes meet wet within each character and drying time between characters is compressed. The 936 × 1664 simulation grid is enlarged to 1080 × 1920 for both exports. The stroke geometry, both poem films, their two final sheets and the two Torinaku corner-detail PNGs carry CC BY-SA 3.0. [Japanese ink measurements](../../reference/cases/strips/japanese-ink.md) · [KanjiVG attribution and licence](data/README.md)

The earlier pressure trial replays the original turns in ゑ, る and 鳥. The first detail renders all the solids delivered directly by the brush at their landing positions. The second renders the deposit after transport and drying with the same carbon optics. In the 5 mm detail for ゑ, 139 of 171 cells that dried grey were already visibly inked on contact. For る the count was 126 of 156, and for 鳥 it was 77 of 111. Here grey means a mean 8-bit RGB value of 130–220 and visibly inked means 230 or darker. The last detail tests one alternative gesture, reducing contact depth by up to 62% around the chosen turn while keeping the handle path, timing, initial load and material settings fixed. The angular fold in 鳥 also becomes thinner in this trial. [Corner details](torinaku-corners.png) · [Replay and measurement](corners.py)

The current poem adds a changing footprint and scores the hand’s motion in four characters. At the two illustrated kana reversals the footprint compacts as the handle comes back over the tuft. This accounts for most of the visible reduction in the grey fan. The additional light re-press and short retrace have a smaller effect on the final silhouette. The fold in 鳥 retains a broad descending stroke. [Compare the three dry turns](torinaku-turns.png) · [Technique sources and model assumptions](../../reference/brush/paint-brush.md#turns-and-changes-in-brush-pressure)

## Replay

Run from the repository root.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m examples.torinaku.render mixed
python3 -m examples.torinaku.render kana
python3 -m examples.torinaku.corners
python3 -m examples.torinaku.corners --movements
```
