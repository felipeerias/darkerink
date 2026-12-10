# SPDX-License-Identifier: MPL-2.0
"""Check inference of a visible contour near the sealed end of a strip."""

import unittest

import numpy as np

from reference.cases.strips.liu import fit_front_threshold
from reference.transport.water import Paper, WaterStrip


class CameraTest(unittest.TestCase):
    def test_shared_contour_when_late_profiles_reach_the_tip(self):
        strip = WaterStrip(Paper(1., 0., .6, .15), length_mm=4., width_mm=1., cells=4)
        profiles = [[.9, .4, .2, .0], [.95, .8, .7, .6], [.99, .9, .8, .75]]
        expected = .71
        heights = np.array([strip.front_in_profile(s, expected, supplied=True) for s in profiles])
        self.assertEqual(heights[-1], strip.length_mm)
        self.assertAlmostEqual(fit_front_threshold(strip, profiles, heights), expected)
