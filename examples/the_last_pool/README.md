# The Last Pool

[The Last Pool · MP4](the-last-pool.mp4) · [Dry landscape · HD PNG](the-last-pool.png)

A grey heron stands in a tidal channel. Watch the reflected sky develop, then the hills, sedges and broken reflections.

[Salt grass with two brush loads](salt-grass-soft-load.png) · [Brush paths and pigment loads](score.py) · [Simulation and rendering](render.py)

*The Last Pool* uses 125 pressure-controlled brush strokes on an 80 × 45 mm sheet of generated cold-pressed paper with 0.5 µm RMS relief. Four passes dry in sequence. Surface mobility runs at 4× for the sky and reflected light, 1.3× for the land, 0.45× for water and bank details, and 0.25× for the heron and reeds. Partly loaded brush strokes catch the paper ridges in the salt grass. The frames show paint moving during contact, between gestures and through accelerated drying. Both exports share the 640 × 360 transport grid, enlarged to 1920 × 1080.

In the current film the eleven salt-grass strokes start with the brush two-thirds full and one-quarter of the previous pigment concentration. The lowest fill at lift is 49.5%. Every sampled cell in the brush sweep receives pigment, both at 8 and at 16 cells/mm. At film resolution, the 5th and 95th percentiles of the pigment dose are 95.9% and 104.5% of the corresponding flat-paper dose. These figures describe fresh brush transfer. The comparison shows the dried banks. [Compare the two brush loads](salt-grass-soft-load.png)

Earlier contact trials used the two left-bank strokes at 0:58. The original contact rule missed 346 of the 942 cells under the unrestricted brush sweep. Revising the rule gave coverage in all 942 cells at the original 56% starting fill. At 10% fill, 16.9% received zero pigment, rising to 18.0% on the finer mesh. [Earlier deposit diagnostic](salt-grass-contact-comparison.png) · [Effect of revising the contact rule at fixed load](salt-grass-contact-refinement.png)

## Replay

Run from the repository root.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m examples.the_last_pool.render
```
