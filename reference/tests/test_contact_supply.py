# SPDX-License-Identifier: MPL-2.0
"""Absolute source checks for a maintained wet contact."""

import unittest

import numpy as np
from scipy.special import k0, k1

from reference.cases.printing.contact_supply import PrescribedContact


class PrescribedContactTest(unittest.TestCase):
    def test_translation_matches_geometric_supply_without_drainage(self):
        # After integer-cell travel, the increase of a discrete stadium on
        # each row is precisely the travel distance. Its width is 2R here.
        r, speed, t, c, target = .25, .2, 3., 100., .99
        for dt in (.0625, 2.):
            line = PrescribedContact(r, speed, target=target, capacity_ug_mm2=c,
                                     diffusivity_mm2_s=0., loss_per_s=0.,
                                     x_bounds_mm=(-1., 2.), half_width_mm=1., dx_mm=.025, dy_mm=.025)
            line.advance_to(t, max_step_s=dt)
            self.assertAlmostEqual(line.resupplied_water_ug, 2.*r*speed*t*target*c, places=10)
            self.assertAlmostEqual(line.initial_water_ug/(np.pi*r*r*target*c), 1., delta=.01)
            self.assertAlmostEqual(line.water_balance_error_ug, 0., places=11)
            self.assertEqual(line.surface_water_ug, 0.)
            self.assertAlmostEqual(line.centre_saturation(0.), target)
            self.assertEqual(line.edge_saturation, 0.)

    def test_stationary_evaporating_disk(self):
        k, t, dt = .004, 8., .125
        line = PrescribedContact(.25, 0., loss_per_s=k, diffusivity_mm2_s=0.)
        line.advance_to(t, max_step_s=dt)
        expected = line.initial_water_ug * -np.expm1(-k*dt) * t/dt
        self.assertAlmostEqual(line.resupplied_water_ug, expected, places=12)
        self.assertAlmostEqual(line.evaporated_water_ug, expected, places=12)
        self.assertAlmostEqual(line.total_water_ug, line.initial_water_ug, places=12)

    def test_steady_supply_to_a_diffusing_evaporating_sheet(self):
        # Exterior steady saturation is target*K0(r/L)/K0(R/L), L=sqrt(D/k).
        # Source demand sums radial flow at R and evaporation within the disk.
        r, d, k, c, target = .25, .02, .4, 100., .85
        scale = np.sqrt(d/k)
        edge_flow = 2.*np.pi*r*c*target*np.sqrt(d*k)*k1(r/scale)/k0(r/scale)
        exact = edge_flow + np.pi*r*r*c*k*target
        errors = []
        for spacing, dt in ((.05, .05), (.025, .0125)):
            line = PrescribedContact(r, 0., target=target, capacity_ug_mm2=c,
                                     diffusivity_mm2_s=d, loss_per_s=k, power=1.,
                                     x_bounds_mm=(-1.5, 1.5), half_width_mm=1.5,
                                     dx_mm=spacing, dy_mm=spacing)
            line.advance_to(20., max_step_s=dt)
            before = line.resupplied_water_ug
            line.advance_to(24., max_step_s=dt)
            rate = (line.resupplied_water_ug-before)/4.
            errors.append(abs(rate/exact-1.))
            self.assertLess(line.edge_saturation, .003)
            self.assertAlmostEqual(line.water_balance_error_ug, 0., places=8)
        self.assertLess(errors[1], .6*errors[0])
        self.assertLess(errors[1], .08)

    def test_refuses_unresolved_and_out_of_bounds_contacts(self):
        with self.assertRaises(ValueError):
            PrescribedContact(.01, .1, dx_mm=.2, dy_mm=.1)
        line = PrescribedContact(.25, .1, x_bounds_mm=(-1., 1.))
        with self.assertRaises(ValueError):
            line.advance_to(10., max_step_s=.1)
        self.assertEqual(line.resupplied_water_ug, 0.)


if __name__ == "__main__":
    unittest.main()
