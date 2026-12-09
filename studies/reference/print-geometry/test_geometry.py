# SPDX-License-Identifier: MPL-2.0
"""Analytic limits, mass balance, wet-end detection and fixture split."""

from math import erf, expm1, log1p, pi, sqrt
import unittest

import numpy as np
from scipy.integrate import trapezoid

from replay import END_THRESHOLD, MovingPrint, SHEET_MASS, compare_author_simulation, read_rows, role


class MovingPrintTest(unittest.TestCase):
    def test_stationary_gaussian_diffuses(self):
        run = MovingPrint(0., 10., 4., .025, loss=0.)
        expected = 4./(4*pi*.025) * log1p(2*.025*10./run.sigma**2)
        self.assertAlmostEqual(run.density(0.), expected, places=9)
        left, right, _ = run.wet_interval()
        self.assertAlmostEqual(left, -right, places=12)
        self.assertAlmostEqual(run.density(right)/SHEET_MASS, END_THRESHOLD, places=11)

    def test_translated_gaussian_without_dispersion(self):
        speed, time, rate = .1, 10., 2.
        run = MovingPrint(speed, time, rate, 0., loss=0.)
        for x in (-.2, 0., .5, 1., 1.2):
            scale = sqrt(2.) * run.sigma
            difference = erf(x/scale) - erf((x-speed*time)/scale)
            expected = rate*difference/(2*sqrt(2*pi)*speed*run.sigma)
            self.assertAlmostEqual(run.density(x), expected, places=11)
            self.assertAlmostEqual(run.transverse_fwhm(x), .2, places=11)

    def test_integrated_area_matches_input_and_evaporation(self):
        speed, time, rate, loss = .15, 8., 3., .08
        run = MovingPrint(speed, time, rate, .02, loss=loss)
        y = np.linspace(-7*run.max_sigma, 7*run.max_sigma, 121)
        x = np.linspace(y[0], run.length+y[-1], 141)
        # Sample the actual two-dimensional field independently of the mixture weights.
        mass = trapezoid([trapezoid([run.density(xi, yi) for xi in x], x) for yi in y], y)
        expected = -rate*expm1(-loss*time)/loss
        self.assertAlmostEqual(mass, expected, places=8)

    def test_outer_threshold_and_below_detection(self):
        run = MovingPrint(.05, 100., 13., .014)
        left, right, peak = run.wet_interval()
        self.assertLess(left, 0.)
        self.assertGreater(right, run.length)
        self.assertGreater(peak, END_THRESHOLD)
        for x in (left, right):
            self.assertAlmostEqual(run.density(x)/SHEET_MASS, END_THRESHOLD, places=10)
        weak = MovingPrint(.05, 100., .0001, .014)
        self.assertEqual(weak.wet_interval()[:2], (None, None))
        self.assertEqual(MovingPrint(1., 0., 1., .1).wet_interval(), (None, None, 0.))
        self.assertIsNone(MovingPrint(1., 0., 1., .1).transverse_fwhm(0.))

    def test_unique_evaluation_conditions(self):
        rows = read_rows("wet-ends.csv")
        unique = [r for r in rows if role(r) != "repeated_condition"]
        settings = {(r["speed_mm_s"], r["frequency_hz"], r["time_s"]) for r in unique}
        self.assertEqual(len(settings), len(unique))
        self.assertEqual(len(settings), 15)
        self.assertEqual(len([r for r in rows if role(r) == "fit"]), 3)

    def test_published_model_uses_only_same_panel_and_frequency(self):
        result = compare_author_simulation(read_rows("wet-ends.csv"), read_rows("author-simulation.csv"))
        matches = result["matched_settings"]
        self.assertEqual([r["frequency_hz"] for r in matches], [30., 100., 300., 500., 1000.])
        self.assertAlmostEqual(matches[2]["measured_wet_end_mm"], 15.8097)
        self.assertAlmostEqual(result["rmse_mm"], 7.82815, places=4)


if __name__ == "__main__":
    unittest.main()
