# 12. Physical stroke transitions and a paired paper change

Madono and Simo-Serra’s public supplement includes seven physical states of a printer drawing and a second drawing repeated on two paper types. They let us check an actual crossing as ink is added and a change of paper at fixed intended geometry. The [whole-drawing comparison](../marks/README.md) tests the other part of the case, using stroke-order diagrams as input. [Eurographics paper and supplementary archive](https://diglib.eg.org/items/194d937f-f7c2-4980-bea7-0cd771e103ec)

## Successive states of the printer drawing

Figure 6 on supplement page 3 shows an ideal input icon followed by seven successive physical images. This comparison uses the native 2800 × 2500 greyscale images. Index the physical panels 1–7, left to right and top to bottom. For three transitions, select a small square at a junction where new ink overlays an old mark, a separate square along the incoming stroke, and a stationary control on the previously drawn left side. The central measurement uses 50 × 50 native pixels. The script lists the coordinates. These are manually selected patches for a conditional optical test. The inputs do not give the deposited mass or time interval.

Use each panel’s 95th percentile as its white level. Let B be brightness at the junction before a stroke, and T the ratio of the neighbouring stroke’s after/before brightness. Evaluate an unchanged junction (B), an absorbing overprint (B T), and a reduced overprint (B T^γ). Fit γ to the first transition, giving 0.451, then use that value on the remaining two. The latter predictions condition on the measured incoming stroke strength. The table prints prediction minus the measured final brightness. Exposure, paper movement, drying and spatial variation of the brush load can all affect these comparisons.

| Physical panels | Observed brightness change | Unchanged error | Absorbing overprint error | Reduced overprint error | Stationary control change |
| --- | ---: | ---: | ---: | ---: | ---: |
| 3 → 4, fit | −0.327 | +0.327 | −0.194 | 0 | +0.025 |
| 4 → 5, reserved | −0.054 | +0.054 | −0.055 | +0.002 | +0.028 |
| 5 → 6, reserved | −0.218 | +0.218 | −0.110 | +0.035 | +0.002 |

Both reserved junctions darken. The unmodified overprint darkens both too much. The smaller reserved change is comparable in scale to the control drift. Using 30–70 pixel squares gives γ = 0.451–0.461 and errors of +0.002 to +0.010 and +0.032 to +0.039 for the reduced law. A single drawing supports this local test of layering. It cannot establish a soot coefficient, wet-on-wet transfer rate or brush refill history. In particular, the paper image values are camera greyscale rather than calibrated spectral reflectance.

## Paper variant

Supplement Fig. 2 shows the same diamond drawing on practice and fine paper. Use the native 2200 × 2200 panels, greyscale luminance and the same white-level convention. With a 15% darkness threshold the practice-paper mark occupies 21.37% of its canvas and the fine-paper mark 16.98%. At a fixed input drawing, transferring the practice-paper area unchanged therefore overshoots the fine-paper area by **4.39 percentage points**. Sweeping the threshold from 10% to 20% gives errors of +3.80 to +4.90 points. The comparison is sensitive to spread, contrast and capture conditions. It does not identify one material coefficient as the cause of the difference.

## Replay and extraction

Run `python3 studies/reference/sequence/replay.py` from the repository root for both comparisons. [observations.json](observations.json) contains the measured patch means and area fractions. [extract.py](extract.py) defines the rectangular windows, reading order, thresholds and source checksum. To reproduce the extraction, download the supplementary archive from the publisher and extract its PDF locally. Poppler, Python 3.11+, NumPy and Pillow are required. The images remain in the publisher’s archive.

```sh
curl -fL https://diglib.eg.org/server/api/core/bitstreams/1be39adc-0811-4fce-89ce-0f4a28f0c6c3/content -o /tmp/madono-supp.zip
unzip -p /tmp/madono-supp.zip PG23_supp.pdf > /tmp/madono-supp.pdf
python3 studies/reference/sequence/extract.py /tmp/madono-supp.pdf > /tmp/madono-observations.json
diff studies/reference/sequence/observations.json /tmp/madono-observations.json
```
