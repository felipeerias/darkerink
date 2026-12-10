# SPDX-License-Identifier: MPL-2.0
"""Check the bath boundary, withdrawal, drying and common scan response end to end."""
import unittest

import numpy as np

from reference.cases.strips.ink_strip import CAPACITY, DEPTH, FROZEN_D, RATIO, CONDITIONS, dry_scan, simulate


class InkStripTest(unittest.TestCase):
    def test_bath_withdrawal_preserves_solids_and_common_faint_mask_order(self):
        spacing = 1.
        band = slice(0, round(DEPTH / spacing))
        options = dict(h=spacing, step_scale=4, immersion_s=5.)
        stock, frames, dry = simulate(FROZEN_D["common"], frames=True, **options)
        dilute, _, _ = simulate(FROZEN_D["common"], "diluted", **options)
        history = {t:(w, m, d) for t, w, m, d in frames}
        for field in history[0.]:
            self.assertFalse(np.any(field))
        w, m, _ = history[5.]
        np.testing.assert_array_equal(w[band], CAPACITY)
        np.testing.assert_allclose(m[band], CAPACITY * RATIO["stock"])
        self.assertLess(history[6.][0].sum(), w.sum())
        self.assertGreater(dry, 5.)
        for field in (stock.water, stock.mobile):
            self.assertFalse(np.any(field))
        for sheet in (stock, dilute):
            self.assertLess(max(map(abs, sheet.balance().values())), 1.e-9)
        np.testing.assert_allclose(dilute.deposited, stock.deposited * (RATIO["diluted"] / RATIO["stock"]),
                                   atol=1.e-12)
        stock_scan, baseline = dry_scan(stock.deposited, spacing)
        dilute_scan, _ = dry_scan(dilute.deposited, spacing)
        pale = CONDITIONS["stock"]["threshold_b"]
        self.assertTrue(np.any(dilute_scan[:baseline] <= pale))
        self.assertTrue(np.all(stock_scan[dilute_scan <= pale] <= pale))
