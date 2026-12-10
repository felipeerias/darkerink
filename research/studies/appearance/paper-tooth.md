# Paper tooth, cavity water and dry pigment

## Height of an actual sheet

Duncan, Vicenzi and Brogdon-Grantham measured a pristine sample of rough, gelatin-sized Arches watercolour paper by three-dimensional visible-light microscopy. They report an **areal RMS height** `Sq = 6.5 ± 0.8 µm` after levelling the surface, using focal stacks spaced 0.75 µm vertically. This gives a comparison in physical units for the RMS of a model height field. Peak-to-valley relief, crest spacing, the area below a spill level and the elevation of the wetted sheet require separate measurements. The authors' subsequent dry soot and eraser trials concern a different deposition process. [Duncan et al. (2022), methods and Figs. 2 and 6](https://doi.org/10.1017/S1551929521001516)

For a height field sampled on a regular grid, evaluate `Sq = sqrt(mean((z − mean(z))²))` on a level patch, using the same units and comparable observation scale. For example, a sinusoidal groove profile with 20 µm peak-to-valley depth has `Sq ≈ 7.1 µm` over a full period. A different valley shape at the same depth can have a different RMS and hold a different water volume. Assigning a generated sheet the observed RMS alone leaves its drainage and storage unconstrained.

An accompanying audit estimates the relief in Duncan's Figure 2a after averaging to the crossed strokes' 100 µm grid. It compares the result with synthetic paper patches and documents other artist-paper topography sources. [Scale-matched measurements and stroke comparison](../../../reference/paper/paper-relief-audit.md)

## Pigment in valleys

Cathy Jennings painted QoR Ultramarine Blue (PB29) and QoR Quinacridone Magenta (PR122) on Fabriano traditional white, cold-pressed, 300 g/m² paper. Her paired examples show ultramarine collecting in the surface depressions and magenta giving a more even wash. These are observations of named paint formulations. The study gives neither a registered elevation map nor a measurement of dry pigment mass at each elevation. [Jennings (2014), *Just Paint* 31, p. 4](https://www.justpaint.org/wp-content/uploads/2015/11/JP31.pdf)

Bruce MacEvoy rated the visible and tactile texture of dilute washes on a five-point scale from smooth (0) to coarsely granular (4). The score includes flocculation, which can produce visible grain even without preferential settling in valleys. The table covers every manufacturer with scored single-pigment PB29 blue and PR122 paints in both colour tables. Ranges include all scored blue variants from that manufacturer. [Scoring method](https://www.handprint.com/HP/WCL/pigmt8.html) · [PB29 paint data](https://www.handprint.com/HP/WCL/waterb.html) · [PR122 paint data](https://www.handprint.com/HP/WCL/waterc.html)

| Manufacturer | PB29 granulation score | PR122 granulation score |
| --- | ---: | ---: |
| Holbein | 4 | 0 |
| MaimeriBlu | 2–3 | 0 |
| Rowney Artists | 3 | 0 |
| Schmincke | 1 | 0 |
| Sennelier | 1 | 1 |
| Utrecht | 2 | 0 |
| Winsor & Newton | 2–3 | 0 |

The independent swatches support the observed tendency in six of seven within-manufacturer comparisons, with one tie. This is an ordinal appearance comparison. It provides no numerical conversion to pigment mass, settling velocity, or valley capture efficiency. The tie matters when selecting parameters for paints with the same Colour Index codes.

## Water visible in cavities during drying

González-Gutiérrez et al. immersed cold-pressed Fabriano paper (300 g/m², 25% cotton) in pure water for three minutes, then followed drying on a glass plate. The images in Fig. 7a show puddles (I), water retained in shallow surface cavities (II), then a dull surface with water still inside the sheet (III). Figure 7d supplies a separate quantitative observation. Each of four drying traces carries a mark for each stage. Reading their centres gives these ranges. [González-Gutiérrez et al., Methods and Fig. 7](https://arxiv.org/pdf/1909.09098v1)

| Stage | Time of marked observations (s) | Water mass / paper mass |
| --- | ---: | ---: |
| I, puddles | 915–1501 | 0.523–0.566 |
| II, cavity water | 1066–1681 | 0.509–0.553 |
| III, water within sheet | 1201–1815 | 0.496–0.539 |

The four samples pass through the stages in order. The observed mass-ratio ranges overlap from about 0.523 to 0.539. A single threshold on total water content cannot separate the marked stages across sheets. The plotted points sample each stage at particular times. They supply neither transition times nor the fraction of water in valleys. The corresponding stain-growth measurements use a different observable. [Stain-growth replay](README.md)

Reproduce the readings using Python, Pillow and Poppler, with the same arXiv v1 PDF used for the stain-growth replay. The script identifies the coloured markers in the native 1500 × 1099 raster on PDF page 27. One pixel corresponds to about 2.1 s or 0.0009 in mass ratio. Rounding and digitisation uncertainty are small compared with differences across the traces. The source images remain with their respective publishers.

```sh
python3 research/studies/appearance/measure_cavity_stage.py /tmp/appearance-gonzalez.pdf
```

## Physical scope

A connected, shallow film can pool in depressions as its free surface levels. Thin-film studies on patterned solid substrates also show ridges and troughs produced by surface tension. For pure water near room temperature the capillary length `sqrt(γ/(ρg))` is about 2.7 mm. At lateral scales well below this length, curvature and wetting can strongly affect which ridges a contact line crosses. A fixed height field with head-driven redistribution is a testable approximation for the pooling direction. Substrate-specific spill heights, wetting hysteresis, swelling and pigment-specific retention rates need separate evidence. The most discriminating further comparison would use a registered height map and post-drying pigment map of one specimen, or a measured sequence showing cavity occupancy at known water doses. [Gaskell et al., thin-film flow over topography](https://doi.org/10.1017/S0022112004009425)
