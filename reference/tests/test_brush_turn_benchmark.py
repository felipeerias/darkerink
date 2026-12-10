# SPDX-License-Identifier: MPL-2.0
"""Check the measurement split, towing limit and fresh-paint observation."""
import unittest

import numpy as np

from reference.cases.painting.brush_turn_benchmark import (analytic_trajectory, at_stations, centre_trajectory,
                                   errors, observations, read_rows, thin_deposit_edges)


class BrushTurnBenchmarkTest(unittest.TestCase):
    def test_calibrated_turn_converges_to_towing_limit_at_scored_stations(self):
        x, measured = observations()
        self.assertEqual(len(x), 6)
        radius = np.mean([float(row["radius_mm"]) for row in read_rows("radii.csv")])
        exact = at_stations(analytic_trajectory(radius), x)
        coarse = at_stations(centre_trajectory(True, 1., radius), x)
        fine = at_stations(centre_trajectory(True, .0625, radius), x)
        self.assertLess(max(abs(fine-exact)), .006)
        self.assertGreater(max(abs(coarse-exact)), 8 * max(abs(fine-exact)))
        self.assertAlmostEqual(errors(fine, measured)[1], .216, delta=.003)
        legacy = centre_trajectory(False, .0625, radius)
        self.assertLess(legacy[:, 0].min(), -4.)
        self.assertAlmostEqual(errors(at_stations(legacy, x), measured)[1], 4.664, delta=.003)

    def test_thin_stroke_uses_the_observed_silhouette_edges(self):
        rows = [row for row in read_rows("thin-sections.csv") if row["gray_threshold"] == "128"]
        stations = [float(row["station_widths"]) for row in rows]
        target = np.array([[float(row["upper_edge_widths"]), float(row["lower_edge_widths"])]
                           for row in rows])
        edges = thin_deposit_edges(True, 8, stations)
        self.assertTrue(np.all(edges[:, 0] < edges[:, 1]))
        # The documented physical miss is larger than a whole width at the
        # nearest section. This guards against re-registering on the scored bend.
        self.assertGreater(target[0].mean() - edges[0].mean(), 1.)
        self.assertAlmostEqual(errors(edges, target)[1], .765, delta=.005)
