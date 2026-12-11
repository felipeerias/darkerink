# First WebGPU transport comparison

Both solvers passed the dry sheet, finite drop, flooded column and displaced-dose controls on an NVIDIA RTX A1000. The directional solver reproduced the frozen drop most closely. The unsplit solver was closer to the CPU solution with a smaller time step during spreading. That reversal matters when choosing which errors an optimisation may introduce.

## The wet drop at 2.5 seconds

The 40 × 30 sheet received 135 µg of water and 3.8 µg of ultramarine at 1 s. Surface-water error is the area integral of the absolute difference between the two density fields. Image error is RMS across all RGB channels and pixels on a 0–255 scale. Both CPU runs use the same grid, source footprint and material parameters.

| Comparison at 2.5 s | Directional sweeps | Unsplit transport |
|---|---:|---:|
| Surface-water error against frozen CPU, 1.25 s nominal step | 0.0000102 µg | 21.19 µg |
| Surface-water error against CPU with 0.15625 s nominal step | 16.74 µg | 4.50 µg |
| Image error against frozen CPU | 0.00 levels | 8.97 levels |
| Image error against CPU with smaller step | 7.79 levels | 1.25 levels |

Moving the drop off its original centre, reducing the water dose by 19% and increasing the pigment dose by 13% produced the same ordering. At 2.5 s the surface-water errors against the smaller-step CPU run were 10.90 and 3.43 µg respectively. The independent controls passed at every observation. The strict CPU contract passed on the dry sheet and recorded discrepancies on the wet cases, including float32 mass residuals beyond its absolute tolerance. The time-step comparison alone leaves the physical accuracy of the advancing edge unresolved. [Raw samples and scores](measurements.json) · [Independent controls](oracle.py)

## Time to advance and render

Chromium 158.0.8127.88 used its desktop hardware adapter on Linux with NVIDIA driver 580.196.07. Each entry is the median of seven uninterrupted warm replays, including all scheduled renders and waiting for GPU completion. Solver construction and diagnostic readback are measured separately. The canonical drop was also measured in a fresh pair of browser sessions in reverse solver order.

| Workload | Grid | Simulated endpoint | Directional sweeps | Unsplit transport |
|---|---:|---:|---:|---:|
| Dry sheet | 40 × 30 | 20 s | 3.7 ms | 1.3 ms |
| Finite drop | 40 × 30 | 150 s | 8.5 ms | 10.5 ms |
| Finite drop, reverse order | 40 × 30 | 150 s | 8.3 ms | 10.4 ms |
| Displaced drop with changed dose | 40 × 30 | 150 s | 8.6 ms | 10.0 ms |
| Uniform flooded column | 50 × 40 | 1 s | 1.4 ms | 2.1 ms |
| First 0.01 s after deposition | 40 × 30 | 1.01 s | 1.9 ms | 2.2 ms |
| First 0.01 s after deposition | 640 × 480 | 1.01 s | 9.1 ms | 14.5 ms |

At 640 × 480 the solvers allocated 18.75 MiB and 30.47 MiB of GPU buffers respectively, plus 1.17 MiB for the common renderer. A diagnostic readback used another 10.55 MiB. Only the last two timing rows cover the same brief period at different resolutions. Interactive painting latency and sustained high-resolution simulation need their own workloads. [Timing samples, buffer sizes, device and source hashes](measurements.json) · [Replay commands](README.md#run-the-comparison)

## The precision regression the larger grid exposed

At a smaller cell spacing the explicit unsplit method needs smaller time steps. In the wet interior, tiny infiltration and evaporation transfers repeatedly rounded against the much larger surface-water inventory. The first implementation exceeded the water budget by 0.0000766 µg at 1.01 s. Carrying the small remainder of each water reservoir through subsequent updates reduced the absolute residual to 0.000000435 µg against the original 0.0000171 µg limit. Keep this wet prefix alongside the full small drop when changing the numerical method or storage precision. [Unsplit solver and precision scheme](../../webgpu/candidates/unsplit/README.md)

## Follow-up

The crossed space and time study follows the drop through drying, checks the sensitivity of each observable to wrong physics, and measures the cost of a longer wet interval on three resolutions. It also exposes a small-step pigment discrepancy in directional sweeps. [Finite-drop refinement and wet-window measurements](drop-study.md)
