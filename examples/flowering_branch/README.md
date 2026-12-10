# Flowering Branch

| Output | What to look for | Evidence |
|---|---|---|
| [Ink and watercolour on one sheet · PNG](painting-v1.png) | A four-colour flowering branch before and after overpainting. Water on the surface and inside pores is shown at the same time and scale. | [Scene](flowering-branch.json) · [V1 results](../../reference/painting-v1.md) |
| [Painting, rewetting and lifting · MP4](painting-v1.mp4) | Follow finite-load strokes, deposition, drying and the removal of surface liquid. The wet frames show diffuse colour if dried in place. | [Replay and field outputs](../../reference/painting-v1.md#run-a-scene-or-embed-the-cpu-model) |

## Replay

Run from the repository root.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m examples.flowering_branch.render
python3 -m reference.painting examples/flowering_branch/flowering-branch.json --fields --out /tmp/flowering-branch
python3 -m examples.flowering_branch.check_baseline /tmp/flowering-branch
```
