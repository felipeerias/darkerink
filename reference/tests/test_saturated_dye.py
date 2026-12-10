# SPDX-License-Identifier: MPL-2.0
import unittest

import numpy as np
from scipy.special import erfc, erfcinv

from reference.cases.strips.saturated_dye import (D_MM2_S, crossing, fit_apparent_dispersion, fit_velocity,
                                     numerical_check, step_profile)
from reference.transport.solute import SoluteStrip
from reference.transport.water import Paper, SaturatedFlowStrip


class SaturatedDyeTest(unittest.TestCase):
    def test_half_line_diffusion_limit_and_dirichlet_boundary(self):
        d, t = D_MM2_S, 3600.
        x = np.arange(8.)
        np.testing.assert_allclose(step_profile(x, t, d, 0.), erfc(x / (2*np.sqrt(d*t))))
        self.assertAlmostEqual(crossing(t, .5, d, 0.), 2*np.sqrt(d*t)*erfcinv(.5))
        self.assertAlmostEqual(step_profile(0., t, d, .007), 1.)
        self.assertEqual(step_profile(110., t, d, .007), 0.)

    def test_velocity_uses_only_early_midpoints(self):
        velocity = .007
        observations = {t: {.2: 100., .5: crossing(t, .5, D_MM2_S, velocity), .8: 10.}
                        for t in (600, 1200, 1800)}
        observations[3600] = {.5: 6.}
        self.assertAlmostEqual(fit_velocity(observations, D_MM2_S), velocity, places=9)

    def test_dispersion_recovers_early_flanks_with_missing_readings(self):
        d, v = .001, .006
        observations = {t: {level: crossing(t, level, d, v) for level in (.2, .5, .8)}
                        for t in (600, 1200, 1800, 2400)}
        del observations[600][.8]
        del observations[1200][.8]
        fit = fit_apparent_dispersion(observations)
        np.testing.assert_allclose(fit, [d, v], rtol=1e-7)
        observations[2400] = {.2: 90., .5: 80., .8: 55.}
        self.assertEqual(fit, fit_apparent_dispersion(observations))

    def test_uniform_carrier_supply_and_effluent_ledgers(self):
        water = SaturatedFlowStrip(Paper(0., 0., .5, .2), length_mm=2., width_mm=3.,
                                   cells=20, velocity_mm_s=.1)
        dye = SoluteStrip(water, retention_capacity=.8, initial_concentration=.7, diffusivity_mm2_s=.02)
        dye.advance_to(4., max_step_s=.25, supplied=True, inlet_concentration=.7)
        np.testing.assert_allclose(dye.concentration, .7)
        self.assertAlmostEqual(water.supplied_mg, .5*.2*3.*.1*4.)
        self.assertEqual(water.discharged_mg, water.supplied_mg)
        self.assertAlmostEqual(dye.supplied_mass, .7*water.supplied_mg)
        self.assertAlmostEqual(dye.discharged_mass, .7*water.discharged_mg)
        dye.advance_to(5., max_step_s=.25, supplied=False)
        self.assertEqual(water.balance_error_mg, 0.)
        self.assertAlmostEqual(dye.balance_error, 0.)
        self.assertAlmostEqual(dye.discharged_mass, .7*.5*.2*3.*.1*4.)

    def test_gradient_converges_under_refinement(self):
        coarse = numerical_check([600.], .007, .08, 2., length_mm=12.)
        fine = numerical_check([600.], .007, .04, 1., length_mm=12.)
        self.assertLess(fine["max_width_error_mm"], .7 * coarse["max_width_error_mm"])
        self.assertLess(fine["relative_dye_balance_error"], 1e-12)
        self.assertLess(fine["terminal_concentration_ratio"], 1e-12)
