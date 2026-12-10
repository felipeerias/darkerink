# SPDX-License-Identifier: MPL-2.0
"""Limiting cases for the Fabriano wash storage experiment."""
import unittest

import numpy as np

from reference.cases.painting.wash_storage import storage_sheet


class SurfaceStorageTests(unittest.TestCase):
    def test_below_storage_seals_water_and_colour(self):
        sheet = storage_sheet((3, 4), .5, 10.)
        water = np.broadcast_to([1., 9., 8., 8.], sheet.shape)
        paint = np.broadcast_to([0., 1., 2., 0.], sheet.shape)
        sheet.add(water=water, pigment=paint)
        sheet._sweep(0, 2.)
        np.testing.assert_array_equal(sheet.surface_water, water)
        np.testing.assert_array_equal(sheet.surface_pigment[0], paint)

    def test_wetted_face_carries_colour_and_stops_at_next_face(self):
        wet = np.array([[True, True, False, False]]*3)
        sheet = storage_sheet(wet.shape, .5, 10., wet)
        sheet.add(water=np.broadcast_to([8., 1., 1., 1.], wet.shape),
                  pigment=np.broadcast_to([1., 0., 0., 0.], wet.shape))
        sheet._sweep(0, 2.)
        self.assertGreater(sheet.surface_water[0, 1], 1.)
        self.assertGreater(sheet.surface_pigment[0, 0, 1], 0.)
        np.testing.assert_array_equal(sheet.surface_pigment[:, :, 2:], 0.)
        np.testing.assert_allclose(sheet.balance()["pigment_error_ug"], 0., atol=1.e-12)
        self.assertAlmostEqual(sheet.balance()["water_error_ug"], 0.)

    def test_new_faces_can_overflow(self):
        sheet = storage_sheet((3, 2), .5, 10.)
        sheet.add(water=np.broadcast_to([18., 0.], sheet.shape),
                  pigment=np.broadcast_to([1., 0.], sheet.shape))
        sheet._sweep(0, 1.)
        self.assertGreater(sheet.surface_water[0, 1], 0.)
        self.assertGreaterEqual(sheet.surface_water[0, 0], 10.)
        self.assertGreater(sheet.surface_pigment[0, 0, 1], 0.)
        self.assertAlmostEqual(sheet.balance()["water_error_ug"], 0.)
        np.testing.assert_allclose(sheet.balance()["pigment_error_ug"], 0., atol=1.e-12)
