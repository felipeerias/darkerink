# SPDX-License-Identifier: MPL-2.0
"""Independent checks of circular injection, saturation and effective contact radius."""

from math import pi, sqrt
import unittest

import numpy as np
from scipy.integrate import quad

from reference.transport.planar_line import PlanarLine
from reference.transport.planar_source import disk_coverage, distribute_in_contact


class CircularSourceTest(unittest.TestCase):
    def test_offset_disk_cell_intersections_match_quadrature(self):
        # The exact solution for a cut cell is the one-dimensional integral
        # of its vertical chord. Include a tangency, an axis cell, and faces
        # that coincide with extrema. Use a nonuniform grid and lateral offset.
        x = np.array([-.6, -.4, -.25, -.11, .01, .09, .17, .29, .45, .65])
        y = np.array([0., .025, .09, .195, .26, .35, .46, .59])
        r, centre = .35, -.05
        region, fraction = disk_coverage(x, y, centre, r)
        actual = np.zeros((len(x)-1, len(y)-1))
        actual[region] = fraction * np.diff(x)[region[0]][:,None] * np.diff(y)[region[1]]
        expected = np.empty_like(actual)
        for i in range(len(x)-1):
            for j in range(len(y)-1):
                def chord(position):
                    top = sqrt(max(0., r*r-(position-centre)**2))
                    return max(0., min(y[j+1], top)-y[j])

                cut = [centre + sign*sqrt(max(0., r*r-height**2))
                       for sign in (-1., 1.) for height in (0., y[j], y[j+1])]
                breaks = [z for z in cut if x[i] < z < x[i+1]]
                expected[i,j] = quad(chord, x[i], x[i+1], points=breaks, epsabs=1e-13)[0]
        np.testing.assert_allclose(actual, expected, atol=2e-14)
        self.assertAlmostEqual(actual.sum(), .5*pi*r*r, places=14)

    def test_uniform_injection_below_activation_and_redistribution_at_the_cap(self):
        args = dict(capacity_ug_mm2=94., diffusivity_mm2_s=0., footprint_mm=.2,
                    dx_mm=.025, dy_mm=.025, half_width_mm=.5, x_bounds_mm=(-.5,1.5))
        fixed = PlanarLine(.2, .4, source="fixed_disk", **args)
        adaptive = PlanarLine(.2, .4, source="adaptive_disk", **args)
        for line in (fixed, adaptive):
            line.advance_to(2., max_step_s=.19)
            self.assertAlmostEqual(line.total_water_ug, .4, places=13)
            radius = line.footprint_mm / sqrt(pi)
            self.assertEqual(line.source_radius_mm, radius)
            self.assertEqual(line.max_source_radius_mm, radius)
            self.assertAlmostEqual(line.mean_source_radius_mm, radius, places=14)
            self.assertEqual(line.source_expanded_mass_fraction, 0.)
            self.assertEqual(line.source_boundary_excess_ug, 0.)
            # For a moving disk the transverse variance is R²/4 and its
            # longitudinal variance increases by the variance of uniform travel.
            m = line.pore_saturation
            mean = (m*line.x_centres_mm[:, None]).sum()/m.sum()
            var_x = (m*(line.x_centres_mm[:, None]-mean)**2).sum()/m.sum()
            var_y = (m*line.y_centres_mm**2).sum()/m.sum()
            self.assertAlmostEqual(mean, .4, delta=.0001)
            self.assertAlmostEqual(var_x, radius**2/4 + .8**2/12, delta=.0001)
            self.assertAlmostEqual(var_y, radius**2/4, delta=.0001)
        np.testing.assert_allclose(fixed.pore_saturation, adaptive.pore_saturation, atol=1e-15)

        water = np.array([.98,.1,.2])
        # One nearly saturated full cell, one half-covered cell and one full
        # cell accept a dose of 0.31. Their local increments are .01, .10, .20.
        distribute_in_contact(water, np.array([1.,.5,1.]), .99-water, .31)
        np.testing.assert_allclose(water, [.99,.20,.40], atol=1e-14)

    def test_expanding_stationary_disk_approaches_the_sharp_filling_solution(self):
        # With fixed centre, no losses or flow, all excess above the nominal
        # contact's capacity fills a growing disk. Compare the observed radius
        # and integrated second moment to a uniformly saturated continuum disk.
        target, q, end, capacity = .97, 7., 2., 80.
        exact_radius = sqrt(q*end / (pi*target*capacity))
        error = []
        for h, dt in ((.04, .0625), (.02, .03125), (.01, .015625)):
            line = PlanarLine(q, 0., capacity_ug_mm2=capacity, diffusivity_mm2_s=0.,
                              source="adaptive_disk", source_target=target, x_bounds_mm=(-.8,.8),
                              half_width_mm=.8, dx_mm=h, dy_mm=h)
            line.advance_to(end, max_step_s=dt)
            self.assertLessEqual(line.pore_saturation.max(), target+1e-14)
            self.assertEqual(line.surface_water_ug, 0.)
            self.assertEqual(line.source_boundary_excess_ug, 0.)
            self.assertLess(abs(line.water_balance_error_ug), 2e-12)
            m = line.pore_saturation
            y2 = (m*line.y_centres_mm**2).sum() / m.sum()
            error.append((abs(line.source_radius_mm-exact_radius), abs(y2-exact_radius**2/4)))
        self.assertLess(error[-1][0], error[0][0]/3)
        self.assertLess(error[-1][0], .003)
        # Relative phase of the circle with the cell faces can make the
        # second-moment error nonmonotonic as cell size decreases.
        self.assertLess(max(pair[1] for pair in error), 1e-5)

    def test_finite_sheet_fills_then_accepts_excess_in_minimum_contact(self):
        # On this domain the largest contained circle is short of the dose.
        line = PlanarLine(20., 0., capacity_ug_mm2=94., diffusivity_mm2_s=0.,
                          source="adaptive_disk", half_width_mm=.13, x_bounds_mm=(-.25,.25),
                          dx_mm=.025, dy_mm=.025)
        line.advance_to(3., max_step_s=.5)
        self.assertAlmostEqual(line.max_source_radius_mm, .13)
        self.assertGreater(line.source_boundary_excess_ug, 50.)
        self.assertGreater(line.surface_water_ug, 50.)
        self.assertLess(abs(line.water_balance_error_ug), 2e-13)
        for kwargs in (dict(source="undefined"), dict(source_target=0.), dict(source_target=np.nan),
                       dict(source="fixed_disk", half_width_mm=.101)):
            with self.assertRaises(ValueError):
                PlanarLine(0., 0., capacity_ug_mm2=94., diffusivity_mm2_s=0., **kwargs)


if __name__ == "__main__":
    unittest.main()
