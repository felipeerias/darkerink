# SPDX-License-Identifier: MPL-2.0
"""Budgets, heat-equation limits and width observations for a finite line dose."""

import unittest

import numpy as np

from reference.transport.finite_line import FiniteLine


class FiniteLineTest(unittest.TestCase):
    def test_overloaded_footprint_exact_capacity_and_stock_mass(self):
        for cells in (8, 137):
            line = FiniteLine(270., capacity_ug_mm2=94., diffusivity_mm2_s=.5,
                              loss_per_s=.1, retention_capacity=.4, cells=cells)
            self.assertAlmostEqual(line.pore_water_ug_mm, 94 * .2)
            self.assertAlmostEqual(line.surface_water_ug_mm, 270 * .99975 - 94 * .2)
            self.assertAlmostEqual(line.total_dye_ug_mm, 270 * .00025)
            self.assertGreater(line.surface_dye_ug_mm, line.pore_dye_ug_mm)
            self.assertAlmostEqual(line.total_dye_ug_mm, line.surface_dye_ug_mm +
                                   line.pore_dye_ug_mm + line.retained_dye_ug_mm + line.dry_dye_ug_mm)
            self.assertEqual(line.max_dye_width_mm, .2)
            self.assertEqual(line.wet_width_mm, .2)
            self.assertEqual(line.pore_width_mm(.5), .2)

    def test_immobile_pool_evaporates_at_constant_rate_then_storage_falls(self):
        # Initially 2.5 capacities of water in the footprint. In three
        # seconds the surface dries at 0.5 capacities/s; the remaining pore
        # water then follows the backward-Euler first-order loss solution.
        line = FiniteLine(50 / .99, capacity_ug_mm2=100., diffusivity_mm2_s=0.,
                          loss_per_s=.5, dye_mass_fraction=.01, retention_capacity=.2)
        for t, expected in [(1., 2.), (2., 1.5), (3., 1.), (4., 2/3), (5., 4/9)]:
            line.advance_to(t, max_step_s=1.)
            self.assertAlmostEqual(line.total_water_ug_mm, 20. * expected)
            self.assertAlmostEqual(line.water_balance_error_ug_mm, 0., places=12)
            self.assertAlmostEqual(line.dye_balance_error_ug_mm, 0., places=12)
            self.assertAlmostEqual(line.dye_width_mm, .2)
            self.assertAlmostEqual(line.pore_width_mm(.5), .2)
        self.assertGreater(line.retained_dye_ug_mm, 0.)
        self.assertEqual(line.surface_dye_ug_mm, 0.)

    def test_solid_and_liquid_partition_does_not_perturb_water_or_dye_dose(self):
        args = dict(capacity_ug_mm2=94., diffusivity_mm2_s=.3, loss_per_s=0.,
                    surface_diffusivity_mm2_s=.15, cells=120)
        passive, bound = FiniteLine(270., **args), FiniteLine(270., retention_capacity=2., **args)
        for t in (.04, .4, 2.):
            for line in (passive, bound):
                line.advance_to(t, max_step_s=.02)
                self.assertAlmostEqual(line.initial_water_ug_mm, line.total_water_ug_mm, places=10)
                self.assertAlmostEqual(line.total_dye_ug_mm, line.initial_dye_ug_mm)
            np.testing.assert_array_equal(passive.pore_saturation, bound.pore_saturation)
            np.testing.assert_array_equal(passive.surface_water, bound.surface_water)
            total_water = passive.pore_saturation + passive.surface_water
            np.testing.assert_allclose(passive.dye_ug_mm2, .00025/.99975 * 94 * total_water, atol=1e-13)
        self.assertLess(bound.max_dye_width_mm, passive.max_dye_width_mm)

    def test_two_water_compartments_reduce_to_linear_heat_solution(self):
        # With m=1 and equal conductances, the total U obeys the heat
        # equation even across the transition between filled and pooled cells.
        # Exact Neumann cosine-series cell averages for the initial top hat.
        def solution_error(cells, dt):
            length, radius, diffusivity, t = 2., .2, .1, .2
            line = FiniteLine(3. * 2 * radius * 94., capacity_ug_mm2=94.,
                              diffusivity_mm2_s=diffusivity, surface_diffusivity_mm2_s=diffusivity,
                              power=1, loss_per_s=0., dye_mass_fraction=0., half_length_mm=length,
                              footprint_mm=2*radius, cells=cells)
            line.advance_to(t, max_step_s=dt)
            n = np.arange(1, 160)
            k = n * np.pi / length
            coeff = 6 * np.sin(k * radius) / (n * np.pi) * np.exp(-diffusivity * t * k*k)
            averages = np.cos(np.outer(k, line.centres_mm)) * np.sinc(np.outer(k, line.widths_mm)/(2*np.pi))
            exact = 3 * radius / length + coeff @ averages
            self.assertEqual(line.max_dye_width_mm, 0.)
            self.assertGreater(line.surface_water_ug_mm, 0.)
            self.assertAlmostEqual(line.water_balance_error_ug_mm, 0., places=10)
            return max(abs(line.pore_saturation + line.surface_water - exact))
        coarse, fine = solution_error(100, .0025), solution_error(200, .000625)
        self.assertLess(fine, .35 * coarse)
        self.assertLess(fine, .005)

    def test_maxima_include_each_intermediate_step_and_can_occur_at_different_times(self):
        args = dict(capacity_ug_mm2=94., diffusivity_mm2_s=.4, loss_per_s=1., retention_capacity=.5)
        line, sampled = FiniteLine(135., **args), FiniteLine(135., **args)
        line.advance_to(8., max_step_s=.125)
        wet, dye = [(0., sampled.wet_width_mm)], [(0., sampled.dye_width_mm)]
        for i in range(1, 65):
            sampled.advance_to(i/8, max_step_s=.125)
            wet.append((sampled.time_s, sampled.wet_width_mm))
            dye.append((sampled.time_s, sampled.dye_width_mm))
        t_wet, w = max(wet, key=lambda pair: pair[1])
        t_dye, c = max(dye, key=lambda pair: pair[1])
        self.assertAlmostEqual(line.max_wet_width_mm, w)
        self.assertAlmostEqual(line.max_dye_width_mm, c)
        self.assertEqual(line.wet_peak_time_s, t_wet)
        self.assertEqual(line.dye_peak_time_s, t_dye)
        self.assertLess(t_wet, t_dye)
        self.assertLess(line.wet_peak_time_s, line.dye_peak_time_s)
        self.assertLess(line.wet_width_mm, line.max_wet_width_mm)

    def test_zero_dose_and_invalid_arguments(self):
        line = FiniteLine(0., capacity_ug_mm2=94., diffusivity_mm2_s=.5, loss_per_s=1.)
        line.advance_to(1., max_step_s=.2)
        self.assertEqual(line.total_water_ug_mm, 0.)
        self.assertEqual(line.pore_width_mm(.5), 0.)
        self.assertEqual(line.total_dye_ug_mm, 0.)
        self.assertEqual(line.max_wet_width_mm, 0.)
        with self.assertRaises(ValueError):
            line.advance_to(.5, max_step_s=.2)
        with self.assertRaises(ValueError):
            line.pore_width_mm(0.)
        with self.assertRaises(ValueError):
            FiniteLine(1., capacity_ug_mm2=-1., diffusivity_mm2_s=.5, loss_per_s=1.)

    def test_timed_source_delivers_only_the_prescribed_stock(self):
        args = dict(capacity_ug_mm2=94., diffusivity_mm2_s=.5, loss_per_s=.3,
                    retention_capacity=1.7, surface_diffusivity_mm2_s=.1, application_duration_s=.7)
        for load in (270., 0.):
            line = FiniteLine(load, **args)
            self.assertEqual(line.max_wet_width_mm, 0.)
            self.assertEqual(line.max_dye_width_mm, 0.)
            for t in (0., .11, .57, 1., 1.2):
                line.advance_to(t, max_step_s=.4)
                fraction = min(1., t/.7)
                self.assertAlmostEqual(line.supplied_water_ug_mm, fraction*load*.99975)
                self.assertAlmostEqual(line.supplied_dye_ug_mm, fraction*load*.00025)
                self.assertAlmostEqual(line.remaining_to_apply_water_ug_mm, (1-fraction)*load*.99975)
                self.assertAlmostEqual(line.remaining_to_apply_dye_ug_mm, (1-fraction)*load*.00025)
                self.assertAlmostEqual(line.water_balance_error_ug_mm, 0., places=9)
                self.assertAlmostEqual(line.dye_balance_error_ug_mm, 0., places=12)
        # Landing on shutoff explicitly must yield the same result as
        # crossing it in a single call, even with a much larger max step.
        whole, split = FiniteLine(270., **args), FiniteLine(270., **args)
        whole.advance_to(1., max_step_s=1.)
        split.advance_to(.7, max_step_s=1.)
        split.advance_to(1., max_step_s=1.)
        np.testing.assert_allclose(whole.pore_saturation, split.pore_saturation, atol=1e-10)
        np.testing.assert_allclose(whole.dye_ug_mm2, split.dye_ug_mm2, atol=1e-12)

    def test_timed_source_and_evaporation_converge_to_forced_ode(self):
        # With immobile unsaturated water, U' = dose/T - k U during
        # deposition. Thereafter U' = -k U.
        duration, t, k = .75, 1.25, 2.
        exact = (1 - np.exp(-k*duration)) / (duration*k) * np.exp(-k*(t-duration))
        def error(dt):
            line = FiniteLine(5., capacity_ug_mm2=94., diffusivity_mm2_s=0., loss_per_s=k,
                              application_duration_s=duration, dye_mass_fraction=0.)
            line.advance_to(t, max_step_s=dt)
            return abs(line.total_water_ug_mm/5. - exact)
        coarse, fine = error(.025), error(.0125)
        self.assertLess(fine, .55 * coarse)

    def test_short_exposure_converges_to_instantaneous_input(self):
        args = dict(capacity_ug_mm2=94., diffusivity_mm2_s=.3, loss_per_s=.3,
                    retention_capacity=1., surface_diffusivity_mm2_s=.2)
        instant = FiniteLine(150., **args)
        self.assertEqual(instant.supplied_water_ug_mm, instant.initial_water_ug_mm)
        self.assertEqual(instant.remaining_to_apply_dye_ug_mm, 0.)
        instant.advance_to(.5, max_step_s=.005)
        errors = []
        for duration in (.10, .01):
            line = FiniteLine(150., application_duration_s=duration, **args)
            line.advance_to(.5, max_step_s=.005)
            differences = [np.max(abs(line.pore_saturation - instant.pore_saturation)),
                           np.max(abs(line.dye_ug_mm2 - instant.dye_ug_mm2))]
            errors.append(differences)
        self.assertTrue(np.all(np.asarray(errors[1]) < .3*np.asarray(errors[0])))
