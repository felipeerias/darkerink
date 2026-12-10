# The Quiet Turn

[The Quiet Turn · MP4](the-quiet-turn.mp4) · [Final painting · full-HD PNG](the-quiet-turn.png)

A broad pull bends into each koi’s body. Separate strokes flick out the fins and tails, lay in the colour and add the eyes, barbels and ripples. The still shows the dry painting.

[Stroke score](score.py) · [Film replay](render.py)

The gallery copy of *The Quiet Turn* records the earlier dry-brush model. Replaying its partially loaded koi marking uses the current contact rule. Each of the 40 gestures specifies a timed handle path, contact depth and finite brush load. The visible bristles use the same moving footprint that delivers water and pigment. The brush lifts and travels between marks. A group of strokes can mix while wet, and the film accelerates drying between groups. The colours come from cadmium red, Prussian blue, yellow ochre and carbon. The 128 × 72 mm sheet has 15 cells per millimetre, one per pixel in the 1920 × 1080 PNG. The brush and its shadow appear only in the film.

## Replay

Run from the repository root.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m examples.the_quiet_turn.render
```
