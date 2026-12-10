# Project architecture

A painting scene describes a paper, colourants, timed actions and observation times in physical units. The CPU model moves water and pigment, retains material and renders the optical layers. Its replay writes fields, material budgets and images. The evaluation bench compares these observations at matching physical times, including before the sheet dries. [Model and scene format](../reference/painting-v1.md) · [Bench and replay](../reference/benchmarks/README.md)

A material study starts with published observations on named materials. It records calibration inputs, held-out observations, numerical error and limits on transfer. Those results can qualify a model or expose where it fails. The CPU archive fixes implementation behaviour for comparisons across backends. The gallery uses the model to paint authored scenes. [Study index](../studies/reference/README.md) · [Physical evaluation scope](../studies/reference/evaluation-foundation.md) · [Gallery](../reference/gallery/README.md)

The future web library will accept input and advance paintings independently of its host interface. The showcase will consume that library. [Project brief](project-brief.md)
