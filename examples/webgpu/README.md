# Static crossing

From the repository root, run `python3 -m http.server 8000 --bind 127.0.0.1` and open
<http://127.0.0.1:8000/examples/webgpu/>. A static server with the same paths also
works. Only this directory and the modules and shaders in `webgpu/` are needed.
Each display callback requests one physical stop, so playback duration depends on
refresh rate and device speed. Use the pace runner for measurements.

`crossing.json` contains just the prescribed inputs produced by
`benchmarks.webgpu.pace.scenes.workload("crossing", 240)`. Its optical weights
are copied from [paint-d65-weights.csv](../../reference/materials/paint-d65-weights.csv).
Adapted by darkerink from the International Commission on Illumination, Vienna (2019),
[CIE 1931 standard colorimetric observer (2°)](https://doi.org/10.25039/CIE.DS.xvudnb9b)
and [CIE standard illuminant D65](https://doi.org/10.25039/CIE.DS.hjfjmt59).
The weights are sampled every 10 nm, multiplied, normalized per XYZ component
and converted to JSON under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
