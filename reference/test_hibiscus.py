# SPDX-License-Identifier: MPL-2.0
import unittest

import numpy as np

from .hibiscus_movie import fan_wash
from .hibiscus_strokes import PETALS


class HibiscusTest(unittest.TestCase):
    def test_fan_load_is_conserved_across_pulls_and_grid_refinement(self):
        loads = []
        for ppm in (3, 6):
            wash = fan_wash(PETALS[0], ppm)
            mass = np.zeros(len(wash.names)+1)
            for pull in wash.sections:
                self.assertTrue(any(block is not None for block in pull))
                for block in pull:
                    if block is not None:
                        _, tile = block
                        self.assertGreaterEqual(tile.min(), 0.)
                        mass += tile.sum(axis=(1, 2))/ppm**2
            np.testing.assert_allclose(mass, wash.total, rtol=1.e-10)
            loads.append(mass)
        np.testing.assert_allclose(*loads, rtol=.001)
