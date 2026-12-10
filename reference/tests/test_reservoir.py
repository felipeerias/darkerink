# SPDX-License-Identifier: MPL-2.0
import unittest
from math import pi

import numpy as np

from reference.cases.strips.reservoir import FiniteReservoir
from reference.transport.water import Paper, WaterStrip


class ReservoirTest(unittest.TestCase):
    @staticmethod
    def strip(*, initial=0., loss=0., cells=200):
        # Unit slope makes the transfer equation ordinary linear diffusion.
        return WaterStrip(Paper(2., loss, .6, .2), length_mm=20., width_mm=5.,
                          cells=cells, initial_saturation=initial, potential=lambda s: s)

    def test_depletion_against_semi_infinite_linear_uptake(self):
        water = self.strip(cells=400)
        well = FiniteReservoir(water, 1.)
        # Supplied volume = 2 A sqrt(D t / pi) with A = 0.6 mm².
        expected = pi * (1. / (2 * .6))**2 / 2.
        well.advance_to(2., max_step_s=.01)
        self.assertAlmostEqual(well.depleted_at_s, expected, delta=.005)
        self.assertAlmostEqual(water.supplied_mg, 1., places=11)
        self.assertAlmostEqual(water.stored_mg, 1., places=11)
        self.assertAlmostEqual(well.remaining_ul, 0., places=11)
        front = water.front_mm(.05)
        well.advance_to(4., max_step_s=.01)
        self.assertGreater(water.front_mm(.05), front)
        self.assertAlmostEqual(water.supplied_mg, 1., places=11)

    def test_zero_and_unused_reservoir(self):
        dry = self.strip()
        zero = FiniteReservoir(dry, 0.)
        zero.advance_to(1., max_step_s=.1)
        self.assertEqual((zero.depleted_at_s, dry.stored_mg), (0., 0.))
        saturated = self.strip(initial=1.)
        well = FiniteReservoir(saturated, 1.)
        well.advance_to(1., max_step_s=.1)
        self.assertIsNone(well.depleted_at_s)
        self.assertAlmostEqual(well.remaining_ul, 1., places=12)

    def test_rerun_and_split_preserve_budget_during_loss_and_withdrawal(self):
        water = self.strip(loss=.1, cells=50)
        well = FiniteReservoir(water, .7)
        held = self.strip(loss=.1, cells=50)
        for t in (.25, .5):
            well.advance_to(t, max_step_s=.25)
            held.advance_to(t, max_step_s=.25, supplied=True)
        np.testing.assert_array_equal(water.saturation, held.saturation)
        well.advance_to(1.5, max_step_s=.25)
        field = water.saturation
        well.advance_to(1.5, max_step_s=.25)
        np.testing.assert_array_equal(water.saturation, field)
        self.assertGreater(water.evaporated_mg, 0.)
        self.assertAlmostEqual(water.stored_mg + water.evaporated_mg + well.remaining_ul, .7, places=11)
        self.assertTrue(.5 < well.depleted_at_s < .75)
        water.advance_to(2., max_step_s=.25, supplied=False)
        with self.assertRaises(ValueError):
            well.advance_to(2., max_step_s=.25)
