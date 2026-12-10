# SPDX-License-Identifier: MPL-2.0
"""Check calibration splits and conversion from deposited doses to measured observables."""

from dataclasses import replace
import unittest
from unittest.mock import Mock, patch

import numpy as np

from reference.cases.printing import print_planar
from reference.cases.printing.print_water import fit_clock, read_rows
from reference.cases.printing.printed_line import evaluate, fit, observations


class PrintingBenchmarkTest(unittest.TestCase):
    def test_held_out_widths_leave_both_calibrations_fixed(self):
        # Analytic surrogate makes this a test of which observations the two
        # fits consume, independently of the finite-volume solver tests.
        def widths(load, ratio, retention, *args, **kwargs):
            return {"wet_mm": ratio * load**.5, "dye_mm": load**.5 / (1. + retention)}

        rows = [replace(row, observed_wet_mm=2*row.load**.5, observed_dye_mm=row.load**.5/4)
                for row in observations()]
        changed = [row if row.role == "fit" else replace(row, observed_wet_mm=150., observed_dye_mm=80.)
                   for row in rows]
        with patch("reference.cases.printing.printed_line.simulate", side_effect=widths):
            parameters = fit(rows, 0., 160, 1)
            self.assertEqual(parameters, fit(changed, 0., 160, 1))
            np.testing.assert_allclose(parameters, (2., 3.), rtol=.005)
            report = evaluate(changed, *parameters, 0., 160, 1)
        self.assertEqual(report["scores"]["reserved_speed"]["count"], 2)
        self.assertEqual(report["scores"]["reserved_rate"]["count"], 2)
        self.assertEqual(report["scores"]["repeated_setting"]["count"], 1)

    def test_clock_uses_only_prespecified_widths(self):
        rows = read_rows("venditti-dynamics-water.csv")
        rows = [dict(r, water_fwhm_mm=.003*r["age_s"]) for r in rows]
        changed = [dict(r, centre_excess_kg_kg=4.,
                        water_fwhm_mm=r["water_fwhm_mm"] if r["speed_mm_s"] in (.1, .5) else 100.)
                   for r in rows]

        def width(row, loss, *args):
            return {"predicted_water_fwhm_mm": loss*row["age_s"]}

        with patch("reference.cases.printing.print_water.sample", side_effect=width):
            rate, bound = fit_clock(rows, 10., 1., 8, 160, 1)
            self.assertEqual((rate, bound), fit_clock(changed, 10., 1., 8, 160, 1))
        self.assertFalse(bound)
        self.assertAlmostEqual(rate, .003, delta=1e-6)

    def test_disk_radius_fit_uses_one_experimental_peak(self):
        rows = print_planar.observations()
        peaks = [r for r in rows if r["kind"] == "peak"]
        self.assertEqual([r["frequency_hz"] for r in peaks], [30., 100., 300., 500., 1000.])
        self.assertTrue(all(r["series"] == "experiment" for r in peaks))
        changed = [dict(r) for r in rows]
        for r in changed:
            if r["kind"] != "peak" or r["frequency_hz"] != 100.:
                r.update(peak_excess_kg_kg=4., wet_end_mm=999.)
        changed.append(dict(peaks[1], series="author_simulation", peak_excess_kg_kg=.02))

        def response(speed, frequency, factor, dx, dy, drying, source, radius):
            self.assertEqual((speed, frequency, factor, source), (.05, 100., 1., "fixed_disk"))
            return Mock(pore_saturation=np.array([.25 / radius]))

        with patch("reference.cases.printing.print_planar.make_line", side_effect=response):
            fitted = print_planar.fit_radius_to_peak(rows, .1, .05, .5, "linear")
            self.assertEqual(fitted, print_planar.fit_radius_to_peak(changed, .1, .05, .5, "linear"))
        self.assertAlmostEqual(fitted["radius_mm"], .25 * print_planar.SAT_TO_MOISTURE / .4831, delta=.0005)
