# Wash timing investigation

The [consolidation run](consolidation.md#cost-of-the-session-extraction)
showed a slower 95th percentile for the overlapping washes after session
extraction. A fresh comparison did **not** reproduce a consistent frame-time
penalty from extraction. It did reproduce a cost of about 21 ms to set up
each warm replay. The [measurement record](measurements/wash-timing.json)
includes each block, pooled frame distributions and separate timestamp probes.

## Why the tail jumps

The player allows two outstanding frames. It measures completion on the main
thread when the promise returned by `GPUQueue.onSubmittedWorkDone()` resolves.
When a callback is ready while JavaScript is busy with the following mark,
delivery can wait through that mark's brush preparation and submission.
For example, a callback just missing the next 16.67 ms frame start can be
recorded at about 23 ms if the next draw occupies 6 ms. The callback alone
cannot tell us exactly when the GPU finished.

- In the earlier runs including the reverse-order wash check, the fraction of
  callbacks after the next submission crossed the 5% threshold. It was 48 of
  1,296 for the pre-extraction build and 87 of 1,296 for the session build.
  The pooled p95 moved from 16.33 to 19.60 ms.
- In a fresh A, B, B, A comparison the same delay affected **both** builds.
  Paced p95 was 23.40 ms for A and 23.30 ms for B. Of B's 98 callbacks
  recorded after the next submission, 92 arrived within 0.5 ms of it.
  Both started about 60 frames per second without gaps over 25 ms.
- The GPU timestamp probe found similar p95 spans from first compute pass
  through the canvas draw on A and B (11.71 and 11.93 ms). The p95 time
  spent preparing strip data in JavaScript was 6.20 and 6.23 ms. These
  measurements overlap. Adding their percentiles would give a misleading total.

The original difference was real for those runs. Its size depends on the
proportion of frames crossing the display interval. A small change near that
boundary can move the 95th percentile into the next group of callbacks.

## Changes and results

The session checked 1,228,800 height and mobility values on every replay at
960 × 640, even for an already loaded immutable sheet. Warm setup medians were
34.40 ms for A and 55.55 ms for B. Validating the hash, length and contents
before caching the sheet brought an isolated trial down to 29.80 ms.
The grid length is checked on reuse. Caller-supplied arrays are checked each
time because their contents can change.

The brush now reuses the exact inverse-area sample positions for equal strip
counts. The bounded cache holds at most 256 KiB of doubles, shared across
paintings. Larger counts use the original expression directly. The rasteriser
uses a floor and a half-step comparison to round bounded integer codes. Ties
still round toward positive infinity. No shader, transport equation, brush
trajectory, simulation stop, frame queue policy or error budget changed.

In a separate instrumented B versus revised comparison, p95 brush preparation
fell from 6.50 to 5.60 ms. In the busy stretch at ticks 39–56 its median fell
from 5.80 to 3.50 ms. The p95 sum of GPU pass durations was essentially
unchanged at 10.61 and 10.60 ms.

| Uninstrumented wash | Session | Revised |
|---|---:|---:|
| Median warm setup, paced | 53.85 ms | 34.45 ms |
| Paced median completion | 12.85 ms | 11.85 ms |
| Paced p95 completion | 22.89 ms | 19.56 ms |
| Paced completions over 16.67 ms | 86 / 864 | 47 / 864 |
| Callbacks after next submission | 83 / 864 | 51 / 864 |
| Paced start rate | 60.22 fps | 60.15 fps |
| Serial p95 advance (JavaScript and queue calls) | 6.90 ms | 4.80 ms |
| Serial p95 completion | 16.90 ms | 15.00 ms |
| Serial throughput | 80.17 fps | 87.69 fps |

Paced block p95 values were 19.47 and 23.30 ms for the session, 16.00 and
20.59 ms after the revision. The ordinary integrated cold-press run measured
15.70 ms. The improvement leaves a tail beyond one display interval under
some conditions. Waiting for each frame to finish before starting the next
removes the callback overlap. The throughput gain there provides independent
evidence of lower frame cost. Use late counts alongside p95 and keep single-frame queue
throughput separate from display cadence.

## Verification and method

A differential test ran all four studies at widths 96, 240, 480, 960 and
1023. All 2,736 nonempty brush deposits produced identical packed buffers
(13,098,552 strip rows), scales and remaining loads. Regression tests cover
sample-cache collisions, large counts, rounding ties and invalid sheets.

All 64 integration checkpoints passed across the four studies on dry flat,
dry cold-press and both prewetted cold-press settings. Compared to the
unmodified session, the 64 GPU PNGs were byte-identical, the field and
inventory error scores matched exactly, and explicit GPU buffer sizes
stayed the same. The largest channel difference from CPU was one 8-bit
level. The revised integration runs had no gaps over 25 ms. Replaying the
seven brush controls and the margin and relief crossings gave identical
control and strict CPU comparison reports. Previously unresolved field
comparisons remain unresolved.

The desktop used Chromium 159, Wayland and an NVIDIA RTX A1000, driver
620.73.04. Background activity, clocks and power state were uncontrolled.
The figures apply to this workload and device. They do not establish mobile
speed, scanout time or live input latency.

For matched comparisons use isolated trees with the same CPU targets.
A is `6354b7b`. B is `5e232b7`, whose wash player and sweeps modules were
unchanged in `88b2128`. The revision is `d14ec55`, including the separate
setup fix in `929a252`. In each temporary tree use A's
`benchmarks/webgpu/pace/run.js` to fix the browser clock and device request.
Both use baseline WebGPU features. The integrated runs retain the ordinary
host. Use a fresh directory per block and an absolute shared cache path.

```sh
python3 -m benchmarks.webgpu pace tmp/wash-block --width 960 --case wash \
  --paper coldpress --ozone wayland --repeat 3 --paced
```

Each timing block has three warm replays of 144 ticks. Run B, revised,
revised, B with pacing. Omit `--paced` and reverse the order for the
single-frame queue. Use [the comparator](pace/README.md#measure-an-optimisation)
to check compatibility, then pool frame traces with `summarize` before taking
percentiles. Each run must pass CPU controls and uninterrupted replay audits.

The diagnostic probes alternated implementations in one Chromium device
in A, B, B, A, A, B, B, A order. A temporary harness timed calls to `batch`
and `writeBuffer` and attached `timestampWrites` to each compute and render
pass. Query resolution and mapping ran after each complete trajectory.
These observations require `timestamp-query` and include instrumentation
overhead. They are kept out of the normal runtime and timing comparisons.
