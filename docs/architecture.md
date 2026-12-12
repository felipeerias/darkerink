# Project architecture

A painting scene describes a paper, colourants, timed actions and observation times in physical units. The CPU model moves water and pigment, retains material and renders the optical layers. Its replay writes fields, material budgets and images. The evaluation bench compares these observations at matching physical times, including before the sheet dries. [Model and scene format](../reference/painting-v1.md) · [Bench and replay](../benchmarks/README.md)

A material study starts with published observations on named materials. It records calibration inputs, held-out observations, numerical error and limits on transfer. Those results can qualify a model or expose where it fails. The CPU archive fixes implementation behaviour for comparisons across backends. The gallery uses the model to paint authored scenes. [Study index](../research/studies/README.md) · [Physical evaluation scope](../research/evaluation-foundation.md) · [Gallery](../examples/README.md)

The future web library will accept input and advance paintings independently of its host interface. The showcase will consume that library. [Project brief](project-brief.md)

## Where to make a change

| Change | Start in |
|---|---|
| Change a physical mechanism or fitted material | [CPU model and mechanism map](../reference/README.md) |
| Reproduce a paper or revise a measurement | [Research studies](../research/studies/README.md) |
| Add a backend comparison | [Checkpoint contract](../benchmarks/contract/v1/README.md) and [controlled scenes](../benchmarks/scenes/README.md) |
| Investigate speed at fixed quality | [Performance workloads](../benchmarks/performance/README.md) |
| Paint or film a new example | [Examples and replay instructions](../examples/README.md) |

The [WebGPU pilot](../benchmarks/webgpu/README.md) defines a private solver interface. The [browser clock](../webgpu/painting.js) schedules timed brush delivery, solver advancement and impulses in physical order. The [moving brush](../webgpu/brush.js) also accepts a stream of handle poses. Both the live brush study and the diagnostic runner consume these modules. The runner records fields, brush inventories and cumulative blot losses. The Python evaluator alone loads the expected outputs.

The painting module imports the physical mechanisms directly. Experiments, benchmarks and example renderers call into that model. The checkpoint contract and its frozen CPU results give a future WebGPU backend a common target for comparison.
