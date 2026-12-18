# DarkerInk

DarkerInk simulates watercolour and Japanese ink on paper. The working Python CPU reference follows brush delivery, surface and pore flow, pigment deposition, drying and rewetting. Two experimental WebGPU solvers paint moving strokes, mix colours, preserve dry glazes and blot rewetted ink. The parallel solver also models flow over uneven paper. They are the first implementation trial for a future embeddable library.

## Run one case

Use a checkout and Python 3.11 or later. Install the reference and test dependencies in a virtual environment, then replay a blue and yellow crossing and compare its fields with the frozen CPU result.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test]'
export OPENBLAS_NUM_THREADS=1
python -m benchmarks run /tmp/darkerink-run --case wet-cross-flat
python -m benchmarks check /tmp/darkerink-run --case wet-cross-flat
```

Run `python -m pytest` from the root for the complete model, benchmark and study test suite. Install the optional `gallery` dependency group for scientific plots. Film export also uses the FFmpeg executable.

## Watch four WebGPU studies

Run `python3 -m benchmarks.webgpu pace --serve` and open [the studies](http://127.0.0.1:8074/) in a WebGPU browser. The page simulates a wet crossing, carbon ink, two meeting washes and [水 in four strokes](http://127.0.0.1:8074/#mizu). Replay the same path on flat or cold-press paper, dry or prewetted, at 480 × 320 or 960 × 640. [Frame measurements and CPU checks](benchmarks/webgpu/pace/README.md)

## Try a brush in the browser

For the smallest browser integration, try the [static crossing](examples/webgpu/). The [private runtime](webgpu/README.md) takes prepared inputs and a host-owned device. See [qualification and current limitations](benchmarks/webgpu/consolidation.md).

Run `python3 -m benchmarks.webgpu.studio` and open [the local brush study](http://127.0.0.1:8073/) in a WebGPU browser. Watch the crossed strokes or choose **Freehand** to draw in blue, yellow or carbon. [Brush controls, replay commands and measured limits](benchmarks/webgpu/brushes.md)

## Find your way

| Task | Start here |
|---|---|
| Run or change the simulator | [CPU model and mechanism map](reference/README.md) · [Python API](reference/painting-v1.md) · [Architecture](docs/architecture.md) |
| Check accuracy or measure cost | [Evaluation bench](benchmarks/README.md) · [17 scene inputs and controls](benchmarks/scenes/README.md) |
| Compare ink and glazing in the browser | [Material replays and offline viewer](benchmarks/webgpu/materials.md) |
| Run or contribute a WebGPU candidate | [Browser pilot, solver contract and results](benchmarks/webgpu/README.md) |
| Trace a result to a published experiment | [Research index](research/README.md) · [Evidence and limits](research/evaluation-foundation.md) |
| Explore the artwork or make a painting | [Gallery and replay instructions](examples/README.md) · [Flowering Branch scene](examples/flowering_branch/flowering-branch.json) |

*Copper in the Current* takes a loaded round brush through 534 gestures. [Watch the film](examples/copper_in_the_current/copper-in-the-current.mp4) · [Open the finished watercolour](examples/copper_in_the_current/copper-in-the-current.png)

The [project brief](docs/project-brief.md) records the agreed scope, licensing and research-first approach.

## Sources and licences

Project code and fitted model parameters use the [Mozilla Public License 2.0](LICENSE). The [CIE-based display integration weights](reference/materials/paint-d65-weights.csv) have their own CC BY-SA 4.0 attribution. The [KanjiVG stroke data and derived poem media](examples/torinaku/data/README.md) use CC BY-SA 3.0. The [Terschelling relief crop](research/studies/appearance/terschelling-relative-height.txt) includes Nanyang Technological University's permission notice, which also accompanies images that include the crop. The [measured brush-turn data](research/studies/brush-turns/README.md) derive from Karimov et al. under CC BY 4.0. Individual study reports credit the primary measurements, distinguish adaptations and link the upstream originals for replay. Publisher PDFs stay external.
