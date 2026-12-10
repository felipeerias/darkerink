# Finite drops and rewetting

| Output | What to look for | Evidence |
|---|---|---|
| [Fifty-microlitre ink drops on three Xuan papers · PNG](finite-drops.png) | The same dose leaves different dry stain areas and contours. Qianlong sets the model coefficients, while Bamboo and Jingpi supply the two cross-paper checks. | [Drop comparison](../../reference/cases/painting/finite-ink-drops.md) · [Source observations](../../research/studies/marks/README.md) |
| [Clean water on a dry ink stroke · MP4, 7.5 s](rewetting.mp4) | Both formulations develop a water halo. Only the formulation allowed to release ink shows a visible extension beyond the original stroke. The photographs provide a qualitative endpoint and the dose and elapsed time are assumed. | [Rewetting comparison](../../reference/cases/painting/finite-ink-drops.md#clean-water-on-a-dry-stroke) |

The drop illustration and rewetting film use the same solver as their respective numerical comparisons.

## Replay

Run from the repository root.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m examples.ink_drops.render both
```
