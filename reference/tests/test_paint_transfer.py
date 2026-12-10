# SPDX-License-Identifier: MPL-2.0
"""Check that sharing one hydraulic solve preserves the independent strip conditions."""
import unittest

from reference.cases.strips.ink_strip import FROZEN_D, METRICS
from reference.cases.painting.paint_transfer import strip


class PaintTransferTest(unittest.TestCase):
    def test_two_tracers_are_two_counterfactual_strips(self):
        options = dict(h=1.25, step_scale=4., seed=3)
        together = strip(FROZEN_D["common"], **options)
        apart = strip(FROZEN_D["common"], conditions=("diluted",), **options)
        self.assertEqual(together["dry_s"], apart["dry_s"])
        self.assertAlmostEqual(together["supplied_water_ug"], apart["supplied_water_ug"], places=9)
        for metric in (*METRICS, "dry_solids_above_dip_ug", "supplied_solids_ug"):
            self.assertAlmostEqual(together["conditions"]["diluted"][metric], apart["conditions"]["diluted"][metric],
                                   places=10)
        self.assertLess(abs(together["water_error_ug"]), 1.e-9)
        for row in together["conditions"].values():
            self.assertLess(abs(row["solids_error_ug"]), 1.e-9)
