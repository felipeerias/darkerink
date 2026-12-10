# SPDX-License-Identifier: MPL-2.0
"""Regression checks on quadrant mass accounting and the wash observation operators."""
import unittest

import numpy as np

from reference.cases.painting.paint_washes import comparisons, peak_width, radial_mean, run_case


class PaintWashesTest(unittest.TestCase):
    def test_quarter_sheet_radial_observation(self):
        axis = np.arange(50) + .5
        r2 = axis[None, :]**2 + axis[:, None]**2
        radii = np.array([4., 10., 25.])
        np.testing.assert_allclose(radial_mean(r2, 1., radii), radii**2, atol=.5)
        r = np.linspace(0, 1, 101)
        signal = .1 + np.maximum(1 - abs(r - .8) / .1, 0.)
        self.assertAlmostEqual(peak_width(r, signal), .1, places=12)

    def test_true_dose_and_dry_residue(self):
        result = run_case(("uniform", .3, 40., 0.))
        self.assertAlmostEqual(result["dry_pigment_ug"], 187.5, places=9)
        self.assertAlmostEqual(result["evaporated_ug"], 49812.5, places=7)
        rows = [dict(stage=s, diameters_mm=np.full(3, d)) for s, d in zip(("I", "II", "III"), (10., 7., 5.))]
        ratios = comparisons(rows)
        self.assertEqual(ratios["II"]["predicted"], [1.4] * 3)
        self.assertAlmostEqual(ratios["II"]["observed"], 3.45933, places=5)
