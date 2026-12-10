# Simultaneous infiltration and drying in one paper column

A solver can predict the right total dry pigment with the pigment in the wrong compartment. This check compares the two-water painting solver against an independent integration of its local equations. A uniform sheet removes lateral transport and all spatial discretisation error. The coefficients are constructed controls. The experiment verifies time integration and accounting across drying events.

## Observable and independent solution

Use a column of unit area. Start with 8 µg/mm² surface water, 4 µg/mm² pore water, capacity 20 µg/mm² and evaporative demand 0.7 µg/mm²/s. Supply the film with 0.8 µg/mm² passive tracer (full passage, zero capture) and 0.5 µg/mm² test colourant (25% passage, capture 0.12/s). Both have zero release. The sheet has sealed sides. Run two infiltration rates, 0.35 and 0.035/s.

While the film has water, its volume per area H and the pore content W obey H′ = −q − E and W′ = q, with q = kH(1 − W/C). For a species with passage p and capture a, surface mobile mass M loses (q/H + a)M per second. The pore-mobile pool P gains p(q/H)M and loses aP. Only this latter capture adds to the pore-origin deposit during the wet interval. The rejected share of interfacial transport binds at the entrance. In the independent calculation q/H is evaluated as k(1 − W/C), which stays finite as H vanishes. A high-accuracy adaptive ODE solve locates H = 0 and transfers the remaining surface suspension to the surface deposit. Subsequently √W decreases linearly at E/(2√C), and pore suspension decays exponentially until the pores dry. The remaining pore suspension binds there at extinction. Dry totals follow independently from the initial loads. The implementation checks the pure-evaporation analytical limit as well. [Continuous solution and replay](column_drying.py) · [Limits and regression tests](../../tests/test_column_drying.py) · [Reference equations](../../transport/paint-transport.md)

## Findings

The faster-wetting column loses its film at 5.5403 s and its last pore water at 41.9547 s. Of the tracer and filtered colourant, 0.57342 and 0.07106 µg/mm² respectively end up bound from the pores. For slower wetting those times are 9.9580 and 38.6133 s and the corresponding masses are 0.18725 and 0.01763. The two experiments finish with identical total loads and different depth distributions.

| Infiltration (/s) | Step (s) | Largest water field error (µg/mm²) | Absolute error in final pore-origin tracer (µg/mm²) |
|---:|---:|---:|---:|
| 0.35 | 2 | 0.41574 | 0.014648 |
| 0.35 | 1 | 0.20201 | 0.017501 |
| 0.35 | 0.03125 | 0.00613 | 0.000526 |
| 0.035 | 2 | 0.13309 | 0.000176 |
| 0.035 | 1 | 0.06639 | 0.000234 |
| 0.035 | 0.03125 | 0.00207 | 0.000158 |

The maximum water error spans both compartments at 0, 2, 4, 6, 8, 14, 30 and 60 s. At these steps the 6 mm² sheet balances all supplies within 10⁻¹¹ µg. The separate infiltration and evaporation updates can cross film extinction within a step. Halving a coarse step can improve the water profile while increasing the error in final pigment depth. A parity bench should score mobile and pore-origin masses through drying as well as whole-sheet totals. These numbers quantify discretisation for these two columns and clocks. The time series of a named art paper would be a different validation target.

```sh
OPENBLAS_NUM_THREADS=1 python3 -m reference.cases.painting.column_drying
python3 -m unittest reference.tests.test_column_drying
```
