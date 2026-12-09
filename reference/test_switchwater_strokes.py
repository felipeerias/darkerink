# SPDX-License-Identifier: MPL-2.0
"""Check the lift-off of the painted Switchwater marks at the film's cell size."""
import unittest

import numpy as np

from .paint_brush import BrushStroke
from .switchwater_strokes import _mark


class SwitchwaterStrokeTest(unittest.TestCase):
    def test_short_and_long_marks_keep_a_full_body_and_deposit_a_taper(self):
        for length in (3.55, 24.):
            with self.subTest(length=length):
                mark = _mark('Straight witness', [(8.,8.), (8.+length,8.)], 0., 1., 15., {'cadmium_red':.4})
                brush = BrushStroke((160,400), .1, mark.points, water_ug=mark.water_ug,
                                    pigment_ug=[mark.pigment_ug['cadmium_red']],
                                    transfer_length_mm=mark.transfer_length_mm)
                _, pigment = brush.advance_to(1.)
                # Transverse widths of the brush deposit above 3% of peak mass.
                span = (pigment[0] > .03*pigment.max()).sum(axis=0)*.1
                occupied = span[span > 0.]
                self.assertGreater(occupied.max(), 2.7)
                self.assertLess(occupied[-1], .5)
                self.assertGreater(occupied[-12], occupied[-1])
                self.assertEqual(mark.points[-1][3], 0.)
