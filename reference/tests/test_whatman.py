# SPDX-License-Identifier: MPL-2.0
import unittest

import numpy as np

from reference.cases.strips.whatman import DATA, FIT_S, RESERVED_S, evaluate, measured_first_moment, retention_knots


class WhatmanObservationTest(unittest.TestCase):
    def test_late_measurements_change_scores_only(self):
        def material(name):
            return np.genfromtxt(DATA / name, names=True, delimiter=",", dtype=None, encoding="utf-8")

        rows = np.genfromtxt(DATA / "sections.csv", names=True, delimiter=",")
        groups = {t: rows[rows["time_s"] == t] for t in (*FIT_S, *RESERVED_S)}
        pressure, permeability = material("pressure.csv"), material("permeability.csv")
        original = evaluate(groups, pressure, permeability, 30, 20)
        for t in RESERVED_S:
            groups[t]["saturation_fraction"] = 0.
        changed = evaluate(groups, pressure, permeability, 30, 20)
        self.assertEqual(original["selected_paper"], changed["selected_paper"])
        for key in ("one_rate_fit", "inverse_similarity", "table_finite_start"):
            a, b = original["cases"][key], changed["cases"][key]
            self.assertEqual(a["profiles_by_second"][660]["predicted_sections"],
                             b["profiles_by_second"][660]["predicted_sections"])
            self.assertNotEqual(a["reserved_9_11_min"]["rmse"], b["reserved_9_11_min"]["rmse"])

    def test_first_moment_limits_from_partial_filling(self):
        rows = np.array([(0., 100., .5)], dtype=[
            ("x_left_mm", float), ("x_right_mm", float), ("saturation_fraction", float)])
        result = measured_first_moment(rows, 100.)
        self.assertEqual(result["uniform_within_bins_mm2_s"], 25.)
        # All water in the left or right half of the section.
        self.assertEqual(result["within_bin_bounds_mm2_s"], [12.5, 37.5])
        rows["x_right_mm"] = 90.
        with self.assertRaises(ValueError):
            measured_first_moment(rows, 100.)

    def test_reversed_retention_readings_are_pooled_with_their_pressures(self):
        rows = np.array([(.35, 500.), (.32, 400.), (.36, 300.), (.90, 10.)],
                        dtype=[("saturation_fraction", float), ("suction_kpa", float)])
        sat, suction = retention_knots(rows)
        np.testing.assert_allclose(sat, [0., .335, .36, .9, 1.])
        np.testing.assert_allclose(suction, [450., 450., 300., 10., 0.])
