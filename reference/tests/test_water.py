# SPDX-License-Identifier: MPL-2.0
"""Independent analytical checks on the finite-volume step and boundary conditions."""

from math import exp, expm1, sqrt
import unittest

import numpy as np

from reference.transport.water import Paper, WaterStrip


def compact_pulse(cells, time_s, paper):
    """Exact cell averages of the 1D damped Barenblatt solution on [0, 40]."""
    radius0, peak0 = 5., .75
    age = radius0**2 / (12 * paper.diffusivity_mm2_s * peak0)
    diffusion_time = -expm1(-paper.loss_per_s*time_s) / paper.loss_per_s
    growth = (1 + diffusion_time/age)**(1/3)
    radius = radius0 * growth
    peak = peak0 * exp(-paper.loss_per_s*time_s) / growth
    edges = np.clip(np.linspace(-20, 20, cells+1), -radius, radius)
    return peak * np.diff(edges - edges**3 / (3*radius**2)) / (40/cells)


class WaterTest(unittest.TestCase):
    def test_fixed_inlet_scales_field_flux_and_front(self):
        # If u=b*v for a power-law potential, the unit-inlet problem for v
        # has diffusivity D*b**(m-1). This also checks signed reservoir supply.
        b = .65
        for m in (2, 4, 8):
            for law in (None, lambda s: s**m):
                with self.subTest(m=m, custom=law is not None):
                    a = WaterStrip(Paper(1., 0., .7, .18, m), length_mm=12., width_mm=3.,
                                   cells=48, inlet_saturation=b, potential=law)
                    ref = WaterStrip(Paper(b**(m-1), 0., .7, .18, m), length_mm=12.,
                                     width_mm=3., cells=48, potential=law)
                    for strip in (a, ref):
                        strip.advance_to(2., max_step_s=.1, supplied=True)
                    np.testing.assert_allclose(a.saturation, b*ref.saturation, atol=1e-9)
                    self.assertAlmostEqual(a.supplied_mg, b*ref.supplied_mg, delta=1e-10)
                    self.assertAlmostEqual(a.front_mm(.99*b), ref.front_mm(.99), delta=1e-8)
                    self.assertEqual(a.front_mm(.8), 0.)
                    self.assertLess(abs(a.balance_error_mg), 1e-10)

    def test_closed_pulse_converges_in_space_and_time(self):
        paper = Paper(.8, .02, .6, .15)

        def error(cells, dt):
            strip = WaterStrip(paper, length_mm=40., width_mm=5., cells=cells,
                               initial_saturation=compact_pulse(cells, 0., paper))
            strip.advance_to(8., supplied=False, max_step_s=dt)
            self.assertLess(abs(strip.balance_error_mg), 1e-11)
            self.assertAlmostEqual(strip.stored_mg, strip.initial_mg*exp(-paper.loss_per_s*8),
                                   delta=strip.initial_mg*.002)
            return np.mean(np.abs(strip.saturation - compact_pulse(cells, 8., paper)))

        space = [error(n, .002) for n in (80, 160, 320)]
        time = [error(800, dt) for dt in (.1, .05, .025)]
        for errors in (space, time):
            self.assertLess(errors[1], .85 * errors[0])
            self.assertLess(errors[2], .85 * errors[1])
            self.assertLess(errors[2], .0003)

    def test_saturated_inlet_and_loss_balance_at_equilibrium(self):
        for power in (2, 4, 8):
            with self.subTest(power=power):
                paper = Paper(.25, .03, .6, .15, power)
                # At steady state S=(1-x/L)_+^p and D*(S^m)'' = k*S.
                p = 2 / (power-1)
                q = power*p
                wet_length = sqrt(q*(q-1)*paper.diffusivity_mm2_s / paper.loss_per_s)
                dx = .05
                remaining = np.maximum(1 - np.arange(401)*dx/wet_length, 0.)
                initial = -wet_length * np.diff(remaining**(p+1)) / ((p+1)*dx)
                strip = WaterStrip(paper, length_mm=20., width_mm=5., cells=400,
                                   initial_saturation=initial)
                strip.advance_to(20., supplied=True, max_step_s=.05)
                self.assertLess(np.mean(abs(strip.saturation-initial)), .0006)
                if power == 2:
                    self.assertLess(max(abs(strip.saturation-initial)), .001)
                expected_loss = paper.loss_per_s * strip.initial_mg * 20
                self.assertAlmostEqual(strip.evaporated_mg, expected_loss, delta=1e-4)
                self.assertAlmostEqual(strip.supplied_mg, expected_loss, delta=1e-4)
                self.assertLess(abs(strip.balance_error_mg), 1e-11)

    def test_withdrawal_and_front_observable(self):
        strip = WaterStrip(Paper(1., 0., .65, .15), length_mm=50., width_mm=2., cells=200)
        self.assertEqual(strip.front_mm(.1), 0.)
        strip.advance_to(12., supplied=True, max_step_s=.03)
        supplied = strip.supplied_mg
        front = strip.front_mm(.1)
        strip.advance_to(22., supplied=False, max_step_s=.03)
        self.assertEqual(strip.supplied_mg, supplied)
        self.assertAlmostEqual(strip.stored_mg, supplied)
        self.assertGreater(strip.front_mm(.1), front)
        self.assertLess(strip.front_mm(.2), strip.front_mm(.1))
        self.assertEqual(strip.evaporated_mg, 0.)
        self.assertTrue(np.all((strip.saturation >= 0) & (strip.saturation <= 1)))

    def test_far_boundary_and_input_validation(self):
        paper = Paper(1., 0., .65, .15)
        strip = WaterStrip(paper, length_mm=4., width_mm=2., cells=2, initial_saturation=1.)
        strip.advance_to(1., supplied=True, max_step_s=.1)
        self.assertEqual(strip.front_mm(.99), 4.)
        np.testing.assert_allclose(strip.saturation, 1., atol=1e-14)
        with self.assertRaises(ValueError):
            strip.advance_to(.5, supplied=False, max_step_s=.1)
        with self.assertRaises(ValueError):
            strip.front_mm(float("nan"))
        with self.assertRaises(ValueError):
            WaterStrip(paper, length_mm=4., width_mm=2., cells=2, initial_saturation=[1., 1.5])

    def test_immobile_paper_stays_dry_at_reservoir(self):
        strip = WaterStrip(Paper(0., 0., .5, .15), length_mm=5., width_mm=2., cells=10)
        strip.advance_to(2., max_step_s=.5, supplied=True)
        self.assertEqual(strip.stored_mg, 0.)
        self.assertEqual(strip.front_mm(.1), 0.)

    def test_front_can_advance_through_initially_dry_cells_in_one_step(self):
        # Lagging mobility for an entire step would artificially cap front
        # speed at one cell per step even though that algorithm conserves mass.
        strip = WaterStrip(Paper(1., 0., .5, .15), length_mm=25., width_mm=2., cells=800)
        strip.advance_to(4., max_step_s=.5, supplied=True)
        self.assertTrue(4.0 < strip.front_mm(.1) < 4.5)
        self.assertLess(abs(strip.balance_error_mg), 1e-10)


if __name__ == "__main__":
    unittest.main()
