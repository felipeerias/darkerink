# SPDX-License-Identifier: MPL-2.0
"""Geometric limits and conservation of a turn with a slack brush tuft."""
import unittest

import numpy as np

from reference.brush.contact import BrushStroke, footprint_mm


class TurningContactTest(unittest.TestCase):
    def test_upright_touch_straight_pull_and_lift(self):
        spacing = .125
        width, lag, drag = footprint_mm(4.)
        points = [[0., 10., 9., 4.], [.5, 10., 9., 4.], [1.5, 24., 9., 4.],
                  [2., 30., 9., 4.], [2.1, 30., 9., 0.], [2.6, 22., 8., 0.]]
        brush = BrushStroke((160, 280), spacing, points, water_ug=500., pigment_ug=[3.],
                            turning_contact=True)
        wet, _ = brush.advance_to(.25)
        y, x = (np.indices(wet.shape) + .5)*spacing
        for coords, centre in ((x, 10.), (y, 9.)):
            self.assertAlmostEqual(np.sum(wet*coords)/wet.sum(), centre, delta=.012)
            # A uniform disk has axial RMS spread R/2.
            spread = np.sqrt(np.sum(wet*(coords-centre)**2)/wet.sum())
            self.assertAlmostEqual(spread, width/4., delta=.012)
        brush.advance_to(1.5)
        root, tail, actual_width, actual_drag = brush.contact_footprint
        np.testing.assert_allclose(tail, [-1., 0.])
        self.assertAlmostEqual(root[0], 24.-lag, delta=.4*spacing)
        self.assertAlmostEqual(actual_width, width)
        self.assertAlmostEqual(actual_drag, drag)
        reference = BrushStroke(brush.shape, spacing, points, water_ug=500., pigment_ug=[3.])
        reference.advance_to(1.5)
        for actual, expected in zip(brush.advance_to(1.55), reference.advance_to(1.55)):
            np.testing.assert_allclose(actual, expected, atol=1.e-12)
        brush.advance_to(2.4)
        self.assertIsNone(brush.contact_footprint)

    def test_reversal_keeps_centre_on_paper_while_shortening_and_reextending(self):
        spacing = .1
        turn_x, speed = 32., 20.
        width, lag, drag = footprint_mm(4.)
        reach = lag + .4*drag
        points = [[0., turn_x-speed, 10., 4.], [1., turn_x, 10., 4.],
                  [2., turn_x-speed, 10., 4.]]
        brush = BrushStroke((200, 360), spacing, points, water_ug=900., pigment_ug=[17.],
                            turning_contact=True)
        y, x = (np.indices(brush.shape)+.5)*spacing
        # On either side of the upright position, the bristles point in
        # opposite directions, still pinned around the same contact centre.
        for fraction in (.5, 1., 1.5):
            time = 1. + fraction*reach/speed
            brush.advance_to(time-.001)
            wet, _ = brush.advance_to(time)
            _, tail, _, actual_drag = brush.contact_footprint
            self.assertAlmostEqual(np.sum(wet*x)/wet.sum(), turn_x-reach, delta=.075)
            self.assertAlmostEqual(np.sum(wet*y)/wet.sum(), 10., delta=.015)
            expected_drag = width + abs(1.-fraction)*(drag-width)
            self.assertAlmostEqual(actual_drag, expected_drag, delta=.045)
            if fraction != 1.:
                np.testing.assert_allclose(tail, [np.sign(fraction-1.), 0.])
        brush.advance_to(1.8)
        self.assertAlmostEqual(brush.contact_footprint[3], drag)

    def test_conserves_partial_contact_and_is_independent_of_observation_times(self):
        shape, spacing = (54, 80), .2
        relief = np.broadcast_to(np.sin(np.arange(shape[1])*.2), shape)
        options = dict(water_ug=180., full_water_ug=260., pigment_ug=[2., 3.], elevation_um=relief,
                       turning_contact=True)
        points = [[0., -3., 5., 2.], [1., 9., 5., 2.], [1.3, 7., 4.5, 3.],
                  [1.65, 10., 4., 1.], [2., 14., 4., 0.]]
        one = BrushStroke(shape, spacing, points, **options)
        split = BrushStroke(shape, spacing, points, **options)
        water, pigments = one.advance_to(2.)
        dw, dp = np.zeros_like(water), np.zeros_like(pigments)
        for time in np.linspace(0., 2., 37):
            w, p = split.advance_to(time)
            dw += w
            dp += p
        np.testing.assert_allclose(dw, water, atol=1.e-12)
        np.testing.assert_allclose(dp, pigments, atol=1.e-12)
        self.assertAlmostEqual(water.sum()*spacing**2 + one.remaining_water_ug, 180.)
        np.testing.assert_allclose(pigments.sum(axis=(1,2))*spacing**2 + one.remaining_pigment_ug, [2.,3.])
