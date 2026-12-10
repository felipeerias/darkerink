# Can the deposition footprint explain the wet length?

Murali et al. measured two features of each 30 mm print on the same paper. At 500 and 1000 Hz, the highest moisture in the sheet was **1.126 kg/kg at both rates**, yet the wet end moved from **26.95 to 38.94 mm**. At 100 Hz the peak was 0.483 kg/kg and the wet end lay only 4.31 mm behind the nozzle. We can use the peak to constrain deposition, then check whether the same model predicts where water remains detectable. [Paper](https://doi.org/10.1016/j.ijheatmasstransfer.2021.121466) · [Peak data, source equations and extraction](../../../research/studies/print-geometry/source-footprint.md) · [Wet-length data and detector](../../../research/studies/print-geometry/README.md)

## Three controlled source changes

The comparisons use the same isotropic planar sheet, power-eight transport potential, surface mobility, 94 µg/mm² holding capacity and linear drying law. They retain the measured water delivery rate of 26 µg/s at 1000 Hz and the previous assumption that mass per drop is constant. The source supplies water continuously during each pass on initially ambient paper. The simulations keep the previously calibrated water coefficients fixed. [Planar model and earlier width calibration](planar-line.md)

1. **Change the shape.** Replace the 0.2 mm square with a disk of equal area, radius 0.113 mm. The disk deposits an equal amount per unit area and permits pooling.
2. **Let the contact expand.** Start with the same disk. Distribute the subdose uniformly until a cell reaches its in-sheet target. If the disk has insufficient remaining capacity, find the smallest larger radius with room for the subdose. At the main target of 0.99 of excess capacity, newly delivered water can move laterally over the contact. The extent of that motion is a model assumption. The solver integrates circle–cell overlaps analytically and samples motion at subinterval midpoints. It records instantaneous and dose-weighted radius, surface inventory, and any water forced to pool by a domain boundary. [Source implementation](../../transport/planar_source.py) · [Geometric and mass tests](../../tests/test_planar_source.py)
3. **Constrain the radius from the moisture peak.** Set one fixed disk radius from the measured maximum at 100 Hz, 0.05 mm/s and 600 s. The calculation varies radius until the simulated maximum on the sheet matches 0.4831 kg/kg. Use that radius as the minimum in the expanding source across every speed and frequency. All wet ends, widths, and the peaks at the other four frequencies are outside this fit. The inferred radius is an effective parameter conditional on our water law. [Calibration and per-condition replay](print_planar.py)

The authors prescribe a normalized circular flux when the contact is unsaturated. In their saturated regime they keep a disk near a prescribed moisture and adjust its radius to reconcile outflow, evaporation and dose. Our expanding source answers a different, finite-dose question about where the current time step’s water can enter the sheet. The inverse comparison below holds a contact wet and measures its required supply. The two calculations use different initial inventories. [Source equations 3.23–3.27](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=58)

## What changes when the contact expands?

At 1000 Hz, changing the square to a disk of equal area changes the 600 s wet end by less than 0.001 mm. Allowing the disk to expand moves the end from 31.74 to **31.27 mm**, further from the measured 38.94 mm. Nevertheless, this change substantially alters the location of water. The fixed disk retains 2,025 µg on the surface out of 15,600 µg supplied. The expanding disk admits the entire surviving inventory into the sheet. Its dose-weighted radius grows from the minimum at 30 Hz to 0.98 mm at 500 Hz and 2.09 mm at 1000 Hz. These are model predictions. The experiment did not separately weigh the surface film.

For the three reserved through-thickness speeds, expanding the disk improves centre-moisture RMSE from 0.354 to 0.309 kg/kg and increases transverse width RMSE from 0.431 to 0.596 mm. The twelve reserved longitudinal ends have 12.76 mm RMSE under both sources. The 300 Hz time series supplies a check on the first dose. At 1 s the authors measured a centreline maximum of 0.420 kg/kg and 0.414 kg/kg exactly at the nozzle. At 600 s the same panel gives 0.942 and 0.915 kg/kg. The separate frequency sweep gives 0.880 kg/kg at this nominal setting. The time series and the frequency sweep have separate scores.

One saturation convention also matters for comparing the heights of the peaks. The primary run targets 99% of the reference’s *added* water capacity. Alternatively, interpreting the authors’ $0.99\theta_{w,\max}$ in absolute moisture and subtracting their GAB estimate for ambient moisture gives $(0.99\times1.21-0.07079)77/94=0.92327$ on our excess scale. This version gives 1.127 kg/kg on saturated patches, close to the plotted plateau, and gives 1.127 kg/kg already at 100 Hz where only 0.483 is measured. Its wet ends at 100 and 1000 Hz are 30.31 and 31.17 mm respectively. The convention affects the peak plateau and leaves the missing dose dependence evident. [Sorption isotherm and moisture conventions](print-mechanisms.md)

## A near-field fit leaves the wet end far from the measurement

Matching **only the 100 Hz peak** sets a minimum radius of 0.886 mm. The adaptive replay gives 0.4831 kg/kg at that setting with no expansion, as in the fixed-disk calibration. Yet its downstream wet end is **30.47 mm, against 4.31 mm measured**. Enlarging the source corrects the peak while water persists almost the entire length of the print.

| Frequency | Measured peak (kg/kg) | Peak with fitted minimum (kg/kg) | Measured wet end (mm) | Fixed 0.113 mm disk (mm) | Expanding from 0.113 mm (mm) | Expanding from fitted minimum (mm) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 30 Hz | 0.276 | 0.145 | 0.60 | 30.13 | 30.13 | 29.52 |
| 100 Hz | 0.483 | 0.483 | 4.31 | 30.36 | 30.33 | 30.47 |
| 300 Hz | 0.880 | 1.184 | 15.81 | 30.76 | 30.63 | 30.78 |
| 500 Hz | 1.126 | 1.209 | 26.95 | 31.09 | 30.85 | 31.01 |
| 1000 Hz | 1.126 | 1.209 | 38.94 | 31.74 | 31.27 | 31.35 |

On the four frequencies excluded from the radius fit, peak RMSE falls from 0.393 to 0.176 kg/kg compared with the narrow expanding source. The 12 reserved ends change from 12.76 to 12.68 mm RMSE. Two early prints with the broad source stay below the detector threshold and contribute zero predicted wet length. Across the three reserved speeds, the transverse width RMSE increases to 0.748 mm while centre RMSE falls to 0.184 kg/kg. The radius that matches the 100 Hz peak also dilutes the early 300 Hz input. At 1 s it predicts 0.041 kg/kg peak, versus 0.420 observed. The narrow expanding source reaches 1.209 kg/kg by that time. This comparison gives separate checks on the buildup at the nozzle and on the later redistribution or loss of water.

![Measured and predicted peak water and wet length as droplet frequency increases. The filled marker is the only peak used to fit a source radius.](deposition-contact.png)

## What supply can a contact of known radius take?

The authors give a characteristic contact passage time of roughly 10 s at 500 Hz and 0.05 mm/s. From $2R/v$ this implies a model radius of about 0.25 mm. The paper leaves the experimental contact radius at that setting open. Holding a disk of that radius nearly saturated on our moving sheet provides a separate test of the relationship between radius and transport. The inverse replay starts with a prewetted disk and accounts for that initial water separately. It restores internal water to the target as the paper moves, books the added mass and measures the mean replenishment rate over successive 32 s windows. [Inverse calculation and analytical verifications](contact_supply.py) · [Tests](../../tests/test_contact_supply.py)

At 0.025 mm grid spacing and 0.03125 s steps, maintaining 99% excess saturation takes **4.62, 7.68 and 13.25 µg/s** at radii 0.25, 0.50 and 1.00 mm respectively. The nozzle delivers **13 µg/s**. At the 0.25 mm radius even a perfectly maintained contact takes substantially less water than is delivered. A sheet with no lateral flow or evaporation would require exactly $2Rv(0.99)C=2.33$ µg/s to wet fresh paper passing beneath the disk. At the 0.25 mm radius the finer measurement with 0.0125 mm cells and 0.015625 s steps gives **4.745 µg/s**, 36.5% of nominal. At the same time step, halving the grid spacing changes this rate by 0.007 µg/s. The final two 32 s window means agree within 0.00001 µg/s. Lateral flow and drying account for additional input in the moving calculation. This test constrains the pair of assumptions about contact radius and water transport. It supplies no experimental measurement of how much water pooled or of the actual water flux at the disk rim.

## Is the result sensitive to the paper’s hydraulic law?

A second inverse calculation holds the 0.25 mm disk at 0.99 saturation, keeps the same travel and drying, and changes only the in-sheet transport potential. It uses Murali’s van Genuchten pressure relation and Mualem relative permeability with $n=4$, $m=0.75$ and pore-connectivity exponent 0.3. Integrating relative permeability over suction gives a finite potential even though the pressure derivative diverges at full saturation. We sample the potential up to the contact’s target. For the transient solver, the largest slope of the discrete table bounds mobility. The final secant extends past the target. Restoring only to 0.99 and using a conservative monotone transport step keeps water at or below that endpoint. [Hydraulic inverse and replay](contact_hydraulics.py) · [Independent pressure-integral checks](../../tests/test_contact_hydraulics.py)

One case rescales the hydraulic curve so that its potential difference between dry paper and the wet contact is the same as in the prior model, 0.004408 mm²/s. The second uses the §3.4.1 fit parameters $K_s=10^{-13}$ m², $|p_g|=2000$ Pa and $\mu=0.001$ Pa·s. Taking their model thickness of 0.1 mm gives a dimensional prefactor $\rho_w t_p K_s |p_g|/(\mu C)=0.21277$ mm²/s, where $C=0.094$ kg/m², and a dry-to-contact potential difference of 0.07968 mm²/s. We use suction magnitude to define a potential increasing with moisture. These are coefficients fitted in the original study. Its nomenclature table instead gives $1.2\times10^{-12}$ m² and 0.00089 Pa·s, which together give a 13.48-fold larger prefactor. We keep that discrepancy explicit. The main check takes excess saturation as the argument of the hydraulic curve. A sensitivity adds an ambient share before evaluating it. [Thesis §3.4.1](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=56) · [Thesis nomenclature](https://pure.tue.nl/ws/portalfiles/portal/188464395/20211123_Murali_hf.pdf#page=68)

The stationary calculation solves the balance in nozzle coordinates. Fresh paper enters dry and advects water through the downstream boundary. The disk’s required input must equal the water leaving the domain plus evaporation. This formulation avoids inferring uptake from a transient integration that advances too coarsely for the higher mobility. For example at 0.025 mm spacing the published-scale transient gives 16.94 then 19.01 µg/s at successively halved steps of 0.015625 and 0.0078125 s. The late-window rate is still changing. The stationary calculation and its spatial refinement provide the rate comparison below.

| In-sheet law at a prescribed 0.25 mm radius | Dry-to-contact potential (mm²/s) | Required steady supply (µg/s) |
| --- | ---: | ---: |
| Existing power-eight model | 0.004408 | 4.94 |
| Published curve, scaled to the same potential difference | 0.004408 | 4.97 |
| Published curve and §3.4.1 dimensional scale | 0.07968 | 22.63 |

Changing the shape alone changes the required supply by 0.023 µg/s on the same 0.025 mm grid. Changing the hydraulic scale carries the answer past the nominal 13 µg/s. At the published text scale the required supply balances 21.65 µg/s passing the downstream plane and 0.98 µg/s evaporating in the finite domain. The mass residual is below $3\times10^{-13}$ µg/s. The steady power-eight result of 4.94 and the independent, time-marched power result of 4.745 use different discretizations of contact and motion. Their difference is small compared with the 8 µg/s discrepancy with the nominal input.

For the published-scale run, shifting the 0.025 mm mesh by half a cell changes 22.63 to 22.57 µg/s. Reducing the lateral margin and downstream length from 5 and 11 mm to 3.25 and 9 mm changes 22.63 to 22.59. At 0.05 mm spacing, increasing that smaller domain to 6 and 18 mm gives 22.39 µg/s with negligible outer-side moisture. The finer 5 mm margin has some downstream wetting at the side wall, up to 0.053 saturation. Including a 0.0548 ambient share of total capacity in the hydraulic argument, following the sorption estimate, changes the larger 0.05 mm run from 22.39 to 22.49 µg/s. The numerical uncertainty and the two saturation conventions tested leave the prescribed-contact overestimate under the §3.4.1 scale intact.

The stationary calculation constrains transport from one contact. It leaves the physical contact radius and the hydraulic prefactor jointly uncertain. A subsequent test runs both published scales on complete finite-dose prints and compares wet ends, widths and near-nozzle moisture together. [Complete moving-print results](hydraulic-prints.md)

## Numerical checks and reproduction

The main forward comparisons use 0.10 × 0.05 mm cells and at most 0.25 s steps, shortened for faster printing. With the 100 Hz fitted radius frozen, refining to 0.075 × 0.04 mm and halving the time step changes its wet end from 30.4746 to 30.4747 mm. For the expanding 500 Hz disk, refining to 0.05 × 0.025 mm with half the time step changes the end from 30.848 to 30.835 mm and the dose-weighted mean radius from 0.980 to 0.960 mm. Holding the grid fixed and halving only time steps gives 30.844 and 0.957 mm. At 30 Hz the coarse, main and fine predicted peaks are 0.894, 0.981 and 0.976 kg/kg versus 0.276 measured. Across the main three disk runs, every supplied dose fits the computational domain. Boundary-forced pooling is zero and the largest mass residual is below $2.1\times10^{-9}$ µg. The earlier square-source rows and scores reproduce exactly with the additional peak observations present.

```sh
python3 -m reference.cases.printing.print_planar --source fixed_disk --factor 1 --dx .1 --dy .05 --time-scale .5 --jobs 4 > /tmp/fixed-disk.json
python3 -m reference.cases.printing.print_planar --source adaptive_disk --factor 1 --dx .1 --dy .05 --time-scale .5 --jobs 4 > /tmp/adaptive-disk.json
python3 -m reference.cases.printing.print_planar --source adaptive_disk --match-100hz-peak --factor 1 --dx .1 --dy .05 --time-scale .5 --jobs 4 > /tmp/peak-matched-disk.json
python3 research/studies/print-geometry/plot_contact.py /tmp/fixed-disk.json /tmp/adaptive-disk.json /tmp/peak-matched-disk.json reference/cases/printing/deposition-contact.png
python3 -m reference.cases.printing.print_planar --source adaptive_disk --source-target .9232723866 --factor 1 --speed .05 --dx .1 --dy .05 --time-scale .5 --jobs 4
python3 -m reference.cases.printing.print_planar --source adaptive_disk --factor 1 --speed .05 --frequency 500 --dx .05 --dy .025 --time-scale .25
python3 -m reference.cases.printing.contact_supply --radius .25 --radius .5 --radius 1 --spacing .025 --step .03125
python3 -m reference.cases.printing.contact_supply --radius .25 --spacing .0125 --step .015625
python3 -m reference.cases.printing.contact_hydraulics --steady --law power --spacing .025 --margin 2 --length 8
python3 -m reference.cases.printing.contact_hydraulics --steady --law matched --spacing .025 --margin 2 --length 8
python3 -m reference.cases.printing.contact_hydraulics --steady --law text --spacing .025 --margin 5 --length 11
```
