# Water and temperature on a moving print

[Water and temperature on a moving print · PNG](moving-print.png)

Water and temperature occupy different regions of the same sheet. Alongside the two maps are measured and predicted profiles, the complete reserved 500 Hz cooling history, and the coldest position in the 300 Hz print.

[Thermal comparison](../../reference/cases/printing/thermal-prints.md) · [Infrared observations](../../research/studies/print-geometry/infrared-transients.md)

The comparison combines complete runs with finer early-time checkpoints at 1 and 10 s.

## Replay

Run from the repository root.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m reference.cases.printing.thermal_print --jobs 4 --output /tmp/nf-heat.json
python3 -m reference.cases.printing.thermal_print --speed .05 --frequency 300 500 --time 1 10 \
    --dx .04 --dy .02 --step .015625 --side 5 --margin 7 --jobs 4 --output /tmp/nf-heat-early.json
python3 -m reference.cases.printing.thermal_compare /tmp/nf-heat.json --refinement /tmp/nf-heat-early.json \
    --figure examples/moving_print/moving-print.png
```
