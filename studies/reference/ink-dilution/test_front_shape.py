# SPDX-License-Identifier: MPL-2.0
from importlib import import_module
import unittest

import numpy as np

study = import_module("studies.reference.ink-dilution.front_shape")


class FrontShapeTest(unittest.TestCase):
    def test_bounds_cover_every_reachable_cutoff(self):
        # An island with value 9 only connects through the value-2 bridge.
        # At the other end a flat shelf makes the apex jump several rows.
        load = np.array([[8, 7, 6, 5, 4, 3], [6, 5, 0, 4, 0, 3],
                         [4, 0, 0, 2, 0, 3], [0, 0, 0, 9, 0, 3],
                         [0, 0, 0, 9, 0, 3], [0, 0, 0, 9, 0, 0]])
        for target in range(1, 8):
            for margin in (0, 1):
                actual = []
                for cutoff in np.unique(load[load > 0]):
                    heights = study.column_heights(study.connected(load >= cutoff))
                    if heights.max() and abs(heights.max() - target) <= margin:
                        low, high = np.quantile(heights, [.1, .9])
                        actual.append(high - low)
                limits = study.matched_span_range(load, target, margin)
                with self.subTest(target=target, margin=margin):
                    if actual:
                        self.assertLessEqual(limits[0], min(actual))
                        self.assertGreaterEqual(limits[1], max(actual))
                    else:
                        self.assertIsNone(limits)

    def test_empty_strip_and_analytical_two_height_front(self):
        self.assertIsNone(study.matched_span_range(np.zeros((6, 10)), 1))
        load = np.ones((6, 10))
        load[2:, :5] = 0.
        self.assertEqual(study.matched_span_range(load, 6, 0), [4., 4.])

    def test_monotone_calibration_cannot_change_geometry(self):
        load = np.random.default_rng(32).integers(0, 20, (15, 11))
        for rows in (3, 5, 7, 11):
            self.assertEqual(study.matched_span_range(load, rows),
                             study.matched_span_range(load**2, rows))
