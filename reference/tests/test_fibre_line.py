# SPDX-License-Identifier: MPL-2.0
"""Independent limiting solutions and budget checks for delayed fibre exchange."""

import unittest

import numpy as np
from scipy.linalg import expm

from reference.transport.fibre_line import FibreLine
from reference.transport.finite_line import FiniteLine


class FibreLineTest(unittest.TestCase):
    def test_exact_fast_exchange_and_zero_fibre_limits(self):
        args = dict(capacity_ug_mm2=94., diffusivity_mm2_s=.45, surface_diffusivity_mm2_s=.2,
                    power=4, loss_per_s=.25, cells=52)
        for exposure in (0., .2):
            ref = FiniteLine(135., dye_mass_fraction=0., application_duration_s=exposure, **args)
            sample = [FibreLine(135., fibre_fraction=f, exchange_rate_per_s=h,
                                application_duration_s=exposure, **args)
                      for f, h in ((0., .4), (.4, np.inf))]
            for t in (0., .07, .25, 1.):
                for line in [ref, *sample]:
                    line.advance_to(t, max_step_s=.03)
                for line in sample:
                    np.testing.assert_array_equal(line.internal_saturation, ref.pore_saturation)
                    np.testing.assert_array_equal(line.surface_water, ref.surface_water)
                    np.testing.assert_array_equal(line.fibre_water, line.fibre_fraction * ref.pore_saturation)
                    self.assertEqual(line.evaporated_water_ug_mm, ref.evaporated_water_ug_mm)
                    self.assertEqual(line.max_wet_width_mm, ref.max_wet_width_mm)

    def test_exchange_and_evaporation_in_an_unsaturated_closed_cell(self):
        # At all times H=0, F starts dry, U_t=-kU and
        # (fU-F)_t=-(k+h/p)(fU-F). Both modes are eigenmodes of backward Euler.
        f, h, k, u0, dt = .4, .6, .2, .3, .25
        line = FibreLine(u0 * 100 * .2, capacity_ug_mm2=100., footprint_mm=.2, fibre_fraction=f,
                         exchange_rate_per_s=h, loss_per_s=k, diffusivity_mm2_s=0.)
        for n in range(1, 17):
            line.advance_to(n * dt, max_step_s=dt)
            u = u0 * (1. + dt*k)**(-n)
            fibre = f * (u - u0 * (1. + dt*(k+h/(1.-f)))**(-n))
            self.assertAlmostEqual(line.internal_saturation[0], u, places=13)
            self.assertAlmostEqual(line.fibre_water[0], fibre, places=13)
            self.assertAlmostEqual(line.mobile_pore_water[0], u-fibre, places=13)
            self.assertAlmostEqual(line.water_balance_error_ug_mm, 0., places=12)

    def test_pooled_water_fills_fibres_to_their_available_capacity(self):
        f, h, dt = .35, .75, .5
        line = FibreLine(100., capacity_ug_mm2=100., footprint_mm=.2, fibre_fraction=f,
                         exchange_rate_per_s=h, loss_per_s=0., diffusivity_mm2_s=0.)
        for n in range(17):
            line.advance_to(n * dt, max_step_s=dt)
            fibre = f * (1.-(1.+h*dt)**(-n))
            self.assertAlmostEqual(line.fibre_water[0], fibre, places=13)
            self.assertAlmostEqual(line.mobile_pore_water[0], 1.-f, places=13)
            self.assertAlmostEqual(line.surface_water[0], 5.-(1.-f)-fibre, places=13)
            self.assertAlmostEqual(line.water_balance_error_ug_mm, 0., places=12)

    def test_fibres_release_water_to_drier_pores_without_evaporation(self):
        line = FibreLine(4., capacity_ug_mm2=94., fibre_fraction=.5, exchange_rate_per_s=2.,
                         loss_per_s=0., diffusivity_mm2_s=.15, power=1, cells=58)
        line.advance_to(.5, max_step_s=.015625)
        filled = line.fibre_water[0]
        self.assertGreater(filled, line.mobile_pore_water[0])
        line.advance_to(2., max_step_s=.015625)
        self.assertLess(line.fibre_water[0], filled)
        self.assertAlmostEqual(line.total_water_ug_mm, 4., places=12)
        self.assertEqual(line.evaporated_water_ug_mm, 0.)

    def test_stiff_finite_exchange_converges_to_instantaneous_equilibrium(self):
        args = dict(capacity_ug_mm2=94., diffusivity_mm2_s=.3, power=3, loss_per_s=.25,
                    surface_diffusivity_mm2_s=.2, cells=52, fibre_fraction=.6)
        profiles = []
        for h in (1e4, 1e6, np.inf):
            line = FibreLine(135., exchange_rate_per_s=h, **args)
            line.advance_to(.625, max_step_s=.03125)
            profiles.append(np.vstack((line.internal_saturation, line.fibre_water, line.surface_water)))
        slower, faster = (np.max(abs(profile - profiles[-1])) for profile in profiles[:2])
        self.assertLess(faster, .012 * slower)
        self.assertLess(faster, 1e-6)

    def test_two_compartment_diffusion_matches_first_neumann_mode(self):
        # The cosine coefficient in the unsaturated linear law decouples
        # into a two-by-two pore/fibre system on a sealed interval. This
        # checks spatial transport, local exchange and the p normalization.
        length, radius, d, f, h, k, u0, t = 2., .3, .1, .4, .7, .12, .9*(1.-.4), 1.5
        wave = np.pi / length
        rate = h*f/(1.-f)
        matrix = np.array([[-d*wave**2/(1.-f) - rate - k, h], [rate, -h-k]])
        initial = [2*u0*np.sin(wave*radius)/(wave*length), 0.]
        exact = expm(t*matrix) @ initial

        def error(cells, dt):
            line = FibreLine(2*radius*94*u0, capacity_ug_mm2=94., fibre_fraction=f, exchange_rate_per_s=h,
                             loss_per_s=k, diffusivity_mm2_s=d, power=1, half_length_mm=length,
                             footprint_mm=2*radius, cells=cells)
            line.advance_to(t, max_step_s=dt)
            first_mode = 2/length * line.widths_mm * np.cos(wave*line.centres_mm)
            actual = [first_mode @ line.mobile_pore_water, first_mode @ line.fibre_water]
            self.assertLess(abs(line.water_balance_error_ug_mm), 1e-10)
            self.assertEqual(line.surface_water_ug_mm, 0.)
            return max(abs(actual-exact))

        coarse, fine = error(80, .0075), error(160, .001875)
        self.assertLess(fine, .32*coarse)
        self.assertLess(fine, .00005)

    def test_timed_loading_and_drying_bound_every_compartment(self):
        for rate in (0., 2., 1e7):
            line = FibreLine(135., capacity_ug_mm2=94., fibre_fraction=.6, exchange_rate_per_s=rate,
                             diffusivity_mm2_s=.7, surface_diffusivity_mm2_s=.12, loss_per_s=.3,
                             power=4, cells=48, application_duration_s=.3)
            for t in (.04, .3, .7, 2., 30.):
                line.advance_to(t, max_step_s=.09)
                self.assertTrue(np.all((line.fibre_water >= 0) & (line.fibre_water <= .6+1e-14)))
                self.assertTrue(np.all((line.mobile_pore_water >= 0) & (line.mobile_pore_water <= .4)))
                np.testing.assert_allclose(line.internal_saturation, line.fibre_water + line.mobile_pore_water)
                self.assertAlmostEqual(line.supplied_water_ug_mm, 135*min(1., t/.3), places=12)
                self.assertAlmostEqual(line.water_balance_error_ug_mm, 0., places=9)
                self.assertAlmostEqual(line.total_water_ug_mm, line.fibre_water_ug_mm +
                                       line.mobile_pore_water_ug_mm + line.surface_water_ug_mm, places=11)
            if rate == 0.:
                self.assertEqual(line.fibre_water_ug_mm, 0.)

    def test_no_water_and_invalid_material(self):
        args = dict(capacity_ug_mm2=94., diffusivity_mm2_s=.1, loss_per_s=.2)
        for f, h in ((1., .3), (-.01, 0.), (.1, np.nan), (.2, -1.)):
            with self.assertRaises(ValueError):
                FibreLine(0., fibre_fraction=f, exchange_rate_per_s=h, **args)
        line = FibreLine(0., fibre_fraction=.9, exchange_rate_per_s=.5, **args)
        line.advance_to(.3, max_step_s=.2)
        self.assertEqual(line.pore_width_mm(.5), 0.)
        self.assertEqual(line.water_balance_error_ug_mm, 0.)


if __name__ == "__main__":
    unittest.main()
