# SPDX-License-Identifier: MPL-2.0
"""Motor gestures preserve stroke clocks, lifts, geometry and finite supply."""
import unittest

import numpy as np

from reference.brush.movements import KINDS, apply_movements
from reference.painting import Painting
from .test_painting import quiet_scene


class BrushMovementsTest(unittest.TestCase):
    def setUp(self):
        self.path = np.asarray([[0., 1, 2, 0], [.3, 2, 2, 1.3], [1., 5, 2, 1.6],
                                [1.6, 5, 4, 1.3], [1.9, 5.6, 4.3, .8], [2., 6, 4.4, 0]])
        self.window = dict(start_s=.3, at_s=1., end_s=1.6)

    def scored(self, kind):
        return apply_movements(self.path, [dict(kind=kind, **self.window)])

    def test_fold_seats_and_return_retraces_in_contact(self):
        for kind in ('fold', 'return', 'hook'):
            points = self.scored(kind)
            np.testing.assert_array_equal(points[[0, 1, -3, -2, -1]], self.path[[0, 1, 3, 4, 5]])
            self.assertTrue(np.all(np.diff(points[:, 0]) > 0))
            self.assertTrue(np.all(points[1:-1, 3] > 0))
            apex = np.flatnonzero(np.all(points[:, 1:3] == [5., 2.], axis=1))
            self.assertEqual(len(apex), 2)
            enter, leave = apex
            self.assertGreater(points[leave, 0]-points[enter, 0], .1)
            if kind == 'fold':
                self.assertGreater(points[leave, 3], points[enter, 3])
            if kind == 'return':
                self.assertLess(points[leave+1, 1], 5.)
                self.assertEqual(points[leave+1, 2], 2.)
                self.assertLess(points[enter, 3], points[leave, 3])
                self.assertLess(points[leave, 3], self.path[2, 3])

    def test_round_continues_at_uniform_speed_and_leaf_reaches_belly(self):
        path = self.scored('round')
        moving = path[(path[:, 0] >= .3) & (path[:, 0] <= 1.6)]
        speed = np.linalg.norm(np.diff(moving[:, 1:3], axis=0), axis=1) / np.diff(moving[:, 0])
        np.testing.assert_allclose(speed, 5./1.3)
        leaf = apply_movements(self.path, [dict(kind='press_lift', start_s=0., at_s=1., end_s=2.)])
        peak = leaf[:, 3].argmax()
        self.assertAlmostEqual(leaf[peak, 0], 1.)
        self.assertAlmostEqual(leaf[peak, 3], 1.6)
        self.assertTrue(np.all(np.diff(leaf[:peak+1, 3]) > 0))
        self.assertTrue(np.all(np.diff(leaf[peak:, 3]) < 0))
        np.testing.assert_array_equal(leaf[[0,-1]], self.path[[0,-1]])

    def test_scene_matches_explicit_controls_in_each_material(self):
        for paint in ('carbon', 'ultramarine'):
            with self.subTest(paint=paint):
                action = dict(kind='stroke', water_ug=50., pigment_ug={paint:3.},
                              points=self.path.tolist(), turning_contact=True,
                              movements=[dict(kind='return', **self.window)])
                options = dict(paints={paint:{}}, actions=[action])
                automatic = Painting(quiet_scene(**options))
                path = automatic.brushes[0].handle_points
                action = {k:v for k,v in action.items() if k != 'movements'}
                manual = Painting(quiet_scene(**{**options, 'actions':[dict(action, points=path.tolist())]}))
                for t in (.9, 1.2, 2., 4.):
                    for painting in (automatic, manual):
                        painting.advance_to(t)
                    np.testing.assert_allclose(automatic.sheet.deposited, manual.sheet.deposited, atol=1.e-11)
                    np.testing.assert_allclose(automatic.sheet.surface_pigment, manual.sheet.surface_pigment, atol=1.e-11)
                b = automatic.brushes[0]
                self.assertEqual(b.end_s, 2.)
                self.assertAlmostEqual(automatic.sheet.supplied_water_ug + b.remaining_water_ug, 50.)
                np.testing.assert_allclose(automatic.sheet.supplied_pigment_ug + b.remaining_pigment_ug, [3.])

    def test_overlaps_lifts_unknown_and_out_of_clock_windows(self):
        valid = dict(kind='fold', **self.window)
        for specs in ([valid, valid], [dict(valid, at_s=np.nan)], [dict(valid, kind='smear')],
                      [dict(valid, start_s=-.1)], [dict(valid, end_s=3.)], [dict(valid, force=2)]):
            with self.assertRaises(ValueError):
                apply_movements(self.path, specs)
        lifted = self.path.copy()
        lifted[2, 3] = 0.
        with self.assertRaises(ValueError):
            apply_movements(lifted, [valid])
        # Back-to-back gestures share exactly one endpoint.
        for kind in KINDS:
            end = apply_movements(self.path, [valid, dict(kind=kind, start_s=1.6, at_s=1.9, end_s=2.)])
            self.assertTrue(np.all(np.diff(end[:, 0]) > 0))
