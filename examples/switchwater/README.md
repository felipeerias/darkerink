# Switchwater

[Switchwater · MP4, 36 s](switchwater.mp4) · [Dry painting · HD PNG](switchwater.png)

Seven fluid washes meet wet-on-wet. Eight lower-flow foreground marks cross the dry wash, including opposed blue and vermilion zigzags.

[Stroke endings, before and after](switchwater-lift-detail.png) · [Brush paths and palette](score.py) · [Simulation and rendering](render.py)

*Switchwater* uses the seeded cold-press generator (seed 31) on an 80 × 45 mm page. RMS tooth height is 0.5 µm after averaging to the 0.1 mm transport grid. The same relief catches a low side light on the warm-white sheet. All 15 strokes use one brush at a working depth of 2.6 mm, giving a 2.86 mm wide footprint through the body of each stroke. The hand keeps moving while it eases the depth to zero over the last 5.41 mm or the final 35% of the path, whichever is shorter. The narrowing contact leaves a painted tip. Water and pigment loads differ between brushfuls. The background uses 4× surface mobility (4.4 mm²/s), then dries before the foreground is laid over it at 0.25× (0.275 mm²/s). Wet strokes within each pass exchange water and pigment. The dried background contributes its spectrum beneath the foreground glaze. The 24 fps film accelerates during drying. The final PNG and film are displayed at 1920 × 1080 from the same 800 × 450 simulation. [Paper generator and fit](../../reference/paper/fibre-grain.md#generating-the-scanned-grain)

## Replay

Run from the repository root.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m examples.switchwater.render
```
