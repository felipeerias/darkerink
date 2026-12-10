# SPDX-License-Identifier: MPL-2.0
"""Checks on the two distinct observations in the cut-strip dye benchmark."""

import unittest

import numpy as np

from reference.cases.strips.paired_dye import evaluate, load_sections, score_sections


class PairedDyeTest(unittest.TestCase):
    def test_dry_symbols_and_unsupported_wet_measurements_are_counted_separately(self):
        rows = np.array([(.2, .95, "wet_measurement"), (-.01, 1., "wet_measurement"),
                         (.01, np.nan, "dry_plot_zero"), (np.nan, .9, "wet_measurement")],
                        dtype=[("saturation_fraction", float), ("concentration_ratio", float),
                               ("concentration_status", "U20")])
        water = np.array([.5, 0., .025, .2])
        intrinsic = np.array([1., np.nan, 1., 1.])
        scores = score_sections(rows, water, intrinsic, water)
        coverage = scores["coverage_by_water_level"]["0.01"]
        self.assertEqual(scores["water_readings"], 3)
        self.assertEqual(scores["wet_assays"], 3)
        self.assertEqual(scores["dry_plot_symbols"], 1)
        self.assertEqual((coverage["wet_assays_missed"], coverage["dry_symbols_predicted_wet"]), (1, 1))
        self.assertEqual(scores["paired_wet_readings"], 2)
        self.assertAlmostEqual(scores["mobile_inventory_proxy_rmse"], np.sqrt((.31**2 + .01**2) / 2))
        self.assertAlmostEqual(coverage["supported_concentration_rmse"], np.sqrt((.05**2 + .1**2) / 2))

    def test_held_out_water_and_all_dye_readings_do_not_change_predictions(self):
        groups = load_sections()["gf_dva"]
        original = evaluate("gf_dva", groups, 32, 12)
        for t, rows in groups.items():
            wet = rows["concentration_status"] == "wet_measurement"
            rows["concentration_ratio"][wet] = .3
            if t == 120:
                rows["saturation_fraction"] = .5
        changed = evaluate("gf_dva", groups, 32, 12)
        self.assertEqual(original["water_calibrations"], changed["water_calibrations"])
        a = original["dye_cases"]["retention_sensitivity"]["profiles_by_second"][120]
        b = changed["dye_cases"]["retention_sensitivity"]["profiles_by_second"][120]
        for field in ("predicted_saturation", "predicted_concentration", "predicted_mobile_inventory"):
            self.assertEqual(a[field], b[field])
        self.assertNotEqual(a["scores"]["water_rmse"], b["scores"]["water_rmse"])
        self.assertNotEqual(a["scores"]["stock_concentration_rmse_all_wet_assays"],
                            b["scores"]["stock_concentration_rmse_all_wet_assays"])
