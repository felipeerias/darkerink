# Testing the published paper hydraulics on complete moving prints

Murali et al. measured where water accumulated near a nozzle, how far it remained visible behind the nozzle, and how wide the line became. On their Mondi DNS HSI NF printing paper, the larger of two published hydraulic scales shortens the low-dose wet region while moving water much too far across the line. A continuous-source calculation also finds that this scale underpredicts peak moisture. For example, at 1000 Hz and 0.05 mm/s, the table-scale model with evaporative cooling predicts a transverse width of **16.37 mm** against **5.80 mm** measured. Its centre at that section has **0.274 kg/kg** excess water against **0.777 kg/kg** measured. The same run predicts a wet end of **32.82 mm** against **38.94 mm** measured. The discrepancy has a direction as well as a size. [Original experiment](https://doi.org/10.1016/j.ijheatmasstransfer.2021.121466) · [Width and moisture measurements](../../../research/studies/transport/venditti-dynamics.md) · [Wet ends and geometry](../../../research/studies/print-geometry/README.md)

![Measured and simulated peak moisture and wet end across drop frequencies, transverse width across paper speeds, and the moisture profile at 100 Hz](hydraulic-prints.png)

## What changes between runs

Every print begins at ambient moisture. The primary comparison uses a fixed circular contact of radius 0.113 mm, the area of the earlier 0.2 mm square. Its rate is the measured 26 µg/s at 1000 Hz, scaled assuming constant mass per drop. The 94 µg/mm² internal capacity, deposited dose, surface mobility, optical conversion and detector threshold are the same for all four hydraulic laws. The radius and surface mobility are modelling assumptions. The experiment calibrated optical transmission by weighing paper after removing surface puddles. We compare the detector with internal water above ambient, and keep a separate inventory of surface liquid. [Source geometry and calibration](deposition-contact.md) · [Thesis §§3.2.1–3.2.3](https://research.tue.nl/files/188464395/20211123_Murali_hf.pdf#page=45)

The in-sheet flux in each direction is the negative gradient of the transport potential Φ. The power-eight control uses Φ(S) = 0.00477666 S⁸ mm²/s for internal saturation S. The three other cases integrate the published van Genuchten–Mualem permeability over capillary suction using the same curve shape. The matched case scales Φ(0.99) to the power-eight value, 0.004408 mm²/s. The model text gives Φ(0.99) = 0.07968 mm²/s from a permeability of 10⁻¹³ m² and viscosity of 1 mPa s. Table 3.2 gives 1.2 × 10⁻¹² m² and 0.89 mPa s, raising the potential by another factor of 13.48. The authors describe the hydraulic constants as fitted. With the curve shape fixed, the water equation constrains the product of permeability and pressure scale divided by viscosity. This comparison fits no parameter to the measured prints. [Hydraulic equations and unit conversion](contact_hydraulics.py) · [Thesis Eqs. 3.7–3.9 and Table 3.2](https://research.tue.nl/files/188464395/20211123_Murali_hf.pdf#page=56)

The primary runs retain the earlier linear drying rate of 0.000198361 s⁻¹. Two further runs per published scale use the paper’s water-activity relation. One assumes the wet surface stays at 25 °C, the other uses a local steady heat balance with evaporative cooling. Diamonds show the authors’ coupled simulation with its own deposition and heat equations. In the figure, open circles are measurements and the horizontal line in the wet-end panel marks the beginning of the 30 mm pass. [Evaporation rates and independent temperature measurements](print-mechanisms.md) · [Authors’ simulated widths](../../../research/studies/transport/venditti-dynamics-author-width.csv)

## Joint comparison

All errors below are root mean square errors. The five peaks and five ends are the 600 s frequency sweep at 0.05 mm/s. The 12 reserved wet ends include transient readings and overlap the frequency sweep. The wet end is the last centreline crossing of 0.1 kg/kg excess, measured from the nozzle towards the print start. The three width and centre checks are at 0.05, 0.2 and 1 mm/s, 20 mm behind the nozzle on a 30 mm, 1000 Hz print. Those speeds were reserved in the earlier width calibration. The 2 and 5 mm/s cases remain available in the run output as a separate group because the low delivered mass challenges the through-thickness approximation. [Benchmark splits](planar-line.md)

| In-sheet law | Drying | Peak, 5 (kg/kg) | Wet end, 5 (mm) | Reserved wet end, 12 (mm) | Reserved width, 3 (mm) | Reserved centre, 3 (kg/kg) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Power-eight | Linear | 0.457 | 19.20 | 12.76 | 0.416 | 0.351 |
| Published shape, matched at 0.99 | Linear | 0.438 | 19.30 | 12.83 | 0.380 | 0.304 |
| Model-text scale | Linear | 0.189 | 17.30 | 11.60 | 2.851 | 0.120 |
| Model-text scale | Local cooling | 0.188 | 12.84 | 8.82 | 2.531 | 0.145 |
| Model-text scale | Isothermal | 0.188 | 9.50 | 6.75 | 2.151 | 0.183 |
| Table scale | Linear | 0.237 | 10.38 | 7.39 | 7.827 | 0.348 |
| Table scale | Local cooling | 0.239 | 4.76 | 3.71 | 6.678 | 0.380 |
| Table scale | Isothermal | 0.240 | 5.31 | 3.44 | 5.679 | 0.414 |
| Table scale, ambient water in hydraulic argument | Local cooling | 0.260 | 3.76 | 2.73 | 6.880 | 0.406 |
| Authors’ published simulation | Coupled heat and water | 0.094 | 7.83 | — | 7.359 | — |

Changing the curve shape at the original scale makes little difference to the wet ends. Raising its magnitude lowers the peak at low frequency and distributes water over a wider area. At the table scale with local cooling, the five predicted wet ends are **1.96, 9.29, 22.74, 28.09 and 32.82 mm**, in order of increasing frequency. The measurements are **0.60, 4.31, 15.81, 26.95 and 38.94 mm**. Increasing evaporation shortens the excessive low-dose wake and also shortens the already deficient high-dose overrun. At 0.2 mm/s the same model gives a 7.02 mm width against 2.59 mm measured. The authors’ calculation gives 6.67 mm there and overestimates all seven measured widths. [Measured ends](../../../research/studies/print-geometry/wet-ends.csv) · [Width extraction and log-axis sensitivity](../../../research/studies/transport/venditti-dynamics.md#the-authors-simulated-water-widths)

The centreline profiles expose another ambiguity in judging a law by its peak. At 100 Hz the measured excess goes from 0.583 kg/kg at the nozzle to 0.377 at 2 mm and 0.069 at 4 mm. The model-text law with linear drying gives 0.770, 0.397 and 0.326. The table law with linear drying gives 0.382, 0.204 and 0.167. It underfills the middle of this trace and still leaves too much water in its tail. At the same nominal setting the measured trace reaches 0.660 kg/kg while the frequency plot reports a maximum of 0.483. The replay scores 65 sampled stations separately by frequency and preserves gaps in the source curves. One 1000 Hz station is also the centre of a width measurement. [Longitudinal measurements and extraction](../../../research/studies/print-geometry/source-footprint.md#where-the-water-remains-after-600-s)

Expanding the contact to accept each delivered dose up to S = 0.99 gives 30.55 mm at 100 Hz and 33.70 mm at 1000 Hz under the model-text scale and linear drying. The fixed disk gives 30.55 and 33.74 mm. Allowing expansion eliminates surface pooling. At the end of the refined 500 Hz run the disk has returned to its 0.113 mm minimum. At 1000 Hz it is still expanded to 0.392 mm. The 500 Hz radius averaged over the mostly coarser history is 0.276 mm. The inferred 0.25 mm from the authors’ simulated passage time and the instantaneous contact radius therefore need separate interpretation. The measured widths, peaks and ends carry the physical comparison. [Source conditions and inverse supply check](deposition-contact.md)

The optical calibration reports water added above ambient. The published hydraulic equations use the ratio of water present to maximum water content. As a sensitivity check, the GAB isotherm at 30% relative humidity gives an estimated ambient share of 0.0548 of absolute capacity. Evaluating the hydraulic curve at 0.0548 + 0.9452 S while retaining the measured excess-water budget moves the model-text, linear-drying 30 Hz end from 22.81 to 11.13 mm. With table-scale hydraulics and cooling, the 30 and 1000 Hz ends move from 1.96 and 32.82 mm to 0.84 and 31.31 mm. The latter case gives a 16.51 mm width at the slowest speed. The ambient convention matters for weak prints and preserves the excessive transverse spread. [Absolute and added moisture conventions](../../../research/studies/transport/venditti-dynamics.md)

## Can a time step create apparent agreement at the nozzle?

Yes. At 1000 Hz the nozzle supplies 26 µg/s to a disk that holds only 3.76 µg when filled through the sheet thickness. With the transport and source steps split, a 0.25 s step adds as much as 3.25 µg in its final half-dose. This is a large fraction of local capacity immediately before the peak is read. A water budget can close exactly with that error. Under the table-scale law and linear drying, the unrefined calculation gives 0.054 kg/kg RMSE across five peaks. Resolving the final 16 s with steps of 1/128 s raises that error to 0.237 kg/kg. At 500 and 1000 Hz the refined moving-print predictions are 0.735 and 0.928 kg/kg. Lengthening the fine window to 40 s changes the 300 and 500 Hz peaks by less than 0.0002 kg/kg. Shortening the step further to 1/512 s over the final 8 s gives 0.727 and 0.911 kg/kg at 500 and 1000 Hz.

An independent calculation imposes the continuous measured flux across the disk in the nozzle frame and solves for a stationary profile. It includes the surface pool, sealed Darcy boundaries, dry advective inflow, and a downstream outlet. It provides a late-time near-nozzle comparison independent of how the transient solver divides up the dose. On a 0.003125 mm grid around the source, with the same linear drying, the calculation gives the following peaks.

| Frequency (Hz) | Measured excess (kg/kg) | Steady model-text scale (kg/kg) | Steady table scale (kg/kg) |
| ---: | ---: | ---: | ---: |
| 30 | 0.276 | 0.460 | 0.224 |
| 100 | 0.483 | 0.788 | 0.387 |
| 300 | 0.880 | 1.100 | 0.605 |
| 500 | 1.126 | 1.192 | 0.728 |
| 1000 | 1.126 | 1.221 | 0.909 |

The model-text scale overshoots all five observed peaks. The table scale underpredicts all five and leaves the sheet unsaturated even at 1000 Hz. The corresponding RMS errors are 0.194 and 0.242 kg/kg. The last grid halving changes any peak by less than 0.0004 kg/kg. At 0.0125 mm spacing under the table scale, shifting the mesh by half a source cell changes any peak by at most 0.00010 kg/kg. Increasing the distances to the inlet, lateral wall and outlet changes each peak by less than 0.000001 kg/kg. This steady calculation describes a continuing print. The transient equations retain the start of the print, whose position matters for the terminal wet end. [Continuous-source solver](steady_print_peak.py) · [Analytical translating-disk and conservation checks](../../tests/test_steady_print_peak.py)

A full 600 s pass on 0.08 × 0.04 mm cells with 1/256 s steps for the last 12 s gives peaks within **0.002 kg/kg** of the independent steady calculation at all five frequencies for the model-text scale and **0.009 kg/kg** for the table scale. At 500 Hz the complete print gives 0.731 kg/kg under the table scale, compared with 0.728 from the continuous calculation and 1.126 measured.

The first few seconds also distinguish the hydraulic laws. At 300 Hz the measured excess moisture at the nozzle rises from 0.414 kg/kg at 1 s to 0.860 kg/kg at 10 s. With 0.04 × 0.02 mm cells and steps of 1/256 s from the start, the model-text scale gives 0.913 and 1.066 kg/kg. The table scale gives 0.462 and 0.558 kg/kg. The stronger law comes close to the first reading but misses most of the subsequent rise. [Measured transients](../../../research/studies/print-geometry/transient-peaks.csv)

## Checking the water budget against the published simulation

Figure 3.14a contains the native moisture map from the authors’ simulation at 0.2 mm/s and 1000 Hz after 150 s. Subtracting its dry background and integrating over the displayed half-sheet gives **3.96 mg**. The figure’s centreline symmetry gives **7.93 mg** for the whole sheet, compared with **3.90 mg** delivered at the measured nozzle rate. The authors’ initial saturated disk could contribute at most **0.074 mg** at the marked radius. Even rounding every pixel down to the next lower 0.2 kg/kg gives 5.64 mg. The authors’ model allows exchange with air, and their integrated source and vapour fluxes for this run are unavailable. The plotted field and the nominal dose leave a discrepancy whose cause cannot be determined from the figure. [Map reconstruction and reproduction script](../../../research/studies/print-geometry/author-field-inventory.md) · [Published field, Fig. 3.14a](https://research.tue.nl/files/188464395/20211123_Murali_hf.pdf#page=63)

Our table-scale run with local cooling at this setting accounts for about **3.55 mg in the sheet and 0.35 mg evaporated**, with less than 0.001 mg on the surface. An independent regression deposits a known dose over the full disk by integrating its circular chords, advances the whole sheet, and compares each side with the symmetry calculation. This gives a way to compare future implementations even when two fields have similar widths. [Full-disk and half-sheet check](../../tests/test_hydraulic_line.py)

## Numerical verification

The conservative update advances total water U. The sheet contributes Φ(min(U, 1)) and the surface contributes 0.00477666 max(U − 1, 0) in mm²/s. Integrating through full internal saturation matters for a fixed-dose source. At the model-text scale Φ(1) = 0.150743 mm²/s, compared with 0.096248 if the 99% tangent is extended to full capacity. The forward solver adds 64 lookup intervals in the final percent, spaced in (1 − S)¹⁄⁴. Each directional step takes the potential difference between adjacent cells, uses its secant as the face conductance, and solves for implicit conservative transfers. The method is first-order in time. Analytical sealed diffusion modes, a two-cell drainage solution crossing the pooling threshold, and an independent nonlinear transverse solver exercise the update. [Transient solver](../../transport/hydraulic_line.py) · [Solver tests](../../tests/test_hydraulic_line.py) · [Independent potential quadrature](../../tests/test_contact_hydraulics.py)

The score table and figure use cells at most 0.12 × 0.06 mm. Time steps are at most 0.25 s, shortened for fast passes and capped at 1/128 s during the final 16 s of each print. The field, nozzle and evaporation budget continue across the step change. For the larger table-scale prints, the half-width is 14 mm with 20 mm of extra sheet at both ends. In the uniform-step control, an 8 mm half-width clips the slowest linear-drying width at 16 mm with 0.290 saturation on the wall. Enlarging the sheet gives 18.43 mm and a maximum outer-wall saturation below 10⁻¹⁶⁰ across the same sweep. The model-text and power comparisons fit on the original domain.

Refining the full model-text sweep to 0.08 × 0.04 mm with half the time step changes the five terminal ends by at most 0.021 mm. The reserved width RMSE changes from 2.851 to 2.853 mm. At the table scale with cooling the same refinement changes the 30 and 1000 Hz ends by less than 0.020 mm and the slowest width by 0.006 mm.

A pool is more sensitive to the time resolution of deposition. For example, before applying terminal refinement, on the original grid at 1000 Hz the model-text linear run leaves 113 µg in the pool with a 0.25 s step and 40 µg with a 0.0625 s step, out of 15,600 µg supplied. Across the nine terminally refined parameter sets in the score table, the largest absolute error in the water budget is below 10⁻⁹ µg. Precise surface inventories require finer source-time resolution.

## Decision and next comparison

Keep the published law as an executable material hypothesis. The matched, model-text and table scales together show how different observables favour different hydraulic magnitudes. None of the tested combinations gives quantitative agreement across peak moisture, width and wet end. The measured width and centre also depend on evaporation, and the study leaves the physical contact area uncertain. A directional permeability ratio would introduce another unknown without an independent fibre-orientation measurement on these prints.

The next comparison I would run is transient heat transport on the same sheet with the mass-audited source and water law held fixed. The published infrared profiles give the location and magnitude of maximum cooling as the line develops, as well as temperatures at the same stations used for moisture. They can test heat storage and in-plane conduction directly before any new fit to water lengths. The width discrepancy remains a separate constraint on any resulting coupled simulation. [Infrared evidence](print-mechanisms.md#does-the-assumed-cooling-match-the-infrared-camera) · [Thesis Figs. 3.5, 3.10 and 3.11](https://research.tue.nl/files/188464395/20211123_Murali_hf.pdf#page=49)

## Reproduction

From the repository root, run these commands in a POSIX-compatible shell with NumPy and SciPy installed. Matplotlib is needed for the plot. Each JSON run includes all per-observation predictions, the water budget, outer-wall saturation and source diagnostics.

```sh
run_print() {
    python3 -m reference.cases.printing.print_planar --source fixed_disk --factor 1 --longitudinal-profiles \
        --dx .12 --dy .06 --time-scale .5 --terminal-step .0078125 --terminal-window 16 --jobs 4 "$@"
}
run_print --hydraulics power > /tmp/hp-power.json
run_print --hydraulics matched > /tmp/hp-matched.json
run_print --hydraulics text > /tmp/hp-text.json
run_print --hydraulics text --drying cooled > /tmp/hp-text-cooled.json
run_print --hydraulics text --drying isothermal > /tmp/hp-text-isothermal.json
run_print --hydraulics table --half-width 14 --x-margin 20 > /tmp/hp-table.json
run_print --hydraulics table --half-width 14 --x-margin 20 --drying cooled > /tmp/hp-table-cooled.json
run_print --hydraulics table --half-width 14 --x-margin 20 --drying isothermal > /tmp/hp-table-isothermal.json
run_print --hydraulics table --half-width 14 --x-margin 20 --drying cooled --ambient-fraction .054808 > /tmp/hp-table-ambient.json
python3 research/studies/print-geometry/plot_hydraulic_prints.py /tmp/hp-power.json /tmp/hp-text.json \
    /tmp/hp-table.json /tmp/hp-table-cooled.json reference/cases/printing/hydraulic-prints.png
run_print --hydraulics text --dx .08 --dy .04 --time-scale .25 > /tmp/hp-text-fine.json
run_print --hydraulics text --source adaptive_disk --speed .05 --frequency 100 --frequency 500 --frequency 1000
run_print --hydraulics table --speed .05 --dx .08 --dy .04 --terminal-step .00390625 --terminal-window 12
run_print --hydraulics text --speed .05 --dx .08 --dy .04 --terminal-step .00390625 --terminal-window 12
run_print --hydraulics table --speed .05 --frequency 500 --frequency 1000 --terminal-step .001953125 --terminal-window 8
run_print --hydraulics text --speed .05 --frequency 300 --time 1 --time 10 --dx .04 --dy .02 --time-scale .0078125
python3 -m reference.cases.printing.steady_print_peak --law text --spacing .003125
python3 -m reference.cases.printing.steady_print_peak --law table --spacing .003125
python3 -m pytest
```
