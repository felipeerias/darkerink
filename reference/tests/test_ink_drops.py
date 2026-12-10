# SPDX-License-Identifier: MPL-2.0
import unittest

import numpy as np

from reference.cases.painting.ink_drops import (
    CAPACITY, DROP_MODES, PAPERS, SOOT_UG, WATER_UG, coordinates, drop_load, rewet, run_drop,
)


class InkDropTests(unittest.TestCase):
    def test_rejects_clipped_or_unresolved_source_disk(self):
        with self.assertRaisesRegex(ValueError, "too small"):
            run_drop(PAPERS[0], "sheet", span_mm=10.)
        for mode in ("stationary_pool", "spreading_pool"):
            with self.subTest(mode=mode), self.assertRaisesRegex(ValueError, "finer grid"):
                run_drop(PAPERS[0], mode, spacing=100.)
        with self.assertRaisesRegex(ValueError, "finer grid"):
            rewet(release_per_s=0., frame_times=[0], spacing=100.)
        for spacing in (0., -1., np.nan, np.inf):
            with self.subTest(spacing=spacing), self.assertRaisesRegex(ValueError, "spacing"):
                coordinates(80., spacing)

    def test_entry_controls_preserve_dose_and_distinguish_initial_pools(self):
        h = .8
        x, y = coordinates(75., h)
        for paper in PAPERS:
            loads = [drop_load(x, y, paper, mode, h) for mode in DROP_MODES]
            for water in loads:
                self.assertAlmostEqual(water.sum() * h**2, WATER_UG)
            self.assertLessEqual(loads[0].max(), CAPACITY)
            self.assertGreater(loads[1].max(), CAPACITY)
            np.testing.assert_array_equal(loads[1], loads[2])

    def test_complete_drop_and_reserved_area_order(self):
        cases = [run_drop(p, "spreading_pool", spacing=1.2, dt=10.) for p in PAPERS]
        for field, row in cases:
            self.assertAlmostEqual(field.sum() * 1.2**2, SOOT_UG)
            self.assertAlmostEqual(row["water_error_ug"], 0.)
            self.assertAlmostEqual(row["water_remaining_ug"], 0.)
            self.assertLess(row["peak_boundary_water_ug_mm2"], 1.e-6)
        self.assertGreater(cases[0][1]["area_cm2"], cases[1][1]["area_cm2"])
        self.assertGreater(cases[1][1]["area_cm2"], cases[2][1]["area_cm2"])

    def test_rewetting_can_move_carbon_only_from_a_releasable_deposit(self):
        fixed, before, baseline = rewet(release_per_s=0., frame_times=[0, 100], spacing=.6, dt=5.)
        released, _, result = rewet(release_per_s=.02, frame_times=[0, 100], spacing=.6, dt=5.)
        np.testing.assert_array_equal(fixed[-1][1], before)
        np.testing.assert_array_equal(fixed[-1][0], released[-1][0])
        self.assertEqual(baseline["outside_ug"], 0.)
        self.assertGreater(result["outside_ug"], 0.)
        self.assertGreater(baseline["maximum_water_halo_mm2_at_samples"], 0.)
        self.assertAlmostEqual(result["solids_error_ug"], 0.)
        self.assertAlmostEqual(result["water_error_ug"], 0.)
