# Does dissolved dye travel with the water?

Rath and Toley fed red food dye into initially dry nitrocellulose and glass fibre. Each strip gave two observations over the same 10 mm cuts. The weight of the extracted liquid measures how much water reached a cut. Its absorbance measures the concentration of dye in that water. A lightly wetted section can yield a small volume of nearly stock-strength dye. Across the six sacrifice times, the source gives 59 recoverable saturation means, 46 wet-branch dye means and 14 near-zero dye symbols at the dry end. Each plotted mean represents three replicates. [Figure 3 and experimental methods](https://doi.org/10.26434/chemrxiv.12696545.v1) · [Data, extraction and uncertainty](../../../research/studies/paired-dye/observations.md)

## A coupled prediction

Each accepted water step gives the volume transferred through every cell face. The dissolved dye uses those same signed transfers with the donor cell's concentration. For testing reversible retention, let $S$ be the liquid fraction of saturated pore volume, $C$ the concentration in the liquid relative to the source and $K$ the equilibrium capacity of the solid relative to that same pore volume. Mobile and retained dye inventories per unit pore volume are $SC$ and $KC$. With rightward water flux $q$ per unit pore area and effective diffusion coefficient $D_c$, the model is

$$\partial_t[(S+K)C] + \partial_x(qC - S D_c\,\partial_x C)=0.$$

The flux calculation uses implicit upwind advection and a harmonic mean of the two saturations for diffusion. Evaporation removes water and leaves the dye inventory behind. The reservoir can supply or accept dye. The strip can also be detached, sealing its inlet. Analytical and conservation tests cover reverse flow, prewetted diffusion, dry residue and rewetting. These tests check mass accounting and numerical transport independently of the strip data. [Tracer implementation](../../transport/solute.py) · [Numerical tests](../../tests/test_solute.py)

Both materials use the 100 mm domain shown in Fig. 3, a maintained saturated inlet carrying stock dye, a sealed far end and zero evaporation during uptake. The experiment specifies 8 mm width for nitrocellulose. The model uses that width for both, and uses unit pore fraction and thickness to normalize inventory. Width, uniform thickness and pore fraction cancel from all three section observables. The tabulated rate is for $\partial_t S=D\partial_{xx}(S^m)$. For each material the first two sacrifice times determine one $D$ for each of the three candidate powers, weighted equally by time. The same early errors select the power. All dye readings and the last water profile stay out of calibration. [Benchmark](paired_dye.py)

| Material | Water calibration times | Early water RMSE for powers 2 / 4 / 8 | Selected power | Water D (mm²/s) |
| --- | --- | --- | ---: | ---: |
| NC FF120 | 300 and 600 s | 0.145 / 0.068 / 0.063 | 8 | 3.941 |
| GF/DVA | 60 and 90 s | 0.172 / 0.149 / 0.164 | 4 | 22.13 |

The passive candidate uses $K=0$ and $D_c=0$. The retention sensitivity uses $K=0.25$ and $D_c=0$. This illustrative choice puts one fifth of the total local dye inventory on the solid at full saturation and a larger fraction there when the section is only partly wet. A third run on nitrocellulose uses the published red-dye diffusivity, $D_c=0.0001667$ mm²/s, from an experiment on a saturated strip. The authors report no corresponding measurement for glass fibre. [Supporting Information, S1](https://doi.org/10.26434/chemrxiv.12696545.v1)

To advance the coupled system directly, attach the solute to an initialized water strip and advance time through the solute object. This example reads the final 10 mm cut on nitrocellulose using the normalized capacity convention above.

```python
from reference.transport.solute import SoluteStrip
from reference.transport.water import Paper, WaterStrip

paper = Paper(diffusivity_mm2_s=3.941, loss_per_s=0., pore_fraction=1.,
             thickness_mm=1., mobility_power=8)
water = WaterStrip(paper, length_mm=100., width_mm=8., cells=200)
red = SoluteStrip(water)
for time_s in (300, 600, 900):
    red.advance_to(time_s, max_step_s=time_s / 128, supplied=True, inlet_concentration=1.)
concentration_in_last_cut = red.section_concentrations([90.], [100.])[0]
```

## Results at the reserved times

| Material and time | Water saturation RMSE | Wet dye assays | Passive concentration RMSE | Concentration RMSE with K = 0.25 | Passive mobile-inventory proxy RMSE |
| --- | ---: | ---: | ---: | ---: | ---: |
| NC FF120, 900 s | 0.097 | 10 | 0.041 | 0.529 | 0.109 |
| GF/DVA, 120 s | 0.133 | 9 | 0.030 | 0.503 | 0.138 |

Water errors are fractions of saturated pore volume. Concentration errors are fractions of stock concentration. For a section, the predicted concentration of recovered liquid is $\int SC\,dx / \int S\,dx$, assuming representative extraction. Intrinsic concentration is undefined when no liquid is recovered. We keep the source's dry-end symbols as a separate coverage observation. For an additional inventory comparison we multiply the two experimental means on each readable wet cut and compare with $\int SC\,dx / \Delta x$. This product approximates mobile dye per unit saturated capacity and stock concentration. Recovering a mean of replicate inventories would require the unreported replicate pairs. The original readings, including a negative effective saturation near the glass-fibre front, are preserved. [Digitized section observations](../../../research/studies/paired-dye/fig3.csv)

![Measured section water content and recovered dye concentration at the two reserved times, with passive and retarded dye predictions](paired-dye.png)

At both reserved times the model places water in every section with a wet dye assay. Changing the simulated wet-section threshold from 0.5% to 2% gives the same counts. At 60 s the glass-fibre model places appreciable water in two sections whose dye symbols fall on the dry branch. At 900 s on nitrocellulose, the last 10 mm section contains 0.433 of its saturated water capacity in the experiment and only 0.161 in the simulation. The corresponding concentration is 1.051 in the experiment and 1.000 for passive dye. Correctly predicting the concentration there still leaves a substantial error in the amount of dye delivered.

For a dry strip fed one dye solution without loss or binding, dye mass is proportional to the arriving water. This predicts stock-strength liquid throughout the wetted region. Including the measured diffusivity changes the passive predictions only at floating-point roundoff on assayable sections. Figure 3 tests transport through a moving wet edge and distinguishes the large imposed retention from passive travel. It has little leverage on weak retention, binding kinetics or the value of diffusivity. Its food dye and both of its substrates differ from soot on calligraphy paper.

Two experiments test properties that a uniform dye feed into a dry strip leaves open. A switch from water to dye on a prewetted strip measures travel speed and the width of the concentration gradient. A print-speed sweep on treated paper provides a case where the dye visibly lags the solvent. Its current replay predicts maximum photographic widths with an empirical relation. The finite-dose simulation now tracks the water that initially exceeds the paper capacity under the printed line. [Prewetted nitrocellulose](saturated-dye.md) · [Fluorescein on printing paper](../../../research/studies/transport/venditti-speed.md) · [Finite-dose simulation](../printing/printed-line.md)

## Reproduce

Run these commands from the repository root with Python, NumPy and SciPy. The plot also uses Matplotlib.

```sh
python3 -m reference.cases.strips.paired_dye --check-resolution --plot reference/cases/strips/paired-dye.png
python3 -m reference.cases.strips.paired_dye --cells 400 --steps 256
python3 -m unittest reference.tests.test_solute reference.tests.test_paired_dye
```

The JSON includes scores for each time, every predicted and observed section, the three wetness thresholds and water and dye balances normalized by whole-strip pore capacity. A dry simulated section has a null intrinsic concentration. By default the strip has 200 cells and each maximum step is the current sacrifice time divided by 128. Doubling both resolutions and recalibrating selects the same powers and changes either reserved water RMSE by less than 0.0004. The retarded concentration errors change from 0.529 to 0.539 and from 0.503 to 0.514 as numerical mixing decreases. The default normalized water and dye balance residuals at the six sacrifice times stay below $2\times10^{-14}$ and $6\times10^{-16}$ respectively.

With the calibration fixed, doubling the cells changes individual saturation averages by up to 0.0016 and the $K=0.25$ concentration in wet sections by up to 0.067. Doubling the time subdivisions alone changes them by up to 0.0017 and 0.018 respectively. Numerical spreading therefore matters more for the retarded dye edge than for the section water content.
