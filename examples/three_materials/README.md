# Three strokes, one gesture

[Three strokes, one gesture · MP4](three-materials.mp4)

Three loaded brushes touch down together on identical paper patches. Watch the contact widen and lift, then follow the share of each pigment still moving or bound at the surface or in the pores.

[Material settings and replay](render.py)

The three-stroke comparison uses an identical 4.4 s brush gesture, initial load and irregular paper height map for each material. The map has a 6.5 µm RMS height and three assumed submillimetre correlation scales. The spectral palettes supply the colour. Binding rates and passage into paper pores are illustrative. The film follows the three patches to 350 s and accelerates after brush lift.

## Replay

Run from the repository root.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m examples.three_materials.render
```
