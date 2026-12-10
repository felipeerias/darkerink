# SPDX-License-Identifier: MPL-2.0
import unittest

import numpy as np

from reference.cases.strips.rath import evaluate_hydraulics, predict_sections, section_means, weighted_suction_kpa
from reference.transport.water import Paper


class SectionObservationTest(unittest.TestCase):
    def test_finite_width_sections_across_partial_cells(self):
        observed = section_means([1., .5, 0.], 3., [.5, .25, 2.], [2.5, .75, 3.])
        np.testing.assert_allclose(observed, [.5, 1., 0.])

    def test_excludes_out_of_domain_sections(self):
        with self.assertRaises(ValueError):
            section_means([0., 1.], 2., [-.5], [1.])


class HydraulicComparisonTest(unittest.TestCase):
    def test_starting_moisture_is_removed_from_reported_section_water(self):
        retention = {"saturation_fraction": [.25, .75], "suction_kpa": [80., 20.]}
        self.assertAlmostEqual(weighted_suction_kpa(retention), 35.)
        groups = {30: {"x_left_mm": [0., 50.], "x_right_mm": [50., 100.]}}
        stationary = Paper(0., 0., .90, .83)
        apparent = predict_sections(groups, stationary, 4, 1, initial_saturation=.3)
        np.testing.assert_allclose(apparent[30], [0., 0.])

    def test_observations_change_scores_without_changing_hydraulic_predictions(self):
        row = np.array([(25., 20., 30., .4)], dtype=[
            ("x_mm", float), ("x_left_mm", float), ("x_right_mm", float),
            ("saturation_fraction", float),
        ])
        groups = {time_s: row for time_s in (30, 60, 90)}
        first = evaluate_hydraulics(groups, 40, 24)
        row["saturation_fraction"] += .2
        second = evaluate_hydraulics(groups, 40, 24)
        self.assertAlmostEqual(first["pressure_scale_pa"], 7004.75)
        self.assertAlmostEqual(first["diffusivity_scale_mm2_s"], 33.46713889)
        for time_s in groups:
            initial = first["profiles_by_second"][time_s]
            changed = second["profiles_by_second"][time_s]
            np.testing.assert_allclose(initial["predicted_sections"], changed["predicted_sections"])
            self.assertAlmostEqual(changed["signed_mean"], initial["signed_mean"] - .2)


if __name__ == "__main__":
    unittest.main()
