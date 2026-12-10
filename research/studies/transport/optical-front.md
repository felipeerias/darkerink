# Local wetting times in cellulose chromatography paper

Ma, Kinzer-Ursem and Linnes measured the rise in local water content as a front passed four positions on Whatman 3030-866 cellulose chromatography paper. The signal took about 0.34 s to rise from 10% to 90% water content at 2.5 mm and about 3.83 s at 10 mm. A solver that moves an abrupt dry-to-wet interface past each point predicts zero for both intervals. The local rise time gives a second check alongside front travel time. Slower advance can lengthen the rise even at the same spatial transition width. [Ma et al. (2024), Eq. 13 and Fig. 2B](https://doi.org/10.1021/acs.analchem.3c05982) · [Supporting Information, pp. S11–S12, Fig. S5](https://doi.org/10.1021/acs.analchem.3c05982.s001)

The authors placed strips on glass slides and used transmitted-light microscopy with a measurement spot about 46 µm in diameter. They converted transmitted intensity to relative water content using `ω = 1 − ln(I / I_sat) / ln(I_dry / I_sat)`, where `I_dry` and `I_sat` are the dry and saturated readings. Figure S5 plots dimensionless water content against seconds since the start of the run. The red curves are experimental. The authors fitted their pore-size spread using these measurements, which makes the blue model curves unsuitable as independent observations. Figure S4 shows a different material, AE99 nitrocellulose. [Experimental methods and Eq. 13](https://doi.org/10.1021/acs.analchem.3c05982) · [Figures S4–S6 and cellulose methods](https://doi.org/10.1021/acs.analchem.3c05982.s001)

| Distance from source (mm) | Time at 10% (s) | Time at 50% (s) | Time at 90% (s) |
| ---: | ---: | ---: | ---: |
| 2.5 | 0.27 | 0.32 | 0.61 |
| 5.0 | 0.71 | 0.76 | 1.10 |
| 7.5 | 1.42 | 1.77 | 3.54 |
| 10.0 | 3.00 | 3.44 | 6.82 |

These are readings from the plotted lines. One horizontal pixel spans 0.049 s. Line thickness, noise and the slope at the chosen level affect the time estimate. At 10 mm the red pixels near 90% span 6.38–7.17 s. Figure S5 gives no replicate dispersion. For a new cellulose comparison, one possible split is to calibrate the time scale and transition shape at 5 mm, then score the other three locations with those parameters fixed. Transferring these times to another paper would require its own calibration. The authors’ 82.5% visible-front threshold was fitted to their AE99 penetration-length data. The curves can test local filling on the Ma specimen. Calibrating a camera threshold for Liu’s grade 102 paper or checking stored mass requires separate observations. [Ma et al., Results and Supporting Information](https://doi.org/10.1021/acs.analchem.3c05982)

## Reproduce the readings

The supplemental PDF is available from ACS Figshare under CC BY-NC 4.0. Run the commands in a temporary directory with curl, Poppler, Python 3, Pillow and NumPy. PDF page 12 embeds four 877 × 658 pixel panels in order of increasing distance. Pixel coordinates use a top-left origin. The 0 and 30 s ticks lie at columns 120 and 731, and water contents 0 and 1 lie at rows 545 and 107. The script reports the median horizontal coordinate of red pixels within two rows of each level. The early-time crop excludes the legend. [Figshare source record](https://acs.figshare.com/articles/journal_contribution/Two-phase_Porous_Media_Flow_Model_Based_on_the_Incompressible_Navier_Stokes_Equation/25438753)

```sh
curl -fLsS https://ndownloader.figshare.com/files/45139048 -o ma-si.pdf
echo 'a27720b7b23e248c87466a77c4f06443293403061195b646828f69cff130398d  ma-si.pdf' | sha256sum -c -
pdfimages -f 12 -l 12 -png ma-si.pdf s5
python3 - <<'PY'
import numpy as np
from PIL import Image

for index, distance in enumerate((2.5, 5, 7.5, 10)):
    panel = Image.open(f"s5-{index:03d}.png").convert("RGB")
    assert panel.size == (877, 658)
    red, green, blue = np.asarray(panel, dtype=int).transpose(2, 0, 1)
    measured = (red > green + 50) & (red > blue + 50)
    times = []
    for level in (0.1, 0.5, 0.9):
        row = round(545 - (545 - 107) * level)
        _, offsets = np.nonzero(measured[row - 2:row + 3, 120:370])
        times.append(np.median(offsets) * 30 / (731 - 120))
    print(f"{distance:4.1f} mm", *(f"{time:.2f}" for time in times))
PY
```
