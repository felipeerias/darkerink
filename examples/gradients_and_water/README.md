# Gradients and a water drop

[Three gradients and a water drop · MP4](gradients-and-water.mp4) · [Dry sheet · full-HD PNG](gradients-and-water.png)

Watch the brush fade from ultramarine to bare paper, then blend two pairs of colours. A close-up follows a single clear-water drop on the dry rose–violet edge.

[Brush paths and loads](score.py) · [Paper grain](../shared/grain.py) · [Film replay](render.py)

The gradient study uses a warm sheet with fine fibres and 6.5 µm RMS surface relief. The same ridges catch the side light in the blank margins and guide water across the painted areas. Five brush gestures produce the three gradients. After they dry, a single 50 µL drop straddles the lower swatch and bare paper. The water calculation begins with a 10 mm diameter contact patch. The clock shows simulated seconds after contact, and the sheen follows the depth and slope of the water film. The final still shows where the pigment settled after the water evaporated. The fibre geometry, lighting and pigment release rates are illustrative.

The expanding front needs several transport steps per displayed interval to resolve which fibres it reaches. At 80 simulated seconds the 5 µg/mm² water contour reached 12.65 mm from the drop centre along the grid axes and 12.63 mm along the diagonals. Halving the transport steps reproduced both radii within 0.025 mm. The drop dried at 216 simulated seconds. It carried 5.25 µg of existing pigment onto paper that had held less than 0.0001 µg/mm². The replay checks conservation for each pigment separately.

## Replay

Run from the repository root.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m examples.gradients_and_water.render
```
