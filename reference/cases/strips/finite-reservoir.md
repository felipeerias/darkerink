# When does a finite reservoir stop the wet front?

Rath and Toley report that a 60 µL well drained into a nitrocellulose strip in 390 s. A front measured in their photographs approaches 64 mm and appears stationary for the last 90 s of the record. The reported well-depletion time constrains how much liquid entered the strip. Eighteen experimental front markers track the visible boundary while the well supplies liquid and after it empties. [Experiment and extraction](../../../research/studies/finite-reservoir/observations.md)

## How the source empties

`FiniteReservoir(water, volume_ul)` supplies the existing water solver through a saturated inlet. Each accepted inward transfer reduces the available liquid by that same volume, using 1 mg water per µL. When a proposed step would empty the well, the solver locates the exhaustion time inside that step by finding the root of cumulative inlet transfer minus available volume. It advances to that instant, seals the inlet, then allows water to redistribute through the paper. The well model assumes full contact until depletion. The fixture omits evaporation in the humidity chamber. Reservoir capacity is separate from the paper's accessible pore volume. [Boundary implementation](reservoir.py) · [Analytical uptake and event tests](../../tests/test_reservoir.py)

The hydraulic prediction transfers the NC FF120 power $m=8$ and diffusivity $D=3.941$ mm²/s from two measured saturation profiles in a separate experiment. This run uses a dry 120 mm domain with a sealed far end. That length places the boundary beyond all predicted fronts. The front observation is the furthest crossing of 50% saturation, with 10% and 80% cutoffs as sensitivities. The source gives no independent calibration of camera contrast to saturation. Every front position stays out of all calibrations. [NC water calibration](paired-dye.md) · [Earlier FF120 porosity measurement, SI Table S1](https://doi.org/10.1021/acs.langmuir.8b01345)

## Can the paper hold the dose?

The pore area available per unit length is width × active thickness × accessible pore fraction. Using 8 mm from a separate strip experiment, the reported 100 µm inlet thickness, and the earlier measured FF120 porosity 0.75 gives **0.600 mm²**. The transferred hydraulic model then draws only **32.25 µL** by 390 s. Even at 533 s it has drawn only **37.70 µL**. The missing geometric and storage measurements matter for a prediction in physical units. [Finite-well protocol](https://doi.org/10.26434/chemrxiv.12696545.v1)

For a conditional comparison, use the one reported depletion time to infer storage and keep the Fig. 3 water-transport parameters fixed. Divide 60 µL by the integrated saturation length at 390 s. This gives a pore area of **1.116 mm²**, or 14.88 mm width at 100 µm and porosity 0.75. That width is an equivalent model parameter. The Fig. 2 strip width has no reported independent measurement. Changes to active thickness, uptake profile, dead volume, evaporation and accessible storage can alter the inferred value. Conditioning on exhaustion uses one datum from this experiment, so the 390 s event itself carries no independent validation in that case.

The published photographs give a geometric cross-check. Matching the faint leading edge between the 135 and 530 s frames to the published front displacement gives **8.1–11.3 mm** across the strip, depending on which edges of the dark boundary stripes are used and assuming isotropic image scaling. The two intervening fronts agree with the published positions within 1.5 mm under those choices. An 8 mm width is plausible. Obtaining roughly 15 mm from the images under equal scaling requires following a darker contour that misses the intermediate positions by up to 12 mm. At the assumed thickness and porosity, even an 11.3 mm strip would supply only about 45.6 µL by 390 s with the transferred water law. The apparent width relies on the same plotted trajectory, and the camera's transverse scale is unknown. We leave it out of the model calibration. [Image measurements and sensitivity](../../../research/studies/finite-reservoir/observations.md#how-wide-does-the-strip-look-in-the-photographs)

| 50% saturation crossing | Before 390 s, 13 front readings | After 390 s, 5 front readings | Final front (533 s) |
| --- | ---: | ---: | ---: |
| Depletion-conditioned 60 µL source | 1.85 mm RMSE | 2.73 mm RMSE | 68.47 mm |
| Maintained source, same hydraulic law and conditioned geometry | 1.85 mm RMSE | 4.10 mm RMSE | 70.96 mm |
| Experiment | | | 63.93 mm |

The conditioned source delivers exactly the available 60 µL and predicts a further **7.77 mm** advance after 390 s. Interpolating the two experimental markers around 390 s gives about **2.7 mm** further visible advance. Between 443 and 533 s the model still advances **4.03 mm**, while all four published markers fall at the same pixel height. With the smaller assumed 8 mm width the well supplies the inlet through the entire observation interval, so its measured-front prediction coincides with the maintained-source case.

![Comparison of measured front positions with continued and finite supply, and water uptake under the two capacity assumptions](finite-reservoir.png)

The optical comparison depends strongly on the chosen saturation level. At the 10%, 50% and 80% cutoffs, the corresponding post-depletion front errors are **3.46, 2.73 and 19.93 mm RMSE**. The 80% contour retreats into the strip as the high-saturation core spreads. This uncertainty leaves several physical explanations open, including late-time mobility, camera response and loss of accessible volume. The constrained numerical claim is that terminating the integrated supply while retaining the water field improves the low- and mid-saturation front predictions for this run. The current calculation still misses the late plateau.

## Reproduce

```sh
python3 -m reference.cases.strips.reservoir --plot reference/cases/strips/finite-reservoir.png
python3 -m reference.cases.strips.reservoir --cells 960 --step-s .25
python3 -m unittest reference.tests.test_reservoir
```

The default computation uses 480 cells and a maximum 0.5 s step. Doubling spatial and temporal resolution moves the conditioned final 50% front by 0.005 mm and the inferred pore area by 0.000013 mm². In the default conditioned run the maximum water-budget residual is below $10^{-10}$ µL. The standalone numerical check uses the known cumulative uptake of a linearly diffusing liquid on a semi-infinite domain to verify the predicted exhaustion time.
