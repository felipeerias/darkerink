# Measure CPU performance

Run from the repository root with the reference dependencies installed.

```sh
OPENBLAS_NUM_THREADS=1 python3 -m benchmarks time --repeat 5 \
  --case dry-idle --case brush-turn-edge --case flooded-sheet --case holdout-asymmetric
OPENBLAS_NUM_THREADS=1 python3 -m benchmarks time --repeat 3 --grid-scale 2 --case wet-cross-flat
```

`time` measures construction, simulation and RGB rendering separately with a monotonic clock. It replays the same input and observation clock each time, renders at those checkpoints and excludes ZIP compression, file export and comparison. It records each sample, the median, environment and physical seconds advanced per stepping second. The first run is the first for that case in the current process. `--grid-scale` multiplies the cell count in each direction at the same physical sheet size. The default fixtures are small enough for routine regression. These CPU measurements establish how to run a fixed workload. Interactive latency, GPU memory, device limits and sustained frame times must later be measured on actual target devices.

[Workload implementation](workloads.py) · [Scene definitions](../scenes/README.md) · [Check replay correctness](../README.md)
