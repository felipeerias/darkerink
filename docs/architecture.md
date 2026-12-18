# Project architecture

A painting scene describes a paper, colourants, timed actions and observation times in physical units. The CPU model moves water and pigment, retains material and renders the optical layers. Its replay writes fields, material budgets and images. The evaluation bench compares these observations at matching physical times, including before the sheet dries. [Model and scene format](../reference/painting-v1.md) · [Bench and replay](../benchmarks/README.md)

A material study starts with published observations on named materials. It records calibration inputs, held-out observations, numerical error and limits on transfer. Those results can qualify a model or expose where it fails. The CPU archive fixes implementation behaviour for comparisons across backends. The gallery uses the model to paint authored scenes. [Study index](../research/studies/README.md) · [Physical evaluation scope](../research/evaluation-foundation.md) · [Gallery](../examples/README.md)

The [private WebGPU runtime](../webgpu/README.md) advances a prepared painting independently of its host interface. The [standalone crossing](../examples/webgpu/) demonstrates the current boundary. Public packaging, the live input design and the separate showcase remain open. [Project brief](project-brief.md)

## Where to make a change

| Change | Start in |
|---|---|
| Change a physical mechanism or fitted material | [CPU model and mechanism map](../reference/README.md) |
| Reproduce a paper or revise a measurement | [Research studies](../research/studies/README.md) |
| Add a backend comparison | [Checkpoint contract](../benchmarks/contract/v1/README.md) and [controlled scenes](../benchmarks/scenes/README.md) |
| Investigate speed at fixed quality | [Scripted frame studies](../benchmarks/webgpu/pace/) and [performance workloads](../benchmarks/performance/README.md) |
| Paint or film a new example | [Examples and replay instructions](../examples/README.md) |

## Browser and evaluation boundaries

1. The [bundle writer](../benchmarks/webgpu/oracle.py) resolves physical inputs, calibration and observation times. The [CPU target cache](../benchmarks/webgpu/pace/targets.py) includes ordered pigments, paper, lighting and writer revisions. The Python evaluator alone loads expected outputs.
2. A [painting session](../webgpu/session.js) borrows a device, validates a solver variant and owns its resources. Its [clock](../webgpu/painting.js) schedules brush delivery, solver steps and impulses in physical order. [Spectral rendering](../webgpu/optics.js) and the optional [canvas presenter](../webgpu/screen.js) read the result without advancing time.
3. The [performance player](../benchmarks/webgpu/pace/playback.js) schedules display callbacks and measures submissions. The [diagnostic replay](../benchmarks/webgpu/replay.js) separately times setup, transfer and rendering, and exports fields, brush loads and cumulative blot losses. Both use the same session. The [studio](../benchmarks/webgpu/studio.js) supplies its own live input clock for freehand drawing.
4. [Qualification](../benchmarks/webgpu/consolidation.md) records the actual solver, raster and optics selections. Short same-grid agreement, long physical controls, strict CPU compatibility and time/space refinement answer different questions.
