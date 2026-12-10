# CPU painting reference

Start with [Painting v1](painting-v1.md) for the scene format, physical units, model assumptions and Python API. Its entry point is [Painting](painting.py). Given a scene and an observation time, the model advances the sheet, reports water and pigment inventories and produces a rendered image.

| Part of a painting | Where it lives |
|---|---|
| Brush trajectory, contact and finite load | [Contact](brush/contact.py) · [Movements](brush/movements.py) |
| Paper surface and fibre direction | [Relief](paper/relief.py) · [Fibre fields](paper/fibres.py) · [Cold-press grain](paper/coldpress.py) |
| Paper properties and pigment kinetics | [Physical parameters](materials/parameters.py) · [Fitted optical tables](materials/) |
| Surface water, pore water and pigment | [Sheet evolution](transport/sheet.py) · [Conservative transfers](transport/flux.py) |
| Dry paint mixtures and glazes | [Spectral reflectance](optics/reflectance.py) · [Swatch calibration](optics/calibrate.py) |

The [case reports](cases/README.md) apply these mechanisms and specialist models to measured strips, moving prints and painted marks. The [research index](../research/README.md) leads to the observations and their sources. The [evaluation bench](../benchmarks/README.md) defines what another implementation should export for comparison. The [examples](../examples/README.md) show how artists can use the model.

From the repository root, run the full suite with `python -m pytest`, or the [model tests](tests/) alone with `python -m pytest reference/tests`. Earlier `python -m reference.…` replay commands still resolve to their current modules.
