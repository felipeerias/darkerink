# WebGPU painting runtime

This directory contains the browser engine. Its interfaces are private and may
change. The [standalone crossing](../examples/webgpu/) uses ordinary ES modules,
a prepared JSON input and the shaders here. Copy the directory hierarchy when
serving the page so shader URLs resolve relative to the importing module.

## Using a session

Start with a prepared input such as [crossing.json](../examples/webgpu/crossing.json).
The [bundle writer](../benchmarks/webgpu/oracle.py) resolves the physical scene,
pigment order, spectra, timed impulses and brush paths. It rejects settings the
browser cannot represent. Keep that data immutable during a run. CPU reference
images and inventories stay with the evaluator.

```js
import {requestDevice, createSession} from "./webgpu/session.js";

const variant = {solver: "sweeps", parallel: true, raster: true, sparse: true};
const device = await requestDevice(adapter, variant);
const painting = await createSession(device, input, variant);
try {
    await painting.advanceThrough(input.times.at(-1));
    const fields = await painting.render();
    await painting.check();
    // Use fields and painting.image on the GPU before disposal.
} finally {
    painting.dispose();
}
```

- The host chooses an adapter. `describe(variant)` resolves capabilities and the
  device descriptor before acquisition. Both solvers currently use baseline
  WebGPU features. A host that already has a compatible device can pass it directly.
- The host owns the device, canvas, presentation schedule, validation scopes,
  uncaptured errors and recovery policy. A painting owns its solver buffers,
  brushes and usually its renderer. An external renderer is borrowed by the
  diagnostic runner for successive trials. It must have the same grid, palette,
  coat count and optics. Rendering writes its image, so concurrent paintings
  should have separate renderers.
- `advanceThrough(t)` accepts seconds and returns the last completed physical
  stop. Requests between stops do not split an integration interval. Await each
  operation on an individual painting before starting another. This orders
  JavaScript submissions without waiting for GPU completion. Distinct sessions
  on one device can advance independently.
- `render()` submits spectral rendering and returns the packed field buffer.
  The buffer and `painting.image` belong to the current session or borrowed
  renderer and can change on the next submission. Copy them to retain a frame.
  `reservoirs()` returns the brush loads. The solver can run without a canvas.
- For a canvas, await `painting.presenter(canvas)` once and call the returned
  function after rendering. It can redraw the last image without advancing time.
  On switching paintings, defer resizing and configuration until the first
  presentation. A red strip indicates a recorded solver error.
- Call `await painting.check()` before accepting results and at completion.
  This reads four bytes after earlier submissions and reports coat overflow,
  invalid low-level pore doses or failed relief iterations. It is deliberately
  outside timed frame submission. Scripted prewetting fills the pores and
  leaves any excess on the surface. A failed line solve suppresses its transfers.
- Invalid time requests and concurrent calls are rejected before mutation.
  After an operation fails partway through, a recorded GPU fault or device loss,
  dispose and recreate the painting. Submitted work cannot be rolled back.
  `dispose()` is idempotent and releases owned buffers. Await pending session
  operations before disposing. The host can keep using a healthy device.

## Selecting kernels

| Path | Limits and intended use |
|---|---|
| `{solver: "sweeps"}` | Serial line solves, flat sheet, up to 10 pigments. Retained for wider palettes and comparisons. |
| `{solver: "sweeps", parallel: true}` | Parallel line solves, 2 pigments and 1024 cells per axis at most. Required for relief. |
| `{solver: "unsplit"}` | Experimental explicit transport on a flat sheet, up to 10 pigments. Uses the ordinary brush map. |
| `raster: true` | GPU strip raster on sweeps for wholly on-sheet prints. Clipped brush contact requires the ordinary map. |
| `sparse: true` | Skip unnecessary spectral work on empty cells. |

The shared packed layout supports up to eight sealed coats. Buffer, workgroup
and dispatch limits still apply. The [short studies](../benchmarks/webgpu/pace/)
request `lightPaper: true` in the session options for directional illumination
on relief. The longer archive uses its original uniform illumination.
Each session has a fresh physical state. Replaying a scene creates a new session.

See the [candidate contract](../benchmarks/webgpu/README.md#implement-a-candidate)
and [consolidation checks](../benchmarks/webgpu/consolidation.md) for comparisons,
supported configurations and known discrepancies.
