# 5. What the Japanese strip endpoints can distinguish

Changing the capillary coefficient can fit the observed diluted dark rise, while leaving the faint band and rough boundary unexplained. Changing pigment retention or optical contrast can also fit that rise with a common assumed wet height. In the two explicit examples below those last two changes produce identical scan pixels. The published endpoints constrain stain geometry, but cannot select a unique transport law. [Uchiyama and Yamauchi, Tables 1–2](https://doi.org/10.2115/fiber.66.199)

## Inputs and controlled changes

Compare generated images with the published stock and twentyfold diluted dry-scan statistics after 60 s immersion. The [original study record](../../japanese-ink-strip/README.md) supplies the thresholds, pixel pitch, analysis width, contour routine and observed specimen deviations. Both concentrations have been inspected previously. All comparisons below are retrospective. Each row changes a stated assumption. All adjustable exponents use only dark height, leaving the pale band and roughness for evaluation.

1. **Sharp deposit.** The existing stock fit gives a 6.7 mm front. Changing only effective liquid mobility to fit the diluted rise raises the coefficient from 0.748 to 6.801 mm²/s. At 60 s a sharp deposit still gives zero faint extent and a straight edge. This diagnoses a geometric limitation of the model across the entire parameter range.
2. **Tapered deposit on uniform paper.** To expose ambiguity, assume liquid reaches a common 25 mm in both preparations. This illustrative choice exceeds both observed mean pale rises and fits inside the strip. At distance `y` above the immersion line, set relative pigment to `D = max(1 − y/H, 0)^p` and scan brightness to `I = 255 (1 − D^γ)`. Holding γ = 1, the stock dark rise determines p = 1.922. Keeping both exponents then predicts a diluted rise of 6.867 mm. One candidate changes only the diluted deposit exponent to 0.372. The other holds the stock deposit fixed and changes only the optical exponent to 0.372/1.922. The product pγ determines every pixel. The replay checks exact identity after 8-bit quantisation. The fitted brightness laws are hypothetical. They supply a counterexample to identifying retention from these images alone.
3. **Spatially variable uptake.** Perturb H across the width with five sinusoidal modes at 0.25–4 mm wavelengths, amplitudes proportional to the square root of wavelength and random phases. Nominal RMS variation in H is 7%. These assumed parameters illustrate finite-scale variation in local uptake. They come from neither a paper micrograph nor a fit to the dimension. Reuse eight seeds (0–7), paired across both concentrations and all resolutions. Keep the previous deposit exponents and use the original scanner on every image.

## Scores

Entries give the **signed prediction error** for dark rise (mm), additional pale extent (mm) and edge dimension, in that order. The variable-paper row averages eight synthetic specimens at the finest tested grid. The experimental comparison uses five real strips per preparation.

| Model | Stock errors | Diluted errors |
| --- | --- | --- |
| Shared sharp front | +0.010, −0.200, −0.113 | −13.491, −1.800, −0.506 |
| Concentration-specific sharp mobility | +0.010, −0.200, −0.113 | −0.009, −1.800, −0.506 |
| Common taper and optics | +0.041, +10.983, −0.113 | −13.333, +9.257, −0.506 |
| Change retention alone | +0.041, +10.983, −0.113 | +0.055, +2.894, −0.506 |
| Change optical response alone | +0.041, +10.983, −0.113 | +0.055, +2.894, −0.506 |
| Add variable uptake to retention candidate | +1.002, +12.601, +0.001 | +2.945, +3.602, −0.218 |

Synthetic diluted means ± between-sheet SD were 23.145 ± 0.618 mm, 5.402 ± 0.136 mm, and 1.288 ± 0.074. The observed values were 20.2 ± 1.7 mm, 1.8 ± 0.5 mm, and 1.506 ± 0.054. Matching the stock dimension closely here provides weak evidence given the large stock fringe error. A maximum rise also increases as the highest finger grows, even at unchanged mean uptake.

Sample the same physical field at 0.126, 0.063, 0.0315 and 0.01575 mm spacing, interpolating to fixed scanner pixels. The finest nodes coincide with the scanner centres. Between the last two levels, the largest distance change per paired specimen was one scan pixel and the largest dimension change was 0.103 (stock) or 0.029 (diluted). Selection of a finite box-fit range is sensitive to contour rasterisation. The replay reports these pairwise differences for every grid. This is spatial sampling of a dry endpoint construction. It has no time integrator and makes no prediction of water or soot mass.

## Replay

Use the [original strip dependencies](../../japanese-ink-strip/requirements.txt) and run `python3 replay.py` from this directory. The output includes each model’s predicted values, signed errors and synthetic spread. The original measured means and specimen deviations remain in [observations.toml](../../japanese-ink-strip/observations.toml).
