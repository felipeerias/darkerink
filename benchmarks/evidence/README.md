# Physical evidence for the evaluation bench

Run the report from the repository root. It works offline, writes JSON to standard output and identifies the observations, units, calibration split and provenance of each comparison. A signed error is prediction minus observation. A photograph that cuts off part of the stain gives only a lower bound on diameter, so its score reports the minimum possible shortfall. These errors quantify model agreement with particular experiments. Implementation parity and performance have separate measurements.

```sh
OPENBLAS_NUM_THREADS=1 python3 -m benchmarks.tools.evidence > /tmp/darkerink-evidence.json
```

| Case | What the report compares | Where the prediction comes from |
|---|---|---|
| Japanese ink on washi | Stock and dilute dark and pale rises after a 60 s dip and drying. Dilute dark rise is 2.33 mm against 20.2 mm. | Archived runs at the stock-calibrated mobility, averaged over the five simulated seeds. [Study and material limits](../../research/studies/ink-dilution/README.md) |
| Fabriano, three prewetting stages | Equivalent diameters of six photographed stains, including both crop bounds in stage I. The internally wet case gives 37.6 mm against 16.2 and 5.0 mm. | Archived freely advancing runs with the same pigment cutoff, mesh and step. The early and late images within each stage share a single prediction. [Photo scale bars and replay](../../research/studies/wash-refinement/README.md) |
| Fabriano, dry drop | Peak radius, width at half the excess peak signal, and intensity error at nine excluded radial samples. Circular averaging and stain shape both affect this measurement. | Archived finite-width capture candidate at 0.025 mm and 1.25 s. Peak radius is 0.993 of the stain radius against 0.920 measured. [Rim comparison](../../research/studies/wash-refinement/README.md) |
| Round brush turning on canvas | Six distances below the outgoing arm of a 90° turn, with axes and lag measured separately. | Reruns the centroid calculation. RMS is 0.216 mm. [Karimov et al. observations and CC BY 4.0 attribution](../../research/studies/brush-turns/README.md) |
| Dye on saturated nitrocellulose | Positions and widths in late-time optical dye profiles. At 40 minutes the measured width is 4.38 mm and the analytical prediction is about 1.50 mm. | Refits the drift to the early midpoints and evaluates the analytical transport solution. [Observations, finite-volume replay and refinement](../../reference/cases/strips/saturated-dye.md) |
| Dry 五百 ink on polyester | Lightness of three preparations. The 70% preparation was excluded from the fit. | Evaluates the shipped carbon channel with the measured neutral backing. [Named ink observations](../../research/studies/appearance/README.md) |
| Dry tube-watercolour mixtures | Spectral reflectance RMSE, mean and 90th-percentile ΔE76 on 348 two-to-four-paint mixtures. All single-tube recipes belong to calibration. | Reads the [archived rounded scores](watercolour-scores.json). Supplying the original datasets reruns the comparison. [Renderer measurements](../../reference/optics/paint-optics.md) |
| Photographed glaze chart | Fifteen reversed paint pairs. Single-pass strength predicts their signed RGB differences with 39.88 levels RMSE. Predicting zero gives 61.66. | Recomputes an absorption-only photographic control from the separate single-coat and bare-paper patches. [Chart measurements and interpretation](../../research/studies/optics-deformation/README.md) |

Three records include additional spatial and transfer checks:

- **Japanese ink.** `matched_apex` gives the observed 10th–90th percentile span of column-front heights and the maximum model *upper bound* over five archived seeds, for each printed contrast. The diluted specimen spans 2.62–3.19 mm. With pale-fitted mobility the largest upper bound across contrasts is 0.56 mm. With stock mobility none of the seeds reach these apices. The JSON distinguishes an unreachable apex from a zero-width front. The three contrasts sample one specimen. [Spatial measurements and bound derivation](../../research/studies/ink-dilution/front-shape-and-transfer.md)
- **Fabriano spread.** `open_path_storage` fixes the storage depth fitted to early stage III, then leaves initially connected prewet paths open. The diagnosis includes both times in every stage, preserves the crop bounds in I, and marks which target entered the fit. The finer run predicts 16.21 mm for early and late III against 16.24 and 5.03 mm. [Fit and transfer controls](../../research/studies/wash-refinement/surface-storage-and-rim-geometry.md)
- **Fabriano rim.** `outline_control` reports circular and locally edge-aligned peak positions and widths for each of seven panels, both for photographed signal and for a one-pixel line on its observed contour. The thin-line circular widths span 0.104–0.184 of maximum radius. One geometry can therefore broaden a circular profile before any transport model enters the calculation. Null widths indicate an unmeasurable half-peak crossing. [Contour measurement and geometry control](../../research/studies/wash-refinement/surface-storage-and-rim-geometry.md)

Records marked `archived_cpu_predictions` summarise specific previously executed models, grids and steps. The report checks the selected case keys and the alignment of the rim predictions with the held-out observations. To evaluate a change to those models, run the study command in the record and compare its new results. `recomputed_cpu_predictions` and `recomputed_analytical_predictions` run on every invocation.

The raw watercolour swatches stay with the authors. To recompute their scores, pass the three local files listed below. The calibration code checks their SHA-256 digests and evaluates the shipped optical tables. This writes no coefficient files. The machine-readable report identifies this mode as `recomputed_from_local_raw_spectra`. The CIE display weights carry CC BY-SA 4.0 attribution in their own file. [Originals, licences and download commands](../../research/studies/spectra/README.md#replay) · [Coefficient provenance](../../reference/optics/paint-optics.md#replay-and-provenance)

```sh
OPENBLAS_NUM_THREADS=1 python3 -m benchmarks.tools.evidence \
  --watercolour-inputs /tmp/asadi-swatches.zip /tmp/cie-observer.csv /tmp/cie-d65.csv
```
