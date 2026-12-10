# Through-sheet wetting and thickness change

A liquid front crossed Nicasy et al.'s cellulose sheet in about **65 ms**. The thickness was still increasing hundreds of milliseconds later. We used the first six readable thickness observations, all before 0.4 s, to fit the response. A model that gave each layer its full thickness increase on contact with the front missed the next seven readings by **19.32 percentage points RMSE**. Allowing the thickness to relax toward an equilibrium value reduced that error to **4.01–6.01 points**, depending on when local swelling begins. [Experiment and methods](https://doi.org/10.1016/j.carbpol.2023.121615) · [Observations, extraction and time ranges](../../../research/studies/depth/README.md)

The authors used an uncoated eucalyptus kraft sheet containing precipitated calcium carbonate and a drop of water with an NMR contrast agent. Across the sheet depth, the NMR liquid-volume fraction of 0.2 locates the advancing liquid front. The fraction of 0.8 locates the interface between the sheet and the overlying drop. Displacement of the latter gives the percentage change in apparent sheet thickness. The first minute used a single drop. The much later observations followed the addition of five drops and enclosure of the specimen. This benchmark treats liquid contact as maintained during the thickness response. Its measurements concern geometry. They leave sheet-integrated water mass and dye transport unconstrained. [Experimental protocol and Figs. 5–8](https://pure.tue.nl/ws/portalfiles/portal/317660369/1-s2.0-S0144861723010809-main.pdf)

## Penetration

The three earliest front positions, at 11.6–34.8 ms, give a fitted coefficient of **400.93 µm/√s** for square-root advance from contact. The two remaining positions before breakthrough give **9.21 µm RMSE**, against 43.69 µm for a constant speed fitted on those same three points. After the reported 65 ms transit time we cap the front at the implied **102.2 µm**. The five later threshold positions give **11.92 µm RMSE** for that conditional prediction. The source gives a nominal sheet thickness of 120–130 µm and NMR spatial resolution of 14.5–18 µm. The fit estimates a threshold position in this measurement geometry. [Source replay for the advancing front](../../../research/studies/depth/replay.py) · [Measured front locations](../../../research/studies/depth/front.csv)

## Swelling response

Let $T$ denote the reported transit time and $z$ the initial fractional depth measured from the wetted face. The square-root front wets the layer at $t_a=T z^2$. The instantaneous response gives each wetted layer its final strain $A$. With local relaxation, that layer acquires strain $A[1-\exp(-k(t-t_a))]$ after arrival. Summing through the original thickness gives the observable

$$
g(t)=A\int_0^{\min(1,\sqrt{t/T})}\left[1-\exp\big(-k(t-Tz^2)\big)\right]\,dz .
$$

This calculation assumes uniform through-thickness material properties, an undeformed coordinate for arrival, and sustained wetting. The simpler whole-sheet relaxation starts the exponential at first drop contact for the entire sheet, the form of Eq. 3 in the paper. We estimate the equilibrium growth $A$ and, where applicable, the rate $k$ using only the six observations at 0.046–0.372 s. The seven remaining observations span 0.512–0.790 s. Each marker receives equal weight. These readings come from one time series. [Measured swelling](../../../research/studies/depth/swelling.csv) · [Response functions and calibration](swelling.py)

| Response | Equilibrium growth (%) | Rate (s⁻¹) | Early RMSE (pp) | Later RMSE (pp) |
| --- | ---: | ---: | ---: | ---: |
| Instantaneous strain behind the front | 14.36 | — | 6.95 | 19.32 |
| First-order strain from contact | 46.25 | 1.91 | 1.65 | 4.01 |
| First-order strain after local arrival | 32.20 | 3.59 | 1.21 | 6.01 |
| Authors' Eq. 3 with their published inputs | 45.00 | 2.06 | 1.72 | 3.95 |

The last row reproduces the authors' parameterization on the extracted readings. Its inputs already use this experiment. The late symbols in Fig. 6b supply a second, coarser check. The visible marker band from 2,000 to 8,000 s falls within about **43–62%** growth, including the plotted marker radii. The early contact-response fit approaches 46.25% and falls inside this envelope. The local-arrival fit approaches 32.20%, at least 10.8 points below its lower edge. The band provides neither an exact late mean nor a replicate confidence interval. [Late marker envelope](../../../research/studies/depth/late-swelling.csv)

![Through-sheet liquid front and increase in sheet thickness compared with the fitted responses](swelling.png)

The early time series contains little information about the final strain. Leaving out one of the six calibration observations moves the fitted equilibrium growth from **37.1 to 77.7%** for the contact response and from **28.9 to 38.9%** for the local-arrival response. Holding both equilibria at the paper's reported 45% and fitting only their rates on the early subset gives later errors of **4.04 and 3.96 points**, respectively. The difference between the two delayed laws is therefore sensitive to the assumed equilibrium strain. The measurements distinguish penetration from swelling more clearly than they determine where the local swelling clock starts.

The authors describe apparent maximum swelling at about 30 s and report continued liquid uptake over hours while sheet thickness changes little. The reciprocal of the reported 2.06 s⁻¹ rate is about 0.49 s, the time to reach 63% of the fitted growth. These times refer to different observables. The reference equation tracks early thickness response under wetting. Fibre kinetics, release of trapped air, drying shrinkage and transfer to other papers require their own evidence. [Authors' interpretation of phases II and III](https://doi.org/10.1016/j.carbpol.2023.121615)

Run `python3 -m reference.cases.strips.swelling --plot reference/cases/strips/swelling.png` for the figure and machine-readable predictions, residual metrics, shared-amplitude sensitivity, and leave-one-out ranges. Run `python3 -m unittest reference.tests.test_swelling` for independent quadrature, parameter-recovery and held-out-independence checks.
