# Japanese ink strips

| Output | What to look for | Evidence |
|---|---|---|
| [Dry Japanese ink strips · PNG](japanese-strips.png) | Virtual scans of stock and diluted ink share a millimetre scale. Compare dark rise, extra pale extent and edge dimension with the mean and variation of five measured strips per preparation. | [Strip comparison](../../reference/cases/strips/japanese-ink.md) · [Published endpoints](../../research/studies/japanese-ink-strip/observations.toml) |
| [From an ink bath to a dry strip · MP4, 15 s](strip-immersion.mp4) | Four synchronised views show the stock strip's water, mobile solids, deposited solids and tone if dried. The timer marks 60 s withdrawal and advances faster through drying. | [Model and optical assumptions](../../reference/cases/strips/japanese-ink.md) |

Both strip images use the same paper realisation and stock calibration.

## Replay

Run from the repository root.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m examples.ink_strips.render
```
