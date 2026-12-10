# DarkerInk

DarkerInk simulates watercolour and Japanese ink on paper. The working Python CPU reference follows brush delivery, surface and pore flow, pigment deposition, drying and rewetting. Its measurements and frozen field replays provide the foundation for a future embeddable WebGPU library and a separate showcase.

## Run one case

Use a checkout and Python 3.11 or later. Install the reference and test dependencies in a virtual environment, then replay a blue and yellow crossing and compare its fields with the frozen CPU result.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test]'
export OPENBLAS_NUM_THREADS=1
python -m reference.bench run /tmp/darkerink-run --case wet-cross-flat
python -m reference.bench check /tmp/darkerink-run --case wet-cross-flat
```

Run `python -m pytest` from the root for the complete model, benchmark and study test suite. Install the optional `gallery` dependency group for scientific plots. Film export also uses the FFmpeg executable.

## Find your way

| Task | Start here |
|---|---|
| Run or change the simulator | [Painting model and Python API](reference/painting-v1.md) · [Architecture](docs/architecture.md) |
| Check accuracy or measure cost | [Evaluation bench](reference/benchmarks/README.md) · [17 scene inputs and controls](reference/benchmarks/scenes/README.md) |
| Trace a result to a published experiment | [Research index](research/README.md) · [Evidence and limits](studies/reference/evaluation-foundation.md) |
| Explore the artwork or make a painting | [Gallery and replay instructions](reference/gallery/README.md) · [Flowering Branch scene](reference/scenes/flowering-branch.json) |

*Copper in the Current* takes a loaded round brush through 534 gestures. [Watch the film](reference/gallery/copper-in-the-current.mp4) · [Open the finished watercolour](reference/gallery/copper-in-the-current.png)

The [project brief](docs/project-brief.md) records the agreed scope, licensing and research-first approach.

## Sources and licences

Project code and fitted model parameters use the [Mozilla Public License 2.0](LICENSE). The [CIE-based display integration weights](reference/paint-d65-weights.csv) have their own CC BY-SA 4.0 attribution. The [KanjiVG stroke data and derived poem media](reference/data/torinaku/README.md) use CC BY-SA 3.0. The [Terschelling relief crop](studies/reference/appearance/terschelling-relative-height.txt) includes Nanyang Technological University's permission notice, which also accompanies images that include the crop. The [measured brush-turn data](studies/reference/brush-turns/README.md) derive from Karimov et al. under CC BY 4.0. Individual study reports credit the primary measurements, distinguish adaptations and link the upstream originals for replay. Publisher PDFs stay external.
