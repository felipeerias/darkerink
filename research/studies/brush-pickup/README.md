# Colour picked up and carried by a moving brush

A wet crossing can transfer a colour that was initially present only on the sheet. In this controlled calculation a red brush carries **2.36 µg of blue** at least 4 mm beyond the source stripe. Disabling pickup gives zero blue there. The calculation isolates the missing transfer route and exercises the reference contact and sheet routines. Absolute pickup and release rates for these materials remain unmeasured. [Executable experiment](../../../reference/cases/painting/brush_pickup.py)

## Physical evidence and what the test isolates

Wang et al. show how the hair geometry of a Chinese brush holds and releases liquid. A separate brush-fibre experiment measured different delivery from brushes of different stiffness. Watercolour lifting demonstrations distinguish a damp brush drawing up mobile paint from a dry mark that must first be rewetted. Together these establish a finite, bidirectional liquid supply and a dependence on the state of both brush and paper. None of these sources weighs each colour in the brush and downstream of a crossed stripe at successive times. A published stain-lifting grade also includes the paper and any rewetting or abrasion. Using that grade as a pickup coefficient would conflate these processes. [Chinese-brush liquid transfer](https://pubmed.ncbi.nlm.nih.gov/24781976/) · [Fibre stiffness and delivery](https://doi.org/10.1063/5.0025665) · [Damp-brush and dry-mark demonstrations](https://www.mesour.com/en/courses/watercolor/lifting/) · [Watercolour staining test](https://www.naturalpigments.com/artist-materials/watercolor-staining)

The sheet is 48 × 12 mm. A blue stripe at x = 8–16 mm contains 20 µg/mm² water and 2 µg/mm² blue (1,920 and 192 µg total). A 200 µg-capacity brush starts with 60 µg of water and 3 µg of red, then moves at 10 mm/s at 3 mm contact depth. We reuse the production footprint, exponential release and surface lift. Both colourants travel with the water drawn from their donor. The tuft mixes instantaneously. The sheet stays stationary during exchange to make the downstream blue specific to brush transport. These are research controls and assumed doses.

At each contact, the brush releases an exponential fraction of its current inventory over a 14 mm transfer length. Pickup uses spare water capacity, a rate of 1/s, the same contact weights, and a local availability fraction h/(h + 10 µm) for film thickness h. The sheet caps removal at the water present. Both transfers use the pre-exchange brush inventory. The film factor makes uptake vanish continuously on drying paper. Without it, arbitrarily thin films left by the brush can be lifted almost in their entirety at the next numerical step. A production brush would also have to resolve refill, partial tuft mixing, transfer through a drying contact and pigment sticking to the hairs.

| Calculation | Blue beyond x = 20 mm (µg) | Blue remaining in brush (µg) |
| --- | ---: | ---: |
| 0.25 mm cells | 2.359 | 2.541 |
| 0.125 mm cells | 2.354 | 2.548 |
| Twice as many exchange steps per contact at 0.25 mm | 2.356 | 2.547 |
| Zero pickup | 0 | 0 |
| Initially bound blue, with reactivation disabled | 0 | 0 |

The brush never exceeded 45% capacity in the table. Halving or doubling the pickup rate changes downstream blue to 1.42 or 3.45 µg. Halving or doubling the film scale gives 2.44 or 1.99 µg. The uptake coefficient matters much more than the reported numerical discretisation. Water and both colourants balance across brush and sheet to below 10⁻⁹ µg. Cell and interval refinements each change the downstream load by under 0.3%. The bound control retains the same stripe water as the mobile case and isolates pigment mobility. A lifting experiment on a previously dried but reactivated wash would also test its release kinetics. Scene strokes continue to use the documented one-way brush. [Sheet and stroke API](../../../reference/brush/paint-brush.md)

Run from the repository root with NumPy and SciPy:

```sh
python3 -m reference.cases.painting.brush_pickup
python3 -m unittest reference.tests.test_brush_pickup
```
