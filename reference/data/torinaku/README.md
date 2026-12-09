# Stroke paths for 鳥啼歌

The specimen uses the Japanese schoolbook stroke order and direction from KanjiVG. Each character in `strokes.json` has one array of paths in writing order. Coordinates are in the original 109 × 109 view box, with positive *y* going down. A path retains its original SVG identifier, direction and geometry. The optional `type` field holds the upstream KanjiVG stroke classification and is null when the source omits it. [KanjiVG files](https://kanjivg.tagaini.net/files.html) · [KanjiVG SVG format](https://kanjivg.tagaini.net/svg-format.html)

| Poem setting | Characters on the page | Brush strokes |
|---|---:|---:|
| Historical unvoiced hiragana | 48 | 106 |
| Mixed kanji and hiragana with 栄 and 靄 | 35 | 214 |

The kana setting uses each of the 48 characters once. Both ゐ and ゑ are single continuous strokes in this source. The two settings share some characters, giving 67 distinct glyphs and 289 distinct paths. [Source for ゐ](https://github.com/KanjiVG/kanjivg/blob/r20250816/kanji/03090.svg) · [Source for ゑ](https://github.com/KanjiVG/kanjivg/blob/r20250816/kanji/03091.svg)

## Attribution and reuse

The stroke geometry is from **KanjiVG**, copyright © 2009/2010/2011 Ulrich Apel, under Creative Commons Attribution-ShareAlike 3.0 Unported. The JSON adaptation selects paths from the default SVG for each character and omits labels and component groups. The poem artwork adapts these paths to timed brush gestures and simulated ink on paper. The distributed stroke subset and its rendered artwork carry CC BY-SA 3.0. The extraction script and simulation software carry MPL 2.0. [KanjiVG](https://kanjivg.tagaini.net/) · [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) · [MPL 2.0](../../../LICENSE)

## Rebuild

Download the tagged source archive and pass it to the extraction script from the repository root. It checks the archive SHA-256, each character label and view box, the sequence of path identifiers, and the corresponding numbered labels in the SVG. [KanjiVG r20250816 archive](https://codeload.github.com/KanjiVG/kanjivg/tar.gz/refs/tags/r20250816)

```sh
python3 reference/data/torinaku/extract.py kanjivg-r20250816.tar.gz
```
