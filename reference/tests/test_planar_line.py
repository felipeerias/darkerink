# SPDX-License-Identifier: MPL-2.0
"""Source, transport, geometry and mass checks for a moving line on a sheet."""

import unittest

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.special import erf

from reference.transport.finite_line import FiniteLine
from reference.paper.evaporation import PaperEvaporation
from reference.transport.planar_line import PlanarLine
from reference.cases.printing.print_planar import advance_print


class PlanarLineTest(unittest.TestCase):
    def test_terminal_refinement_preserves_the_earlier_water_field(self):
        args = dict(capacity_ug_mm2=94., diffusivity_mm2_s=.01, loss_per_s=.03,
                    x_bounds_mm=(-.5, 1.5), half_width_mm=.5, dx_mm=.08, dy_mm=.04)
        expected, actual = (PlanarLine(13., .2, **args) for _ in range(2))
        for t, step in ((.5, .4), (1.25, .4), (1.55, .02), (2., .02)):
            expected.advance_to(t, max_step_s=step)
        for t in (.5, 1.55, 2.):
            advance_print(actual, t, end=2., step=.4, terminal_step_s=.02, terminal_window_s=.75)
        np.testing.assert_array_equal(actual._water, expected._water)
        self.assertEqual(actual.evaporated_water_ug, expected.evaporated_water_ug)

    def test_swept_source_and_nozzle_frame(self):
        # An x marginal with constant height over most of the translated
        # interval and ramps of exactly one footprint side at each end.
        args = dict(capacity_ug_mm2=100., diffusivity_mm2_s=0., loss_per_s=0.,
                    x_bounds_mm=(-.5, 1.5), half_width_mm=.5, dx_mm=.02, dy_mm=.05)
        peak = .8 / (.2 * .2 * 100.)
        for step in (2., .071):
            line = PlanarLine(.8, .2, **args)
            self.assertEqual(line.wet_interval_mm(.1), (None, None))
            line.advance_to(2., max_step_s=step)
            np.testing.assert_allclose(line.wet_interval_mm(peak/2.), (0., .4), atol=1e-13)
            self.assertAlmostEqual(line.centre_saturation(.2), peak, places=14)
            self.assertAlmostEqual(line.pore_width_mm(.2), .2, places=14)
            self.assertAlmostEqual(line.total_water_ug, 1.6, places=14)
            self.assertEqual(line.surface_water_ug, 0.)
            self.assertEqual(line.edge_saturation, 0.)
        # No part of the requested interval is applied if it would take the
        # source off the sheet. This also protects the source inventory.
        with self.assertRaises(ValueError):
            line.advance_to(8., max_step_s=.5)
        self.assertEqual(line.time_s, 2.)

    def test_stationary_source_wets_then_ponds_and_evaporates(self):
        q, c, width, k, t = 4., 100., .2, .4, 4.
        source = q / (width**2*c)
        full_at = -np.log1p(-k/source) / k
        expected_pool = (source-k)*(t-full_at)*width**2*c
        errors = []
        for dt in (.2, .05):
            line = PlanarLine(q, 0., capacity_ug_mm2=c, diffusivity_mm2_s=0., loss_per_s=k,
                              footprint_mm=width, x_bounds_mm=(-.5,.5), half_width_mm=.5, dx_mm=.05, dy_mm=.05)
            line.advance_to(t, max_step_s=dt)
            errors.append(abs(line.surface_water_ug-expected_pool))
            self.assertAlmostEqual(line.pore_water_ug, c*width**2, places=11)
            self.assertAlmostEqual(line.water_balance_error_ug, 0., places=11)
        self.assertLess(errors[1], errors[0]*.2)
        self.assertLess(errors[1], .001)

    def test_moving_source_moments_of_linear_planar_diffusion(self):
        # A uniformly timed packet has centre uniform in [0,v*t], initial
        # variance w²/12 per direction and mean age t/2. Its diffusion adds
        # 2*D*age only in that direction. The distant reflecting walls make a
        # negligible correction at the times and diffusivities used here.
        d, v, t, width, factor = .08, .4, 2., .24, .4
        line = PlanarLine(.02, v, capacity_ug_mm2=100., diffusivity_mm2_s=d, surface_diffusivity_mm2_s=d,
                          loss_per_s=0., longitudinal_factor=factor, power=1, footprint_mm=width,
                          x_bounds_mm=(-4.,4.), half_width_mm=4., dx_mm=.04, dy_mm=.04)
        line.advance_to(t, max_step_s=.02)
        mass = line.pore_saturation
        mean = np.sum(line.x_centres_mm[:, None]*mass) / mass.sum()
        self.assertAlmostEqual(mean, v*t/2, places=12)
        var_x = np.sum((line.x_centres_mm[:, None]-mean)**2*mass) / mass.sum()
        var_y = np.sum(line.y_centres_mm**2*mass) / mass.sum()
        self.assertAlmostEqual(var_x, width**2/12 + (v*t)**2/12 + factor*d*t, delta=.00016)
        self.assertAlmostEqual(var_y, width**2/12 + d*t, delta=.00016)
        self.assertLess(line.edge_saturation, 1e-11)
        self.assertEqual(line.surface_water_ug, 0.)
        self.assertAlmostEqual(line.water_balance_error_ug, 0., places=12)

        # Integrate the heat kernel for a square packet over its deposition
        # history for an independent check of both section observables.
        downstream = .4
        def uniform_kernel(age, offset, diffusivity):
            scale = np.sqrt(4.*diffusivity*age)
            return (erf((offset + width/2.) / scale) - erf((offset - width/2.) / scale)) / (2.*width)

        def profile(y):
            value, _ = quad(lambda age: uniform_kernel(age, v*age-downstream, factor*d) *
                            uniform_kernel(age, y, d), 0., t)
            return value * line.rate_ug_s / line.capacity_ug_mm2

        centre = profile(0.)
        fwhm = 2. * brentq(lambda y: profile(y)-.5*centre, 0., 2.)
        self.assertAlmostEqual(line.centre_saturation(downstream) / centre, 1., delta=.012)
        self.assertAlmostEqual(line.pore_width_mm(downstream) / fwhm, 1., delta=.018)

    def test_activity_sink_budget_and_capacity_consistency(self):
        law = PaperEvaporation(94., 77., cooled=True)
        args = dict(capacity_ug_mm2=94., diffusivity_mm2_s=0., evaporation=law,
                    x_bounds_mm=(-.5,.5), half_width_mm=.5, dx_mm=.05, dy_mm=.05)
        for changes in (dict(loss_per_s=.001), dict(capacity_ug_mm2=120.)):
            with self.assertRaises(ValueError):
                PlanarLine(2., 0., **(args | changes))
        q, t = 26., 8.
        line = PlanarLine(q, 0., **args)
        line.advance_to(t, max_step_s=t)
        # First half-dose alone already exceeds the free-water activity
        # threshold throughout the footprint and the sink remains constant.
        expected_loss = law.rates[-1] * t * .2**2 * 94.
        self.assertAlmostEqual(line.evaporated_water_ug, expected_loss, places=12)
        self.assertAlmostEqual(line.total_water_ug, q*t-expected_loss, places=11)

    def test_isolated_sections_converge_to_nonlinear_implicit_reference(self):
        # At sheet x=1 the exposure begins when the leading edge reaches that
        # position. With longitudinal flux disabled this is a continuously
        # loaded 1D section whose dose per unit length is q/v.
        v, q, t, x, width = .25, 15., 8., 1., .2
        args = dict(capacity_ug_mm2=94., diffusivity_mm2_s=.03, surface_diffusivity_mm2_s=.03,
                    loss_per_s=.04, power=4, footprint_mm=width)
        ref = FiniteLine(q/v, dye_mass_fraction=0., half_length_mm=2., cells=240,
                         application_duration_s=width/v, **args)
        ref.advance_to(t - (x-width/2)/v, max_step_s=.005)
        errors = []
        for spacing, dt in ((.05,.05), (.02,.0125)):
            line = PlanarLine(q, v, x_bounds_mm=(-.5,2.5), half_width_mm=2., dx_mm=spacing, dy_mm=spacing,
                              longitudinal_factor=0., **args)
            line.advance_to(t, max_step_s=dt)
            distance = v*t - x
            errors.append(np.abs([line.centre_saturation(distance) - ref.pore_saturation[0],
                                  line.pore_width_mm(distance) - ref.pore_width_mm(.5)]))
            self.assertAlmostEqual(line.water_balance_error_ug, 0., places=10)
            self.assertTrue(np.all(line.pore_saturation >= 0.))
            self.assertGreaterEqual(line.surface_water_ug, 0.)
        self.assertTrue(np.all(errors[1] < .42*errors[0]))
        self.assertTrue(np.all(errors[1] < [.003, .04]))

    def test_sealed_box_and_invalid_inputs(self):
        args = dict(capacity_ug_mm2=100., diffusivity_mm2_s=1., loss_per_s=0.,
                    x_bounds_mm=(-.5,.5), half_width_mm=.5, dx_mm=.1, dy_mm=.1)
        line = PlanarLine(2., 0., **args)
        line.advance_to(3., max_step_s=.07)
        self.assertGreater(line.edge_saturation, 0.)
        self.assertAlmostEqual(line.total_water_ug, 6., places=12)
        with self.assertRaises(ValueError):
            line.centre_saturation(.6)
        with self.assertRaises(ValueError):
            line.pore_width_mm(0., 1.1)
        for bad in (0., np.nan, 1.1):
            with self.assertRaises(ValueError):
                line.wet_interval_mm(bad)
        with self.assertRaises(ValueError):
            PlanarLine(1., 0., longitudinal_factor=np.nan, **args)


if __name__ == "__main__":
    unittest.main()
