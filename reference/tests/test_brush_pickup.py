# SPDX-License-Identifier: MPL-2.0
import unittest

from reference.cases.painting.brush_pickup import crossing


class PickupTests(unittest.TestCase):
    def test_two_species_crossing(self):
        wet = crossing()
        self.assertGreater(wet["blue_beyond_20mm_ug"], 2.)
        self.assertGreater(wet["blue_left_in_brush_ug"], 2.)
        self.assertLessEqual(wet["max_fill_fraction"], 1.)
        self.assertLess(abs(wet["water_error_ug"]), 1.e-9)
        self.assertLess(wet["max_pigment_error_ug"], 1.e-9)

    def test_only_mobile_colour_can_travel(self):
        for option in [{"bound": True}, {"pickup_per_s": 0.}]:
            with self.subTest(option=option):
                result = crossing(**option)
                self.assertEqual(result["blue_left_in_brush_ug"], 0.)
                self.assertEqual(result["blue_beyond_20mm_ug"], 0.)
