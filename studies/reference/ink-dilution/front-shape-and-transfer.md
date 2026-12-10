# Matching the highest point still misses the shape of the ink front

The stock strip reproduced in Figure 2 has a **1.88 mm** spread between the 10th and 90th percentiles of the front height across its width. The diluted specimen gives **2.62–3.19 mm** as the print threshold varies. On five virtual sheets, even choosing a separate visibility threshold to match each observed highest point allows at most **0.94 mm** for stock and **0.56 mm** for diluted ink in the pale-height fit. This is a spatial constraint on the present deposit field. It complements the published maximum heights and box dimensions. [Uchiyama and Yamauchi, Figure 2 and Tables 2–3](https://www.jstage.jst.go.jp/article/fiber/66/8/66_8_199/_pdf/-char/ja) · [Original strip measurements](../../japanese-ink-strip/README.md) · [New measurements](front-observations.json)

## Where the front runs across the strip

We reused the earlier checksum-pinned plate extraction, Japanese panels D and I, 20 mm width, pencil-line registration and approximately 1 mm side margins. At each of three levels between immersed ink and blank paper we found the mark connected to the bath, including diagonal neighbours. In every column its height is the distance from the dip line to the furthest connected ink pixel, with a value of zero for an empty column. The central span is the 90th percentile minus the 10th. It records how far substantial portions of the edge lead or lag, even when one narrow finger sets the highest point. The three thresholds sample the same printed specimen. They do not recover the original scanner response or provide a statistical interval. [Plate extraction](../../japanese-ink-strip/figure2.py) · [Spatial measurement](front_shape.py)

| Specimen and fraction from dark to light | Highest point (mm) | Median height (mm) | Central span (mm) | Largest allowed model span, five seeds (mm) |
|---|---:|---:|---:|---:|
| Stock, 0.25 | 6.59 | 5.46 | 1.88 | 0.94 |
| Stock, 0.50 | 6.64 | 5.55 | 1.88 | 0.94 |
| Stock, 0.75 | 6.68 | 5.65 | 1.88 | 0.89 |
| Dilute, 0.25 | 21.50 | 18.92 | 2.62 | 0.56 |
| Dilute, 0.50 | 22.86 | 20.70 | 3.19 | 0.52 |
| Dilute, 0.75 | 23.70 | 21.64 | 2.70 | 0.47 |

Stock uses the stored stock dark-rise calibration. Dilute uses the earlier fit to the group mean pale rise. The comparison samples the final dry mass at the plate's pixel pitch, about 0.047 mm. Any spatially uniform monotone darkening law on local mass that leaves clean paper blank produces a connected mask from some positive mass cutoff. Lowering the cutoff nests the old mask inside the new one, so every column height and each percentile can only increase. We find the strictest and loosest cutoffs whose highest point is within one plate pixel of each measured value. An upper bound on the span is the 90th percentile of the loose mask minus the 10th percentile of the strict mask. Allowing each highest point its own best cutoff gives the optical model extra freedom. The new span was excluded from every calibration. For the dilute run at stock mobility *no positive mass cutoff reaches any of the three highest points*. [Cutoff search and independent exhaustive test](test_front_shape.py) · [Published calibrations and budgets](README.md)

At seed 0 the largest dilute upper bound across print levels is 0.52 mm on the original 0.25 mm mesh, 0.56 mm with half the time step at the same spacing, and 0.61 mm with that shorter step on the 0.125 mm mesh. For stock it is 0.80 mm in all three checks. Inferring the vertical scale from the nominal 5 mm immersed length instead of the panel width changes the measured stock span to 1.80 mm and dilute to 2.67–3.24 mm. On that scale the seed-0 upper bounds are 0.72 and 0.57 mm respectively. The calculation uses one selected print panel per preparation and a small set of synthetic paper realisations. Ink-dependent depth, spatially varying paper brightness, the pigments' relative contributions to luminance, and the reproduction of fine structure in the printed plate could all change the measured shape. The result rules out a scalar change of contrast as a repair for these particular fields and print comparisons. It gives no unique soot filtration or liquid-flow coefficient.

## Does one dilution factor transfer among papers?

Table 2 includes five groups of paper, with five independent strips per ink concentration. In each group the pale-rise mean is the dark-rise mean plus the mean pale fringe. Threshold B is fixed across dilutions for any one paper and differs among papers. For each held-out paper we give both comparisons its stock height and fit one parameter to the other four paper pairs by least squares in millimetres. The first comparison scales the height by a shared factor, as a sharp-front estimate would if only a common mobility ratio changed between inks and supplied duration were fixed. The second adds a shared distance as an empirical comparator. All five published papers were known in advance, so this is a retrospective transfer test. [Source, Tables 1–2](https://doi.org/10.2115/fiber.66.199) · [Paper inputs](paper-fronts.csv) · [Replay](paper_transfer.py)

| Held-out paper | Observed dilute pale rise (mm) | Multiplicative prediction (mm) | Additive prediction (mm) |
|---|---:|---:|---:|
| Chinese 1 | 35.5 | 33.36 | 31.13 |
| Chinese 2 | 26.3 | 32.09 | 31.30 |
| Chinese 3 | 26.4 | 25.74 | 28.03 |
| Japanese | 22.0 | 12.63 | 20.63 |
| Laboratory handsheet | 32.8 | 34.69 | 31.93 |
| **Held-out RMSE (mm)** | | **5.10** | **3.14** |

The four other papers give a factor of 1.831 for the Japanese sheet. It misses the observed mean by 9.37 mm. A 13.725 mm increment transfers better to this paper and still misses another paper by 5.0 mm. Neither fit measures the liquid front. The different paper thresholds, dependence between dark and fringe distances, small number of papers and common experimental protocol limit transfer. In particular, a common viscosity multiplier cannot be inferred from these visible endpoints. An additive correction has no identified physical cause here.

## What the independent evidence supports

The companion stock-ink study weighed dry binder and carbon together above the immersion line. Its load-cell observations distinguish fast initial liquid uptake from slower subsequent uptake but supply no dilute liquid trajectory on this washi. We also checked Togawa Seishi’s reported Klemm measurements at the paper-industry technology centre. Those are 10-minute pure-water measurements on the shop's catalogue papers. Even the common Hongxing brand name does not establish matching furnish, grade or lot to the target experiment. Noda's liquid-ink and inkstick particle distributions and coarse/fine mixed-ink brush demonstration support investigating size-dependent deposition. They supply neither a retained particle-size profile for the dipped strip nor a carbon-specific map at either dilution. A future model change can be scored on paper-transfer error, edge shape and the two original thresholds independently; assigning it to liquid mobility, binder transport or carbon capture requires a correspondingly independent measurement. [Companion dry-solids measurement](https://doi.org/10.2115/fiber.66.82) · [Togawa Seishi, water absorption method and paper list](https://www.togawaseishi.com/hpgen/HPB/entries/38.html) · [Noda, sections 4–5](https://www.jstage.jst.go.jp/article/kakyoshi/64/10/64_514/_pdf) · [Evidence audit](../strip/soot-evidence.md)

## Reproduce

The checked-in plate observations and the five paper pairs suffice for offline replay. The second command reproduces the 45 archived seed, model and contrast comparisons used by the physical evidence bench. Only the optional first command needs the original publisher PDF and Poppler's `pdfimages`. Both PDF checksums are in the original study record. [Source and protocol](../../japanese-ink-strip/observations.toml) · [Seed-specific bounds](front-bounds.json)

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m studies.reference.ink-dilution.front_shape --measure-plate /path/to/66_8_199.pdf
python3 -m studies.reference.ink-dilution.front_shape
python3 -m studies.reference.ink-dilution.front_shape --seeds 0 --step-scale .5
python3 -m studies.reference.ink-dilution.front_shape --seeds 0 --step-scale .5 --spacing .125
python3 -m studies.reference.ink-dilution.front_shape --seeds 0 --dip-scale
python3 -m studies.reference.ink-dilution.paper_transfer
python3 -m unittest discover -s studies/reference/ink-dilution
```
