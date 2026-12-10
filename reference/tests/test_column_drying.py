# SPDX-License-Identifier: MPL-2.0
import unittest

import numpy as np

from reference.cases.painting.column_drying import Column, TIMES, continuous, replay


class ColumnDryingTest(unittest.TestCase):
    def test_closed_form_with_no_infiltration(self):
        column = Column(infiltration=0.)
        values, film_end, pore_end = continuous(column)
        self.assertAlmostEqual(film_end, column.film/column.evaporation)
        self.assertAlmostEqual(pore_end, film_end+2*np.sqrt(column.capacity*column.pore)/column.evaporation)
        np.testing.assert_allclose(values[:, 0], np.maximum(column.film-column.evaporation*np.array(TIMES), 0.), atol=1.e-12)
        np.testing.assert_allclose(values[:, 4:6], 0., atol=1.e-12)
        np.testing.assert_allclose(values[:, 8:], 0., atol=1.e-12)
        np.testing.assert_allclose(values[-1, 6:8], column.loads, atol=1.e-12)

    def test_paint_sheet_converges_in_depth_as_well_as_total_mass(self):
        for rate in (.035, .35):
            column = Column(infiltration=rate)
            expected, _, _ = continuous(column)
            for step in (1., .03125):
                actual, balance = replay(column, step)
                self.assertLess(balance, 1.e-9)
                np.testing.assert_allclose(actual[-1, 6:8], column.loads, atol=1.e-12)
                error = np.max(abs(actual-expected), axis=0)
                if step == 1.:
                    coarse = error
                else:
                    self.assertLess(error[:2].max(), .05*coarse[:2].max())
                    self.assertLess(error[8:].max(), .001)
