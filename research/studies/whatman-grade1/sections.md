# Water held in Whatman Grade 1 paper

Rath, Sathishkumar and Toley measured water uptake in consecutive sections of a horizontal Whatman Grade 1 filter-paper strip. Figure S7 shows five profiles at 3, 5, 7, 9 and 11 minutes. The black squares give the experimental means. We recovered 48 of the 50 nominal section means. The red series shows the authors’ simulation. [Section readings](sections.csv) · [Primary study, p. 8760](https://doi.org/10.1021/acs.langmuir.8b01345) · [Supporting information, Fig. S7, p. S10](https://doi.org/10.1021/acs.langmuir.8b01345.s001)

The researchers cut 10 × 120 mm strips, laminated one side with pressure-sensitive adhesive, marked every 10 mm and supplied water from an end reservoir. The general method describes orange dye. The authors mention colourless Grade 1 photographs in Figure 4C, and Figure S7 gives no separate dye concentration. Relative humidity was at least 80%. At the chosen time they disconnected the reservoir, cut and weighed each section. The resulting observable is sectional water mass expressed as a fraction of the water mass at full saturation. The study also recorded videos of the advancing front. At least three strips contributed to each time point. Error bars show one standard deviation across replicates. Sections within one strip share a flow history. The authors give a 10 × 100 mm computational domain, and Figure S7 covers the first 100 mm. The locations of the actual cuts and any redistribution during cutting and weighing are unavailable. [Experimental and theoretical methods, pp. 8759–8761](https://doi.org/10.1021/acs.langmuir.8b01345)

We interpret the ten half-centimetre marker positions as centres of 10 mm sections measured from the inlet. The benchmark uses the 180 s and 300 s profiles for its one-rate calibration. The 420 s, 540 s and 660 s profiles are reserved. The 180 s panel has no recoverable experimental centre at 95 mm. At 540 s the red series covers almost all of the 85 mm square and clips the usable lower end of its bar. Both sections are omitted. The CSV includes an SD wherever both ends of the bar could be resolved, giving 35 spreads. Blank SDs indicate missing readings. Small positive values near dry sections are preserved.

## Check on the reserved observations

The 300 s and 420 s black means coincide to within 0.005 saturation at every section. Their RMS difference is 0.0024, about 0.6 native vertical pixels. Integrating the ten sections gives equivalent filled lengths of 42.68 and 42.56 mm. The two panels have visibly different error bars at several locations. For example, at 5 mm the plotted SD is approximately 0.138 at 300 s and 0.076 at 420 s. The two red curves differ by 0.0510 RMS across the same sections. These comparisons use each panel’s own axes. The near-identical means make the 420 s profile weak evidence of time transfer after calibration on 300 s. Report the 540 s and 660 s scores alongside the predeclared three-time score. The source gives no explanation for the coincidence. Its 2019 correction concerns attribution of the pressure measurement method to Buser. [Fig. S7](https://doi.org/10.1021/acs.langmuir.8b01345.s001) · [Correction](https://doi.org/10.1021/acs.langmuir.8b04243) · [Buser’s pressure measurement method](https://hdl.handle.net/1773/38064)

## Verify the digitisation

The ACS supplement PDF has SHA-256 `1aea084fb938325e21f2b3615030bbc0c53a60db9a643e5d6343db6cfa6bbb46`. Download it and extract the JPEG-backed strips on PDF page 10. Stack the first seven PNGs vertically, in order, without any rescaling. They form the 1842 × 966 pixel Figure S7. The remaining strips belong to Figure S8. [Source PDF](https://ndownloader.figshare.com/files/12441779)

```sh
curl -fLsS https://ndownloader.figshare.com/files/12441779 -o /tmp/rath18-si.pdf
pdfimages -f 10 -l 10 -png /tmp/rath18-si.pdf /tmp/whatman-page10
```

Coordinates below start at the top left of the stacked figure. At each nominal section centre, read the centre of the black square. If the red curve partly covers a square, use both error-bar caps when visible, or recover the centre from the exposed square edge and the neighbouring marker size (about 10 pixels). The CSV reports half-pixel readings. A clearly visible centre can shift about 1 px (0.004 saturation), and a partly covered square about 2–3 px (0.008–0.012). These are digitising estimates. The experimental SDs can be much larger.

| Panel | Time (s) | x at 0, 100 mm (px) | y at 0, 1.2 saturation (px) |
| --- | ---: | --- | --- |
| A | 180 | 98, 544 | 398.5, 99.5 |
| B | 300 | 712, 1167 | 383, 91.5 |
| C | 420 | 1343, 1794 | 395, 101 |
| D | 540 | 468, 921 | 884.5, 594.5 |
| E | 660 | 1073, 1537 | 879, 585 |

Convert a square’s pixel ordinate with `Se = 1.2 × (y0 − marker_y_px) / (y0 − y1.2)`. For two visible caps, `SD = 0.6 × (bar_bottom_y_px − bar_top_y_px) / (y0 − y1.2)`. Round to three decimals. The horizontal frame extends below zero saturation. Use the labelled zero tick for calibration.

The last CSV column is the section average of the authors’ plotted red simulation, included as a check on reproducing their calculation. To regenerate it, use Pillow to read the seven RGB PNGs and NumPy to stack them with `np.vstack`. For each panel, apply the following to the stacked RGB array and the pixel coordinates above. It keeps continuous red curve segments and removes the small red legend sample. In panel E a black square splits the trace into two components. The final interpolation spans at most one missing pixel at the endpoints.

```python
import numpy as np
from scipy import ndimage

def published_section_means(rgb, x0, x100, y0, y12):
    top = round(y12) - 10
    bottom = round(y0) + 12
    r, g, b = rgb[top:bottom + 1, x0:x100 + 1].astype(int).transpose(2, 0, 1)
    red = (r > 105) & (r - g > 80) & (r - b > 70)
    labels, _ = ndimage.label(red, np.ones((3, 3), dtype=int))
    trace = np.zeros_like(red)
    for number, bounds in enumerate(ndimage.find_objects(labels), 1):
        if bounds[1].stop - bounds[1].start > 30:
            trace |= labels == number
    columns = np.flatnonzero(trace.any(axis=0))
    ordinate = [top + np.median(np.flatnonzero(trace[:, x])) for x in columns]
    x_mm = columns * 100 / (x100 - x0)
    means = []
    for left in range(0, 100, 10):
        right = left + 10
        points = np.r_[left, x_mm[(x_mm > left) & (x_mm < right)], right]
        y = np.interp(points, x_mm, ordinate)
        means.append(np.trapz(1.2 * (y0 - y) / (y0 - y12), points) / 10)
    return means
```

Measured against the available experimental means, the red curve has sectional RMSE 0.0766, 0.0793, 0.0692, 0.1077 and 0.0514 at the five times in order. Giving each time equal weight yields RMSE 0.0797 over 7, 9 and 11 minutes and 0.0844 over 9 and 11 minutes. These scores quantify predictions displayed in the paper. The finite line width, typically around 10–12 pixels, limits the precision of this readback.
