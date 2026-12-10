# Why tooth height changes a brushstroke

The blue and yellow crossing responds to the horizontal shape of the tooth as well as its height. Broadening the ridges while preserving their RMS height took fine-scale variation in the dry blue pigment from **39.8% to 3.7%** in the deep case. The gentler surface still produced broad pools of colour. The 0.25–0.5 µm rows in the earlier grid remain useful visual references for that particular paper pattern and brush load. A physical calibration needs the horizontal scale at which the height was measured. [Original grid](../../examples/crossed_strokes/tooth-fluidity-fine.png) · [Equal-height comparison](../../examples/crossed_strokes/paper-relief-audit.png)

![Surface profiles above the corresponding dry blue and yellow strokes, comparing the original ridges and broader ridges at the same sampled RMS height](../../examples/crossed_strokes/paper-relief-audit.png)

## What the implementation does

The grid scales a single signed elevation map vertically. It was generated at 66.7 µm per cell from several assumed fibre and formation scales, then averaged to 100 µm cells. The native full sheet has 6.5 µm RMS height. The 48 × 48 mm crop used for paint has 6.21 µm after sampling. A 100 µm grid cannot resolve periodic features shorter than 200 µm, and gradients near that limit are poorly represented. The scene format already accepts a measured elevation array in micrometres, and its separate procedural generator supports a wavelength in millimetres. [Paper used in the grid](../../examples/shared/grain.py) · [Scene inputs](../painting-v1.md#setting-paper-tooth)

Surface liquid moves between neighbours according to the water above the higher of their two bed elevations. At the assumed water density, 1 µg/mm² corresponds to 1 µm of water depth. Suspended pigment moves with the donor water. Consequently, taller steps between adjacent cells can isolate thin films, even when the overall brush load is unchanged. This is an effective spill rule. The local meniscus, contact angle and contact-line pinning on real fibres are unresolved. The crossed-stroke grid replays the same brush doses and uses the same visible paper grain for every height. Direction-dependent transport *inside* the paper is a separate property, held isotropic here. [Face flux and pigment transport](../transport/sheet.py) · [Crossing replay](../../examples/crossed_strokes/flow_grid.py)

The checks cover lakes at rest, filling and spilling over a known ridge, conservation of water and pigment, a constant vertical offset, and mesh refinement on a smooth flooded bed. A new check compares a partly wet, asymmetric 2D bed against an independently assembled integration of the same flow law. Halving the time step three times reduced water-depth RMS error from 0.0121 to 0.00157 µm and pigment RMS error from 0.000504 to 0.0000649 µg/mm². This supports the implementation of the chosen law. Whether its spill thresholds exaggerate pigment trapping on actual art paper remains open. [Independent water and tracer check](../tests/test_paint_relief.py) · [Scene and scan checks](../tests/test_paper_relief.py)

The original movie helper used absolute elevation for depleted-brush contact. Adding 15 µm everywhere on the same 1 µm-amplitude cosine bed changed delivery from 13.59 to 23.32 µg in the original probe. The movie and scene runner now share a correction in the brush solver. Each moving footprint takes its own mean support height. Translating the sheet vertically or changing relief outside the contact patch preserves the local dose. The crossing grid prescribes the same brush dose independently of the contact model. [Brush implementation](../brush/contact.py) · [Datum and remote-ridge test](../tests/test_paint_brush.py)

## Same height, different slopes

At 0.25× surface mobility, the second surface in each pair uses the same elevation map smoothed laterally with a Gaussian of standard deviation 0.6 mm, then restored to the original sampled mean and RMS. At 6.21 µm sampled RMS, the dimensionless RMS slope fell from 0.0335 to 0.00794. Typical feature widths increased. The x/y distances at which elevation autocorrelation first falls to 1/e changed from 0.48/0.37 mm to 1.69/1.54 mm. Broadening changes valley shape and connectivity too. These runs demonstrate sensitivity to the geometry as a whole.

| Nominal RMS tooth | Sampled RMS tooth | Geometry | Fine blue pigment variation | Dry colour difference from flat transport |
| ---: | ---: | --- | ---: | ---: |
| 0 µm | 0 µm | Level | 0.91% | 0.00 |
| 0.5 µm | 0.477 µm | Original | 4.09% | 2.91 |
| 0.5 µm | 0.477 µm | Broader | 0.93% | 0.85 |
| 6.5 µm | 6.206 µm | Original | 39.80% | 27.52 |
| 6.5 µm | 6.206 µm | Broader | 3.68% | 7.24 |

Both metrics use the same 4 × 3 mm blue-only patch. The first measures the RMS of dry pigment mass after subtracting a Gaussian local average (0.4 mm standard deviation), divided by mean dry pigment mass. The second measures the RMS difference in rendered RGB on a 0–255 scale across all three channels, without spatial filtering. The transverse RMS width of the blue arm was 1.80–1.84 mm across all five runs. Most of the visible change was inside the stroke. The figure shows the two deep cases and a central height profile on the same horizontal scale. [Replay and measurements](../../research/studies/appearance/audit_surface.py)

## Measurements we can use

- **Absolute height on rough Arches.** Duncan, Vicenzi and Brogdon-Grantham report levelled areal RMS height (`Sq`) of **6.5 ± 0.8 µm** for pristine, gelatin-sized rough Arches 300 g/m². The 0.75 µm number in the methods is the focus-stack step in the vertical direction. Transferring the reported RMS to our 100 µm cells assumes the same range of lateral feature sizes contributes to both measurements. [Duncan et al., methods and Figs. 2 and 6](https://doi.org/10.1017/S1551929521001516)
- **Smooth and rough artist papers at several scales.** Lewthwaite's confocal maps cover 282 × 211 µm patches on smooth 100 g/m² and rough 210 g/m² Khadi cotton papers. Approximate readings from Fig. 53 put whole-map mean absolute height (`Sa`) at 5.2 and 6.2 µm respectively, while the fine residual at the fibre surfaces gives around 0.7 and 0.5 µm. Even the ordering depends on the scale. The author also describes millimetre-scale finish outside the microscope's field of view. The different grammages, one displayed map per finish, and the distinction between `Sa` and `Sq` limit comparison with our grid. [Lewthwaite, pp. 103–107 and Figs. 50–53](https://pure.manchester.ac.uk/ws/portalfiles/portal/356239637/FULL_TEXT.PDF#page=107)
- **Artist-paper patterns available for download.** The NTU *Substrate profiles for MNPR* archive includes rough Arches, cold-pressed Fabriano and Terschelling, and hot-pressed Fluid and Fluid100. We verified the published checksum of the light archive and inspected named map files. The 2400 dpi original scans have nominal lateral sampling of 10.6 µm. The derived maps were reconstructed from different lighting directions, vertically rescaled, and edited to tile. Use those maps for pattern and orientation. Their exported height channel has no documented calibration in micrometres. [NTU dataset](https://doi.org/10.21979/N9/HI7GT7) · [Authors’ reconstruction and editing procedure](https://mnpr.artineering.io/substrates/extraction-tutorial)
- **Spacing and grain direction.** Lee et al. attributed 56–87% of the measured roughness contribution to wavelengths between 0.1 and 1 mm in five industrial paper and board grades. Alam et al. measured roughness spectra along and across the machine direction and found differences that varied by grade and wavelength. These studies give procedures for describing spacing and direction. The grades and the observables differ from wet watercolour paper. [Lee et al., Table 2](https://www.ktappi.kr/articles/xml/8111/) · [Directional topography study](https://doi.org/10.3183/NPPRJ-2011-26-04-P468-475)

## Rough Arches at our grid spacing

Figure 2a in Duncan et al. includes a colour-coded elevation map with vertical and horizontal scales. We recovered approximate elevations using the printed colour legend, excluded lettering and the scale bar, removed a best-fit plane, and averaged heights within 100 × 100 µm cells. On three overlapping crops with four grid placements each, the figure-pixel RMS height was 5.77–7.07 µm. Averaging to the simulation grid left **5.10–6.35 µm** on those same footprints. This range measures sensitivity to cropping and grid placement within one displayed patch. Raw instrument heights, replicate patches and the surface under wet paint would each provide different information. [Duncan et al., Fig. 2a](https://doi.org/10.1017/S1551929521001516) · [Digitisation and sensitivity checks](../../research/studies/appearance/measure_arches_relief.py)

The central strip had a 1.5 × 0.7 mm footprint. Dividing the simulated surfaces into 2,176 nonoverlapping patches of that size and removing a plane from each gives a closer comparison. Each slope uses centred differences on the 100 µm grid and one-sided differences at the edges.

| 1.5 × 0.7 mm patch | Local RMS height (µm) | Local RMS slope (µm/µm) |
| --- | ---: | ---: |
| Arches figure, four grid placements on one strip | 5.75–5.87 | 0.055–0.058 |
| Original deep simulated sheet, median (10th–90th percentile) | 3.88 (2.92–5.16) | 0.033 (0.026–0.042) |
| Broadened deep simulated sheet, median (10th–90th percentile) | 0.66 (0.35–1.15) | 0.0038 (0.0023–0.0061) |

Broadening reduced pigment mottling while shifting the simulated geometry further from this rough Arches patch. This makes it important to test the water and pigment response as well as the input geometry. [Synthetic patch comparison](../../research/studies/appearance/audit_surface.py) · [Arches patch measurement](../../research/studies/appearance/measure_arches_relief.py)

## What would justify changing the model

First compare our synthetic surfaces with published surfaces on corresponding physical patches and at the same grid resolution. Record amplitude (`Sq`), RMS slope (`Sdq`), and the two-dimensional autocorrelation or directional power spectrum. These describe how much the sheet rises, how steeply, how far texture persists and which direction it follows. Ridge patterns can live directly in an imported height map. For a procedural paper, two correlation lengths along and across a measured grain angle could capture a preferred direction. For pooling, also measure how much water connected depressions can hold before spilling. Surfaces with similar height and slope statistics can drain differently. [ISO 25178-2 areal surface texture parameters](https://www.iso.org/standard/74591.html) · [Height-map input](../painting-v1.md#setting-paper-tooth)

The remaining evidence gap is a calibrated surface paired with cavity occupancy at known water loads or with a registered dry watercolour deposit on the same specimen. Published Fabriano observations give a qualitative check on cavity water and pigment-specific accumulation. If measured geometry corrects the spatial scale of mottling across independent swatches and paint loads, changing the input surface may be sufficient. If it still overconcentrates pigment, investigate wetting and pigment retention before tuning another height. [Cavity-water and pigment evidence](../../research/studies/appearance/paper-tooth.md)

Run from the repository root with NumPy, SciPy and Matplotlib.

```sh
OPENBLAS_NUM_THREADS=1 python3 -m unittest reference.tests.test_paint_relief reference.tests.test_paper_relief
OPENBLAS_NUM_THREADS=1 python3 -m research.studies.appearance.audit_surface \
    --jobs 4 --figure examples/crossed_strokes/paper-relief-audit.png
python3 -m research.studies.appearance.measure_arches_relief
```

The Arches script downloads and verifies the publisher's Figure 2. Supply the original full-size JPEG as a positional argument to replay offline.
