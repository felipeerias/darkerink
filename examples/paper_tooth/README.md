# Brush marks and washes on toothed paper

| Output | What to look for | Evidence |
|---|---|---|
| [Brush marks on flat and toothed paper · MP4](paper-tooth.mp4) | Follow a full brush and a partly depleted brush on the same paths. The upper panels show surface water, and the lower paint panels show its dry-equivalent colour. | [Replayable scene](paper-tooth.json) · [Brush contact](../../reference/brush/paint-brush.md) |
| [Paper tooth, water and dry pigment · PNG](paper-tooth.png) | The same uniform wash on flat, shallow and deep sheets. The height, film and dry deposit maps show how much moves into the lowest quarter of the sheet. | [Numerical comparison](../../reference/paper/paper-tooth.md) |

## Replay

Run from the repository root.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m reference.cases.painting.paint_tooth --jobs 4 --figure examples/paper_tooth/paper-tooth.png
python3 -m examples.paper_tooth.render
```
