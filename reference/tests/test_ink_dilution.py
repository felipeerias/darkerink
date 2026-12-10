# SPDX-License-Identifier: MPL-2.0
"""Regression checks for the dilution study's dry-support and wet-front measurements."""
import unittest

import numpy as np

from reference.cases.strips import ink_strip
from reference.cases.strips.ink_dilution import positive_deposit_extent, water_front


class InkDilutionTest(unittest.TestCase):
    def test_positive_deposit_includes_trace_loading_and_excludes_detached_marks(self):
        h = .25
        shape = (round(ink_strip.HEIGHT/h), round(ink_strip.WIDTH/h))
        deposit = np.zeros(shape)
        # Close to zero in any practical scan but still optically eligible for the upper bound.
        deposit[:round((ink_strip.DEPTH+6.)/h)] = 1e-20
        deposit[round((ink_strip.DEPTH+25.)/h)] = 1.
        rise, bound = positive_deposit_extent(deposit, h, "diluted")
        self.assertLess(abs(rise-6.), h)
        self.assertIsNone(bound)
        self.assertEqual(ink_strip.measurements(deposit, h, "diluted")["max_rise_at_b_mm"], 0.)

    def test_wet_front_reports_outer_cell_edge_above_dip_at_declared_threshold(self):
        profile = ink_strip.CAPACITY*np.array([1., 1., .20, .01, .005])
        self.assertEqual(water_front(profile, .10, .5, 2), .5)
        self.assertEqual(water_front(profile, .01, .5, 2), 1.)
        self.assertEqual(water_front(profile, .5, .5, 2), 0.)
